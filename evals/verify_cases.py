"""Verify concrete invariants in outputs from the independent scenarios."""
import json
from pathlib import Path
from datetime import date
import sys
import re


sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from check_plan import audit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def review(folder, key, dates, n, people, limit, currency, browser=True):
    t = load(folder/'trip.json')
    html = (folder/'index.html').read_text(encoding='utf-8')
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',html,re.S)[1])
    days = t['days']
    require((t['start'],t['end']) == dates, 'date shift')
    require(t['people']==people and t['limit']==limit and t['currency']==currency,'budget inputs')
    require(len(days)==n and sum(bool(d.get('stay')) for d in days)==n-1,'day/night count')
    rows, errors, review_notes = audit(t)
    require(not errors, str(errors))
    for row,d in zip(rows,days):
        d['minutes']=list(row[2:8])
        d['steps']=[[a+'–'+b, start if start==end else start+' → '+end,start,note]
                    for a,b,mode,start,end,note,ref in d['blocks']]
    print(key,'还要独立核实',review_notes)
    for obj in (data,t):
        for d in obj['days']:
            if str(d.get('photo','')).startswith('data:') or (d.get('photo') and not d['photo'].startswith('https:')):
                d['photo'] = '[local image]'
            for pick in d.get('picks',[]):
                if pick[4] and not pick[4].startswith('https:'):
                    pick[4]='[local image]'
    # Alternate changes are compiled separately. Test their actual selection with options.cjs.
    expected={k:v for k,v in t.items() if k!='variants'}
    require(data==expected,'HTML inconsistent with trip.json')
    hi=round(sum(item[2] for item in t['costs'] if item[2] is not None),2)
    if key=='philly':
        require(not any(d.get('stay') for d in days), 'unexpected overnight')
        require(not re.search(r'住宿|房费|入住|退房',str(t['costs']+t['tasks']+t['bookings'])), 'unexpected hotel item')
    elif key=='tokyo':
        require(days[0]['stay']==days[1]['stay'], 'hotel change')
    drive = [d['drive'] for d in days]
    if key in ('britain','hokkaido'):
        require(max(drive)<=240 and sum(v>180 for v in drive)<=2,'driving limit')
        require(len({d['stage'] for d in days})>1,'no regional groups')
    else:
        require(not any(drive),'unexpected self-drive')
    if browser:
        logs=load(folder/'browser.json')
        require({x['viewport']['width'] for x in logs}=={390,1366}, 'browser coverage')
        for row in logs:
            require(row['photos']==list(range(1,n+1)) and row['thumbs']==row['expected'] and
                    all(x >= 1 for x in row['thumbs']),key+' incomplete pictures')
            if key=='tokyo':
                require(row['localMap'] and sum(row['thumbs'])>=11,'Tokyo map or picture regression')
            require(row['n']==n and row['bookingLinks']==len(t['bookings']) and
                    row['todoReload'] and row['quoteReload'] and not row['errors'] and
                    (row['baseTiles']>0 or row['localMap']),'browser failure')
    print(key,'days',n,'nights',n-1,'upper estimate',hi,'limit',limit,'missing prices',
          sum(x[1] is None for x in t['costs']),'peak drive',max(drive),'minutes')
    return t


def compare(folder,previous=None,region='britain'):
    limit,currency={'britain':(7500,'GBP'),'hokkaido':(1450000,'JPY')}[region]
    spec=(region,('2027-06-01','2027-06-20'),20,4,limit,currency)
    old=review(previous or folder/'before',*spec,browser=previous is not None)
    new=review(folder,*spec)
    for field in ['stay','route','transport','drive','spots','stage']:
        delta=[i+1 for i,(a,b) in enumerate(zip(old['days'],new['days'])) if a.get(field)!=b.get(field)]
        print(field,delta)
        if field=='stay':
            require(len(delta)==1 and 1<delta[0]<len(new['days'])-1, 'move one middle night')
            n=delta[0]-1
            require(new['days'][n]['stay'] in [old['days'][i]['stay'] for i in (n-1,n+1)], 'not adjacent')
            require(all(new['days'][i]['blocks']!=old['days'][i]['blocks'] for i in (n,n+1)),
                    'recheck both affected days')
    for key in ['tasks','costs','bookings']:
        print(key,'changed' if old[key]!=new[key] else 'unchanged')


if __name__=='__main__':
    folder=Path(sys.argv[1])
    snapshots='--snapshots' in sys.argv
    region='hokkaido' if '--hokkaido' in sys.argv else 'britain'
    review(folder/('one' if snapshots else 'philly'),'philly',('2027-05-15','2027-05-15'),1,2,360,'USD')
    review(folder/('three' if snapshots else 'tokyo'),'tokyo',('2027-04-13','2027-04-15'),3,2,100000,'JPY')
    if '--short' not in sys.argv:
        compare(folder/('twenty' if snapshots else region),
                folder/'twenty-before' if snapshots else None,region)
