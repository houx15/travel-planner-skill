"""List active passenger stops for every route. No network and no automatic truth claim."""
from datetime import date, timedelta
import json
from pathlib import Path
import sys

from options import choices


def stops(day):
    return list(dict.fromkeys(station for _,a,b,mode in day.get('legs',[])
                              if mode=='transit' for station in (a,b)))


def missing(day, sources):
    records=day.get('stationChecks',{})
    for station in stops(day):
        item=records.get(station) if isinstance(records,dict) else None
        if not (isinstance(item,list) and len(item)==2 and isinstance(item[0],str)
                and item[0] in sources and isinstance(item[1],str) and item[1].strip()):
            yield station


def searches(trip):
    start=date.fromisoformat(trip['start'])
    seen=set()
    for label,_,route in [('主线','',trip), *choices(trip)]:
        for i,day in enumerate(route['days']):
            for name in stops(day):
                if (i,name) not in seen:
                    seen.add((i,name))
                    when=start+timedelta(days=i)
                    yield f'{label} D{i+1} {when} · {name} · {when.year} station closed bypass construction service alerts / 工事 通過 運休 出口閉鎖'


if __name__=='__main__':
    print(*searches(json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))),sep='\n')
    print('逐条用当地语言在运营商公告中搜索。核对整站、站台、出入口及换乘通道的适用日期。未发现公告不能保证正常。')
