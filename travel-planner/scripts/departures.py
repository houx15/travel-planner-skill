"""Direct, fixed-schedule trips in a local GTFS zip. Agency time, no live data."""
from csv import DictReader
from datetime import date, timedelta
from io import TextIOWrapper
from zipfile import ZipFile
from collections import defaultdict
import sys


def table(feed, name):
    path=name+'.txt'
    if path in feed.namelist():
        with TextIOWrapper(feed.open(path),encoding='utf-8-sig',newline='') as csv:
            yield from DictReader(csv)


def active(feed,day):
    stamp=day.strftime('%Y%m%d')
    weekday=('monday','tuesday','wednesday','thursday','friday','saturday','sunday')[day.weekday()]
    services={r['service_id'] for r in table(feed,'calendar')
              if r['start_date']<=stamp<=r['end_date'] and r[weekday]=='1'}
    for r in table(feed,'calendar_dates'):
        if r['date']==stamp:
            if r['exception_type']=='1':
                services.add(r['service_id'])
            else:
                services.discard(r['service_id'])
    return services


def clock(s):
    hh,mm,ss=map(int,s.split(':'))
    return hh*3600+mm*60+ss


def trips(feed,day,origin,dest):
    # Parent stations can encompass multiple platforms.
    ids={s:{s} for s in [origin,dest]}
    for r in table(feed,'stops'):
        parent=r.get('parent_station')
        if parent in ids:
            ids[parent].add(r['stop_id'])
    stops=ids[origin]|ids[dest]
    pairs=defaultdict(list)
    for r in table(feed,'stop_times'):
        if r['stop_id'] in stops:
            pairs[r['trip_id']].append(r)
    calendars={}
    frequency={r['trip_id'] for r in table(feed,'frequencies')}
    for r in table(feed,'trips'):
        tid=r['trip_id']
        if tid in frequency or tid not in pairs:
            continue
        calls=sorted(pairs[tid],key=lambda x:int(x['stop_sequence']))
        for i,a in enumerate(calls):
            if a['stop_id'] not in ids[origin] or not a['departure_time'] or a.get('pickup_type') not in (None,'','0'):
                continue
            offset,start=divmod(clock(a['departure_time']),86400)
            if offset not in calendars:
                calendars[offset]=active(feed,day-timedelta(days=offset))
            if r['service_id'] not in calendars[offset]:
                continue
            for b in calls[i+1:]:
                if b['stop_id'] not in ids[dest] or not b['arrival_time'] or b.get('drop_off_type') not in (None,'','0'):
                    continue
                end=clock(b['arrival_time'])-offset*86400
                if end>start:
                    yield (start,end,r.get('trip_short_name') or tid,r['route_id'],a['stop_id'],b['stop_id'])
                    break


def display(seconds):
    days,t=divmod(seconds,86400)
    return f'{t//3600:02}:{t%3600//60:02}:{t%60:02}'+(f' +{days}d' if days else '')


if __name__=='__main__':
    if len(sys.argv)!=5:
        raise SystemExit('departures.py feed.zip YYYY-MM-DD origin_id destination_id')
    with ZipFile(sys.argv[1]) as f:
        for r in table(f,'feed_info'):
            print('覆盖',r.get('feed_start_date'),r.get('feed_end_date'),r.get('feed_version'))
        results=sorted(trips(f,date.fromisoformat(sys.argv[2]),*sys.argv[3:]))
        for a,b,*rest in results:
            print(display(a),display(b),*rest)
        print(len(results),'个候选。运营方时区。排除频率型、预约上下车。无匹配也要查日期覆盖、站号、临时公告和公司时刻表。不能证明可买。')
