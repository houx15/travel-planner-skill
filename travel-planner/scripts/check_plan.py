"""Find contradictions in a route draft. No claim about real-world feasibility."""
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit
import json
import math
import re
import sys
import unicodedata
from options import choices
from access import check_access, check_events
from tradeoffs import decision


def minutes(s):
    if s == '24:00':
        return 1440
    if not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', s):
        raise ValueError(f'时间格式错误 {s}')
    h, m = map(int, s.split(':'))
    return h * 60 + m


def key(s):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', s).casefold())


def amount(n):
    return type(n) in (int, float) and math.isfinite(n) and n >= 0


def check_slots(d,tag,sources,errors):
    """Use documented departures, not the midpoint of a convenient time window."""
    blocks={b[0]:b for b in d['blocks']}
    slots=d.get('slots',{})
    if not isinstance(slots,dict):
        errors.append(tag+'slots 应按行动开始时刻索引')
        return
    for a,b,mode,start,end,note,ref in d['blocks']:
        if mode not in ('visit','move'):
            continue
        text=' '.join([note,sources.get(ref,[''])[0]]) if mode=='visit' or start!=end and not re.search('步行|走到|走向|徒歩|walk',note,re.I) else note
        if re.search(r'游船|遊船|遊覧船|汽船|乘船|登船|船班|渡轮|渡船|包船|水上游览|航次|搭船|轮渡|船票|游轮|乘坐.*船|フェリー|cruise|ferry',text,re.I) and a not in slots:
            errors.append(tag+a+' 核对船班。填写 slots 或说明只经过码头、不乘船等原因')
    for a,item in slots.items():
        if a not in blocks or blocks[a][2] not in ('visit','move'):
            errors.append(tag+a+' slots 与当前方案的活动不符')
            continue
        if isinstance(item,str) and item.strip():
            continue  # e.g. walking past an old ferry landing
        if not isinstance(item,list) or len(item)!=4:
            errors.append(tag+a+' slots 需列班次、耗时、时刻表来源、错过怎么办')
            continue
        times,duration,ref,action=item
        if not isinstance(times,list) or a not in times or ref not in sources or not action:
            errors.append(tag+a+' 未匹配公布班次、来源或备选')
        if not amount(duration) or not duration or minutes(blocks[a][1])-minutes(a)!=duration:
            errors.append(tag+a+' 活动耗时不符，候班与休息单列，登岛后另等一班需算入全程')


