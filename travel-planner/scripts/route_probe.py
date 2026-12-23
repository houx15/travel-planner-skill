"""Check one user-selected chain of public stops. No background geocoding or bulk requests."""
from datetime import date
from pathlib import Path
import json
import sys
import time
import urllib.request
import shutil
import subprocess
from traces import validate_traces, distance

HOST='https://routing.openstreetmap.de'
ABOUT='https://github.com/houx15/travel-planner-skill'


def waypoints(day, indexes):
    if not 1<=len(indexes)<=12 or len(set(indexes))!=len(indexes):
        raise ValueError('选一条连续路线，可含 1–12 段，不能重复')
    mode=None
    stops=[]
    for j in indexes:
        if not 0<=j<len(day['legs']):
            raise ValueError('legs 下标超出范围')
        _,a,b,current=day['legs'][j]
        if current not in ('walking','driving') or mode and current!=mode:
            raise ValueError('只能核对单一方式的公共步行或驾车路线，不能代替公交')
        mode=current
        pair=[]
        for end in (a,b):
            ids=[i for i,s in enumerate(day['spots']) if s[0]==end]
            if len(ids)!=1:
                raise ValueError(f'{end} 须在当天 spots 有唯一同名落点')
            pair.append(ids[0])
        if stops and stops[-1]!=pair[0]:
            raise ValueError('路线不连续')
        if not stops:
            stops.append(pair[0])
        stops.append(pair[1])
    code='car' if mode=='driving' else 'foot'
    coords=';'.join(f'{day["spots"][i][2]:.6f},{day["spots"][i][1]:.6f}' for i in stops)
    url=f'{HOST}/routed-{code}/route/v1/driving/{coords}?overview=false&geometries=geojson&steps=true'
    return mode,stops,url


def parse(day,indexes,response):
    mode,stops,url=waypoints(day,indexes)
    if response.get('code')!='Ok':
        raise ValueError('无可用路网结果')
    legs=response['routes'][0]['legs']
    if len(legs)!=len(indexes):
        raise ValueError('返回的路段数不符')
    lines=[]
    result=[]
    key='osm_'+mode+'_'+'_'.join(map(str,indexes))
    for i,(leg,j) in enumerate(zip(legs,indexes)):
        pts=[]
        for step in leg['steps']:
            for lon,lat in step['geometry']['coordinates']:
                point=[lat,lon]
                if not pts or point!=pts[-1]:
                    pts.append(point)
        if not pts:
            raise ValueError('无轨迹')
        a,b=stops[i:i+2]
        offsets=[round(distance(day['spots'][ix][1:3],p)) for ix,p in [(a,pts[0]),(b,pts[-1])]]
        if len(pts)>=3:
            lines.append([j,a,b,key,pts])
        result.append(dict(leg=j,meters=leg['distance'],minutes=round(leg['duration']/60,1),
                           offsets=offsets,geometry=len(pts)>=3))
    facts='、'.join(f"段{x['leg']} {x['meters']}米 约{x['minutes']}分钟" for x in result)
    sources={key:[f'{date.today()} OSRM {mode} · {facts}，未含实时交通、找位或等候。© OpenStreetMap contributors · ODbL',url]}
    validate_traces(dict(day,traces=lines),sources)
    return dict(sources=sources,traces=lines,measurements=result)


def main():
    if len(sys.argv)<5 or sys.argv[1]!='--public':
        sys.exit('用法 route_probe.py --public trip.json 天数(从1起) legs下标(从0起，空格分隔)。仅允许公开地点。')
    trip=json.loads(Path(sys.argv[2]).read_text())
    n=int(sys.argv[3])
    if not 1<=n<=len(trip['days']):
        raise ValueError('日期超出范围')
    day=trip['days'][n-1]
    indexes=list(map(int,sys.argv[4:]))
    _,_,url=waypoints(day,indexes)
    request=urllib.request.Request(url,headers={'User-Agent':f'TravelPlanner-RouteReview/1.0 ({ABOUT})'})
    time.sleep(1.2)
    if shutil.which('curl'):
        data=json.loads(subprocess.check_output(['curl','-q','-fsS','--max-time','24',
              '--max-filesize','6000000','-A',request.get_header('User-agent'),url]))
    else:
        with urllib.request.urlopen(request,timeout=24) as resp:
            data=json.loads(resp.read(6000000))
    report=parse(day,indexes,data)
    source=next(iter(report['sources']))
    report['sources']={f'd{n}_{source}':report['sources'][source]}
    for row in report['traces']:
        row[3]=f'd{n}_{source}'
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
