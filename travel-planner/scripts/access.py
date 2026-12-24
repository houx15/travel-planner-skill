"""Tie indoor exhibits and partial openings to the exact scheduled visit."""
import re

VENUE=re.compile(r'美术馆|美術館|博物馆|博物館|museum|gallery|gallerie|musée|展厅|展室|展区|闭室|闭展|闭馆|休館|閉室|部分关闭|局部封闭|部分封闭',re.I)


def check_access(day,sources):
    access=day.get('access',{})
    if not isinstance(access,dict):
        yield 'access 应以参观开始时刻为键'
        return
    visits={a:(name,note) for a,b,mode,name,end,note,ref in day['blocks'] if mode=='visit'}
    for a,(name,note) in visits.items():
        if VENUE.search(name+' '+note) and a not in access:
            yield f'{a} {name} 缺 access，请核对展区、楼层和关闭范围，见 references/planning.md'
    for a,row in access.items():
        if a not in visits or not isinstance(row,list) or len(row)!=4:
            yield f'access {a} 必须对应当前方案的一段参观，并提供四项'
            continue
        refs,restriction,route,exclude=row
        if (not isinstance(refs,list) or not refs or any(not isinstance(r,str) or r not in sources for r in refs)
                or not all(isinstance(x,str) and x.strip() for x in (restriction,route))
                or not isinstance(exclude,list) or any(not isinstance(x,str) or not x.strip() for x in exclude)):
            yield f'access {a} 检查来源、局部限制、可走路径和排除项'
            continue
        for item in exclude:
            if item.casefold() in (visits[a][1]+' '+route).casefold():
                yield f'{a} 参观指引仍有排除项 {item}。仅在限制说明中保留，复查其余区域能否接替。'


# High-risk venues often publish separate visitor and private hire calendars.
EVENT_SITE = re.compile(r'城堡|王宫|宫殿|剧场|剧院|体育场|競技場|球场|竞技场|音乐厅|'
                        r'\b(?:castle|palace|arena|stadium|theatre|amphitheat(?:er|re)|concert hall)\b',re.I)


def check_events(day,sources,day_date):
    checks=day.get('eventChecks',{})
    if not isinstance(checks,dict):
        yield 'eventChecks 应以当前参观时刻为键'
        return
    visits={a:(s,n) for a,b,m,s,e,n,r in day['blocks'] if m=='visit'}
    for start,(place,note) in visits.items():
        if EVENT_SITE.search(place+' '+note) and start not in checks:
            yield f'{start} {place} 缺 eventChecks，单独查场地名、{day_date} 前后活动和清场，见 references/planning.md'
    for start,row in checks.items():
        if start not in visits or not isinstance(row,list) or len(row)!=4:
            yield f'eventChecks {start} 要对应一段参观，并提供日期、活动来源、结论和具体应对'
            continue
        when,ref,finding,action=row
        if when!=day_date or not isinstance(ref,str) or ref not in sources or not all(
                isinstance(s,str) and s.strip() for s in (finding,action)):
            yield f'eventChecks {start} 核对日期 {day_date}、活动来源、结论和应对'