def audit(t):
    errors, review, rows = [], [], []
    days, pace = t['days'], t['pace']
    nights = (date.fromisoformat(t['end']) - date.fromisoformat(t['start'])).days
    if len(days) != nights + 1 or not days:
        errors.append('天数与日期不符')
    for k in ('minVisit','maxWalk','maxDrive','extendedDrive','extendedDays'):
        if (k in ('minVisit','extendedDays') or pace[k] is not None) and not amount(pace[k]):
            raise ValueError('节奏或上限无效 ' + k)
    if not pace['minVisit']:
        errors.append('请写出确认的普通日净体验下限')
    if not t['costs']:
        errors.append('缺少费用估算')
    high = 0
    for name, lo, hi, note in t['costs']:
        if lo is None and hi is None:
            review.append(f'{name} 缺价，合计不完整')
        elif not amount(lo) or not amount(hi) or lo > hi or not note:
            errors.append(f'{name} 估算无效')
        else:
            high += hi
    if t['limit'] is not None and high > t['limit']:
        review.append(f'高值超预算 {high - t["limit"]:.2f} {t["currency"]}，需给出可执行降价方案')
    previous = None
    visited, actions = {}, {}
    long_days = 0
    for i, d in enumerate(days, 1):
        tag = f'D{i} '
        kind = d['kind']
        if kind not in ('arrival','departure','transfer','rest','light','full'):
            errors.append(tag + '日型无效')
        if kind == 'arrival' and i != 1 or kind == 'departure' and i != len(days):
            errors.append(tag + '抵离日位置有误')
        if not d['why'].strip() or not d['fallback'].strip() or not d['blocks']:
            errors.append(tag + '缺体验理由、行动或备选')
        if kind != 'full':
            if not d.get('reason','').strip():
                errors.append(tag + '非普通日缺少依据')
            review.append(tag + kind + ' 核对是否符合约定 ' + d.get('reason',''))
        decisions = d.get('decisions',[])
        for when, deadline, action in decisions:
            if minutes(when) >= minutes(deadline) or not action.strip():
                errors.append(tag + '决定时间必须早于最迟应对时刻，并写明动作')
        if d['blocks']:
            first = minutes(d['blocks'][0][0])
            times = re.findall(r'(?<![0-9])([01]?[0-9]|2[0-3])[:：]([0-5][0-9])', d['fallback'])
            early = [int(h)*60+int(m) for h,m in times if int(h)*60+int(m) < first]
            if early and not any(minutes(deadline) <= min(early) for _,deadline,_ in decisions):
                errors.append(tag + '备选时刻早于主线首个动作，需把提前检查写进 decisions')
        errors.extend(tag+x for x in check_access(d,t['sources']))
        day_date=(date.fromisoformat(t['start'])+timedelta(days=i-1)).isoformat()
        errors.extend(tag+x for x in check_events(d,t['sources'],day_date))
        check_slots(d,tag,t['sources'],errors)
        clock = None
        total = Counter()
        for a, b, mode, start, end, note, ref in d['blocks']:
            begin, finish = minutes(a), minutes(b)
            if mode not in ('visit','drive','move','meal','buffer','rest'):
                errors.append(tag + '未知活动 ' + mode)
            if not all(v.strip() for v in (start,end,note)) or finish <= begin:
                errors.append(tag + a + ' 无效行动或时长')
            if clock is not None and begin != clock:
                errors.append(tag + a + (' 时间重叠' if begin < clock else ' 时间缺口'))
            if previous and key(previous) != key(start):
                errors.append(tag + a + f' 缺少转场 {previous} → {start}')
            if ref or mode in ('visit','move','drive'):
                source = t['sources'].get(ref)
                if not source or not source[0] or not urlsplit(source[1]).hostname:
                    errors.append(tag + a + ' 缺可追溯来源 ' + ref)
            duration = finish - begin
            total[mode] += duration
            if mode == 'visit':
                identity = tuple(sorted((key(start),key(end))))
                if identity in visited and visited[identity] != i:
                    other = visited[identity]
                    if not d.get('repeatReason','').strip():
                        errors.append(tag + f'与 D{other} 重访 {start}，合并或说明收益')
                    else:
                        review.append(tag + f'重访 D{other} ' + d['repeatReason'])
                visited[identity] = i
                if key(note) in actions:
                    review.append(tag + f'与 D{actions[key(note)]} 活动描述相同，请对比')
                actions[key(note)] = i
                if duration >= 150:
                    review.append(tag + f'{start} 持续 {duration} 分钟，查路线或内容依据')
            previous, clock = end, finish
        venues=Counter()
        for begin,end,mode,_,_,_,ref in d['blocks']:
            if mode=='visit':
                venues[ref]+=minutes(end)-minutes(begin)
        for ref,length in venues.items():
            if length>=120:
                review.append(f'{tag}同一依据 {ref} 支撑 {length} 分钟。核对实际线路推荐用时、重合部分和独立体验')
        if kind == 'transfer':
            transit = total['drive'] + total['move']
            idle = total['rest'] + total['buffer']
            short = transit < 270 and total['visit'] * 2 < pace['minVisit']
            gap = idle >= 120 and total['visit'] < pace['minVisit'] and idle > total['visit']
            if short or gap:
                note = (tag + f"换住日净体验 {total['visit']} 分，移动 {transit} 分，"
                        f"休息和预留 {idle} 分。")
                exception = d.get('transferException')
                if not isinstance(exception, dict):
                    exception = {}
                ref = exception.get('source')
                given = all(isinstance(exception.get(k), str) and exception[k].strip()
                            for k in ('constraint','alternative','source'))
                if not given or (ref != 'user' and not urlsplit(t['sources'].get(ref, ['', ''])[1]).hostname):
                    errors.append(note + '先重排退房前、途中或到达后的可用时间。确需保留见换住日 transferException')
                else:
                    review.append(note + '人工核对限制和替代。' + exception['constraint'] + ' / ' + exception['alternative'])
        if kind == 'full' and total['visit'] < pace['minVisit']:
            errors.append(tag + f"净体验仅 {total['visit']} 分钟，低于约定 {pace['minVisit']}")
        if d['drive'] != total['drive']:
            errors.append(tag + '自驾总时长与各段不符')
        if not amount(d['walkKm']) or pace['maxWalk'] is not None and d['walkKm'] > pace['maxWalk']:
            errors.append(tag + '步行量无效或超限')
        if pace['maxDrive'] is not None and total['drive'] > pace['maxDrive']:
            long_days += 1
            if pace['extendedDrive'] is None or total['drive'] > pace['extendedDrive']:
                errors.append(tag + '驾驶超限')
        rows.append((i, kind, total['visit'], total['drive'], total['move'], total['meal'],
                     total['buffer'], total['rest'], d['walkKm']))
    exact = [i for i, kind, minutes_used, *_ in rows if kind=='full' and minutes_used==pace['minVisit']]
    full = sum(kind=='full' for _,kind,*_ in rows)
    if len(exact) >= 3 and len(exact) * 3 >= full:
        review.append(f'普通日 {exact} 恰好达到最低时长，遮住目标后用实际资料复算')
    if long_days > pace['extendedDays']:
        errors.append(f'延长驾驶共 {long_days} 天，超过约定')
    return rows, errors, review


