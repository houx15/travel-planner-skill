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
