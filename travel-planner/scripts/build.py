"""Build an offline-readable trip file from reviewed data. Requires Python 3.9+."""
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import base64
import json
import math
import sys
from atlas import backdrop, fallback, draw
from check_plan import audit, verify_review
from options import choices, differences
from prices import validate_prices
from stations import missing as missing_stations
from traces import validate_traces

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(record, names):
    for name in names.split():
        check(isinstance(record.get(name), str) and record[name].strip(), f'请补充 {name}')


def url(value):
    parts = urlsplit(value)
    check(parts.scheme in ('http', 'https') and parts.hostname and not parts.username, f'网址错误 {value}')


def number(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def validate(t, folder):
    fields(t, 'title intro start end checked currency')
    date.fromisoformat(t['checked'])
    check(type(t['people']) is int and t['people'] > 0, '人数错误')
    check(t['limit'] is None or number(t['limit']), '预算上限错误')
    for name in ('days', 'costs', 'tasks', 'bookings'):
        check(isinstance(t.get(name), list) and t[name], f'请补充 {name}')
    check(all(isinstance(x, str) and x.strip() for x in t['tasks']), '请填写具体待办')
    sources = t['sources']
    for key, (title, link) in sources.items():
        check(title and key, '缺来源名')
        url(link)
    days = t['days']
    def words(row, size):
        return isinstance(row,list) and len(row)==size and all(isinstance(v,str) and v.strip() for v in row)
    if 'packing' in t:
        groups=t['packing']
        check(isinstance(groups,list) and groups,'请按用途填写行李清单')
        for group in groups:
            check(isinstance(group,list) and len(group)==2 and words(group[:1],1)
                  and isinstance(group[1],list) and group[1] and words(group[1],len(group[1])),
                  '行李分组应有名称和具体物品')
        keys=[(name.strip(),item.strip()) for name,items in groups for item in items]
        check(len(set(keys))==len(keys),'同组行李重复')
    for name, lat, lon, start, end in t.get('bases',[]):
        check(name and -90<=lat<=90 and -180<=lon<=180 and type(start)==type(end)==int and 0<=start<=end<len(days),'全程地图的地点、日期或坐标无效')
    count = (date.fromisoformat(t['end']) - date.fromisoformat(t['start'])).days + 1
    check(len(days) == count, f'日期应有 {count} 天，实际 {len(days)} 天')
    for i, d in enumerate(days, 1):
        fields(d, 'stage title route transport walk extra fallback food')
        zone=d.get('timeZone',t.get('timeZone'))
        if zone is not None:
            try:
                check(isinstance(zone,str) and ('/' in zone or zone=='UTC'), '时区格式错误')
                ZoneInfo(zone)
            except (ValueError,ZoneInfoNotFoundError) as exc:
                raise ValueError(f'D{i} 请提供有效的 IANA 时区') from exc
        if d.get('weatherPlace') is not None:
            check(zone and isinstance(d['weatherPlace'],str) and
                  sum(s[0]==d['weatherPlace'] for s in d['spots'])==1,
                  f'D{i} 天气需要当地时区及唯一的公开地点名')
        if d.get('meeting') is not None:
            check(words(d['meeting'],3) and d['meeting'][0] in ('暂定','已确认')
                  and d.get('blocks') and d['meeting'][1]==d['blocks'][0][3],
                  f'D{i} 集合状态或地点有误，应与首段起点一致')
        if d.get('notice') is not None:
            check(words(d['notice'],3) and d['notice'][2] in sources, f'D{i} 提醒需要核查时间、具体行动与可查来源')
        if 'labels' in d:
            check(words(d['labels'],len(d['spots'])),f'D{i} 地图标签和坐标不匹配')
        if 'tip' in d:
            check(words(d['tip'],2),f'D{i} 提示不完整')
        for step in d.get('steps',[]):
            check(words(step,4),f'D{i} 路段缺时间、地名、导航或说明')
        for leg in d.get('legs',[]):
            check(words(leg,4) and leg[3] in ['driving','walking','transit','bicycling'],f'D{i} 导航起终点或方式有误')
        check(bool(d.get('stay')) == (i < count), f'D{i} 过夜安排错误')
        if i < count:
            fields(d, 'stay')
        check(number(d['drive']), f'D{i} 驾驶分钟数错误')
        check(d['spots'] and isinstance(d['refs'], list) and d['refs'], f'D{i} 至少需要一站和参考资料')
        check(type(d.get('focus',0)) is int and 0 <= d.get('focus',0)<len(d['spots']),f'D{i} 主景点下标无效')
        for ref in d['refs']:
            check(ref in sources, f'D{i} 缺来源 {ref}')
        for name, lat, lon, desc, key in d['spots']:
            check(name and desc and key in sources, f'D{i} 景点或来源缺失 {key}')
            check(-90 <= lat <= 90 and -180 <= lon <= 180, f'{name} 坐标错误')
        validate_traces(d, sources)
        for category,name,description,link,photo,credit in d.get('picks',[]):
            check(category in ('景点','饮食','住宿') and name and description, f'D{i} 推荐不完整')
            check((isinstance(link,str) and (link in sources or (link.startswith('map:') and link[4:].strip()))) or (type(link) is int and 0<=link<len(d['spots'])),f'D{i} 推荐链接无效 {name}')
            if photo:
                check(credit in sources, f'D{i} 配图缺来源 {name}')
                if photo.startswith('https://'):
                    url(photo)
                else:
                    f=(folder/photo).resolve()
                    check(f.parent==folder and f.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and f.is_file(),f'配图不可读取 {name}')
        img = d.get('photo')
        if img:
            check(d.get('credit') in sources, f'D{i} 照片缺出处')
            if img.startswith('https://'):
                url(img)
            else:
                f = (folder / img).resolve()
                fmt = {'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.webp':'webp'}.get(f.suffix.lower())
                check(f.parent == folder and fmt and f.is_file(), f'D{i} 图片文件无效')
                d['photo'] = 'data:image/' + fmt + ';base64,' + base64.b64encode(f.read_bytes()).decode('ascii')
    for item, detail, key in t['bookings']:
        check(item and detail and key in sources, f'预订缺信息或来源 {item}')
    for item, lo, hi, note in t['costs']:
        check(item and note and ((lo is None and hi is None) or
              (number(lo) and number(hi) and lo <= hi)), f'金额区间或依据错误 {item}')
    if 'info' in t:
        info=t['info']
        fields(info, 'start end allocation')
        indexes=[i for k in ('transport','stay','rental','passes') for i in info.get(k,[])]
        check(all(type(i) is int for i in indexes) and sorted(indexes)==list(range(len(t['bookings']))), '预订条目须逐一分类且不重复')
        check(len(info['weights'])==len(t['costs'])==len(info['labels']), '费用列数与分摊组数不一致')
        for col,weights in enumerate(info['weights']):
            check(len(weights)==count and all(number(v) for v in weights) and sum(weights)>0, f'费用列 {col} 每日权重错误')
        blocks=[i for i,d in enumerate(days[:-1]) if not i or d['stay']!=days[i-1]['stay']]
        check(len(blocks)==len(info.get('stays',[])), '住宿摘要与连续住宿段数不符')
        for start,stop,stay in zip(blocks,blocks[1:]+[count-1],info.get('stays',[])):
            name,room,amenity,cancel,key,col=stay
            check(name and room and amenity and cancel and key in sources, f'住宿信息不全 {name}')
            check(type(col) is int and 0<=col<len(t['costs']), f'住宿费用索引无效 {name}')
            weights=info['weights'][col]
            check(all(x>0 for x in weights[start:stop]) and weights[-1]==0,f'房费必须只计在入住夜 {name}')


def prepare(t, src, strict, option=None):
    if strict:
        check('info' in t, '请按 references/web.md 补全行程与预算分栏 info')
    if strict and 'pace' not in t:
        raise ValueError('缺少路线审查数据，见 references/planning.md')
    if 'pace' in t:
        rows, errors, pending = audit(t)
        for warning in pending:
            print('需判断', warning)
        if strict:
            check(not errors, '\n'.join(errors))
            verify_review(src.resolve().parent,t,option)
        for d, row in zip(t['days'], rows):
            d['minutes'] = row[2:8]
            d['steps'] = [[a+'–'+b, start if start==end else start+' → '+end,
                           start, note] for a,b,mode,start,end,note,ref in d['blocks']]
            if strict:
                visits = [b for b in d['blocks'] if b[2]=='visit']
                pins = d.get('visitPins', [])
                check(len(pins)==len(visits),f"D{row[0]} 请逐个核对游览段的地图落点 visitPins")
                for pin, block in zip(pins,visits):
                    check(type(pin) is int and 0<=pin<len(d['spots']),
                          f"D{row[0]} {block[0]} 缺少可核对的游览地点，先保留草稿")
                names = {spot[0] for spot in d['spots']}
                for a,b,mode,start,end,note,ref in d['blocks']:
                    if mode=='drive':
                        missing=[stop for stop in (start,end) if stop not in names]
                        check(not missing,f"D{row[0]} {a} 缺少驾车落点 {missing}，请标出实际可通车的公共入口，勿用区域中心代替")
                    if mode in ('drive','move') and start != end:
                        check(any(v[1:3]==[start,end] and (v[3]=='driving')==(mode=='drive')
                                  for v in d.get('legs',[])),
                              f"D{row[0]} {a} 请核对导航 {start} → {end} 及方式")
    photos_before=[d.get('photo') for d in t['days']]
    validate(t, src.resolve().parent)
    if strict:
        validate_prices(t)
    for i,d in enumerate(t['days'],1):
        if strict:
            fields(d,'story activity')
            check(d.get('steps') and d.get('tip'),f'D{i} 补全分段走法、导航和当天关键提示')
            check(d.get('picks'), f'D{i} 缺图文推荐')
            photos=[p[4] for p in d['picks'] if p[4]]
            check(len(set(photos))==len(photos) and photos_before[i-1] not in photos,
                  f'D{i} 同一张图不应重复展示')
            if not photos or not d.get('photo'):
                check(str(d.get('photoGap') or '').strip(),f'D{i} 缺主图或推荐配图，请补图或在 photoGap 说明原因')
            unchecked=list(missing_stations(d,t['sources']))
            check(not unchecked, f'D{i} 请按出行日期搜索站点停用、施工、过站不停和出口公告，填写 stationChecks {unchecked}')
        for pick in d.get('picks',[]):
            if pick[4] and not pick[4].startswith('https://'):
                f=src.resolve().parent/pick[4]
                fmt=f.suffix.lower()[1:].replace('jpg','jpeg')
                pick[4]='data:image/'+fmt+';base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
    return t


def build(src, strict=False):
    raw = json.loads(src.read_text(encoding='utf-8'))
    alternatives=list(choices(raw))
    t=prepare(raw,src,strict)
    t.pop('variants',None)
    variants=[]
    points_by_day=[d['spots'][:] for d in t['days']]
    all_bases=t.get('bases',[])[:]
    for label,when,alt in alternatives:
        try:
            prepare(alt,src,strict,label)
        except ValueError as err:
            raise ValueError(f'方案 {label} {err}') from err
        variants.append([label,when,differences(t,alt)])
        all_bases.extend(alt.get('bases',[]))
        for i,day in enumerate(alt['days']):
            points_by_day[i].extend(day['spots'])
    html = (ASSETS / 'page.html').read_text(encoding='utf-8')
    for key in ('leaflet.css','leaflet.js','leaflet-LICENSE','tips.js','tips.css'):
        html = html.replace('@@'+key+'@@', (ASSETS / key).read_text(encoding='utf-8'))
    html=html.replace('@@OPTIONS@@',json.dumps(variants,ensure_ascii=False,allow_nan=False).replace('<',r'\u003c'))
    map_path = src.resolve().parent / 'map.json'
    base = backdrop(map_path)
    details = {}
    base_zoom = None
    if base:
        layers = json.loads(map_path.read_text(encoding='utf8'))
        base_zoom = layers.get('zoom')
        if base_zoom is not None:
            check(type(base_zoom) is int and 0<=base_zoom<=20, '底图层级错误')
        for index,layer in layers.get('details',{}).items():
            i = int(index)
            check(0<=i<len(t['days']), '多余的每日底图')
            svg,(south,west,north,east),_=draw(layer)
            check(-86<south<north<86 and -181<west<east<181, '日图范围错误')
            resolution=layer['zoom']
            check(type(resolution) is int and 0<=resolution<=20,'日图层级错误')
            for name,lat,lon,*_ in points_by_day[i]:
                check(south<=lat<=north and west<=lon<=east, f'D{i+1} {name} 超出日图')
            details[i]=[svg,[[south,west],[north,east]],resolution]
    html=html.replace('@@DETAILS@@',json.dumps(details,allow_nan=False).replace('<',r'\u003c')).replace('@@ZOOM@@',json.dumps(base_zoom))
    if base:
        s,w,n,e = base[1]
        check(-86<s<n<86 and -181<w<e<181, '底图坐标错误')
        if strict:
            points = all_bases + [p for locs in points_by_day for p in locs]
            for name,lat,lon,*_ in points:
                check(s<=lat<=n and w<=lon<=e, f'{name} 超出内置地图')
        bounds = [[s,w],[n,e]]
    else:
        bounds = None
    html = html.replace('@@BOUNDS@@',json.dumps(bounds)).replace('@@FALLBACK@@',fallback(t,base))
    data = json.dumps(t, ensure_ascii=False, allow_nan=False).replace('<', r'\u003c')
    out = src.with_name('index.html')
    check(src.resolve() != out.resolve(), '输入必须是 JSON 文件')
    out.write_text(html.replace('@@TRIP@@', data), encoding='utf-8')
    print(out, len(t['days']), '天', len(t['sources']), '项来源')


if __name__ == '__main__':
    build(Path(sys.argv[1]), '--check-delivery' in sys.argv[2:])