def verify_review(root,trip,option=None):
    for name in ('reservations.md','plan.json','route-review.md'):
        f = root/name
        if not f.is_file() or not f.read_text(encoding='utf8').strip():
            raise ValueError('正式构建前先完成 '+name)
    plan=json.loads((root/'plan.json').read_text(encoding='utf8'))
    variants={name:v for name,_,v in choices(plan)}
    if option is None:
        if list(variants)!=[v['label'].strip() for v in trip.get('variants',[])]:
            raise ValueError('网页方案与审阅稿不一致')
    else:
        plan=variants[option]
    for name in ('start','end','people','pace','costs','currency','limit'):
        if trip[name]!=plan[name]:
            raise ValueError(f'路线与网页的 {name} 不一致')
    if len(trip['days'])!=len(plan['days']):
        raise ValueError('天数不同')
    for n,(d,approved) in enumerate(zip(trip['days'],plan['days']),1):
        for field in ('blocks','fallback','walkKm','drive','kind','decisions','why','slots','access','transferException','eventChecks'):
            if d.get(field)!=approved.get(field):
                raise ValueError(f'D{n} {field} 与审阅稿不同')
        for *_,ref in d['blocks']:
            if ref and plan['sources'][ref]!=trip['sources'][ref]:
                raise ValueError(f'D{n} {ref} 依据变化')


def challenges(t, rows):
    """Show where real-world evidence matters. Scenarios are not predictions."""
    limit, pace = t['limit'], t['pace']
    costs = t['costs']
    if limit is not None:
        missing = [name for name,lo,hi,_ in costs if hi is None]
        if missing or sum(hi for _,_,hi,_ in costs if hi is not None)>limit:
            yield decision(t)
    if len(rows)>1:
        fixed=[name for name,lo,hi,_ in costs if lo is not None and lo==hi and hi>0]
        if fixed:
            yield '核对单一金额的依据：'+'、'.join(fixed)+'。若住宿只见名录或起价，另查官网房型价和每人价，按同档较高参考重算余量。真实整单或明示的固定价无需人为扩大。'
    driver = max(rows, key=lambda r:r[3])
    if driver[3] and pace["maxDrive"] is not None:
        shifted = driver[3] + 60
        count = sum((r[3]+(60 if r[0]==driver[0] else 0))>pace["maxDrive"] for r in rows)
        yield f'若 D{driver[0]} 堵一小时，驾驶 {shifted} 分钟，全程共 {count} 天超普通上限，允许 {pace["extendedDays"]} 天。查实际绕行或缩短车程的选择。'
    for n,day in enumerate(t['days'],1):
        for a,b,mode,start,end,note,ref in day['blocks']:
            if re.search(r'刷卡|银行卡|进闸|售票|联票|通票|换票|补票|感应|取车|还车|租车|免票|预约制|contactless|tap (in|out|to)|pass\b|validator',note,re.I):
                yield f'D{n} {a} {start} → {end} · {note} · 查两端站名或门店的例外、资格与附加费。若被拒，实际如何办理？'
    if limit is not None and missing:
        yield '未报价项目须先尝试其他供应商和当季适用价。用实际报价加油费、停车、税费等高值再算。余量能承受一次常见变化吗？'
    if driver[3]:
        yield ('如涉及租车，核对门店对本地客与到达旅客的要求。机场取车资格单独复核。用门店全页含付款细则查 deplaning、local renter、proof of travel。'
               '到达旅客与从城内前往的旅客各自怎样办？明确不接待时不要让旅客直接前往。')
    repeats=Counter((a,b) for day in t['days'] for a,b,_ in day.get('decisions',[]))
    for (a,b),count in repeats.items():
        if count >= 3:
            yield f'{count} 次要求 {a} 检查、{b} 行动。逐次核对真实截止，删掉不必要的重复提醒。'
    for n,day in enumerate(t['days'],1):
        if day['kind'] in ('rest','light') and not any(b[2]=='visit' for b in day['blocks']):
            yield f'D{n} 整天没有游览。确认旅客想整天放空还是需要可以随时取消的轻松活动。'
        elif day['kind']=='light' and rows[n-1][2]<60:
            yield f'D{n} 轻松日仅 {rows[n-1][2]} 分钟，是否低于确认的节奏？检查延伸体验和最晚折返。'
    yield '只读现场行动，比较连续几个下午，找出可以互换地名的项目。下列余量只针对净体验目标。'
    for row,day in zip(rows,t["days"]):
        slack = row[2]-pace["minVisit"]
        label = f'高于下限 {slack} 分钟' if day["kind"]=="full" else day["kind"]
        visits = []
        for a,b,mode,start,end,note,_ in day['blocks']:
            if mode=='visit':
                visits.append(f'{a} {minutes(b)-minutes(a)}分 '+note.replace(start,'…').replace(end,'…'))
        if visits:
            date_of_visit=date.fromisoformat(t['start'])+timedelta(days=row[0]-1)
            venues=dict.fromkeys(b[3] for b in day['blocks'] if b[2]=='visit')
            yield f'{date_of_visit} 活动日历：'+' / '.join(venues)+'。有包场、演出、赛事或清场吗？查对应日期，别只看常规营业时间。'
        yield f'D{row[0]} {label} · '+(' / '.join(visits) or '无游览')


def main(path):
    trip = json.loads(Path(path).read_text(encoding='utf8'))
    rows, errors, review = audit(trip)
    print('日 类型 净体验 驾车 其他移动 餐 缓冲 休息 步行km')
    for row in rows:
        print(*row)
    for item in review:
        print('需判断', item)
    for item in errors:
        print('需修正', item)
    if not errors and '--challenge' in sys.argv[2:]:
        for item in challenges(trip, rows):
            print(item)
    for label,when,alt in choices(trip):
        print('改选',label,when)
        alt_rows,fail,notes=audit(alt)
        for row in alt_rows:
            if row not in rows:
                print(*row)
        for issue in notes+fail:
            print(label,issue)
        errors.extend(fail)
        if not fail and '--challenge' in sys.argv[2:]:
            for issue in challenges(alt,alt_rows):
                print(label,issue)
    print('仅检查数据中的矛盾。仍须核查真实路径、时长、相似体验、费用和营业条件。')
    return int(bool(errors))


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1]))
    except (KeyError, ValueError, TypeError, IndexError, AttributeError) as err:
        sys.exit('路线数据不完整，请查 planning.md ' + str(err))
