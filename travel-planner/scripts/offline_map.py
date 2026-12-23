"""Small, bounded OpenFreeMap regional overview from public stops. Python 3.9+.
Only decodes the MVT line/polygon fields used by the renderer.
https://github.com/mapbox/vector-tile-spec/blob/master/2.1/README.md
"""
from collections import defaultdict
from options import choices
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
import gzip
import json
import math
import re
import sys

from atlas import merc

AGENT = 'TravelPlannerSkill/0.2 (+https://github.com/houx15/travel-planner-skill)'
BASE = 'https://tiles.openfreemap.org/planet'
CAP = 32_000_000


def fetch(url, limit):
    req = Request(url, headers={'User-Agent': AGENT, 'Accept-Encoding':'gzip'})
    with urlopen(req, timeout=22) as r:
        data = r.read(limit + 1)
    if len(data)>limit:
        raise ValueError('区域过大，停止获取地图')
    return data


def unpack(data):
    return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data


def varint(data, i):
    v = 0
    for shift in range(0,70,7):
        b = data[i]
        i += 1
        v |= (b & 127) << shift
        if b < 128:
            return v,i
    raise ValueError('Invalid protobuf integer')


def fields(data):
    i = 0
    while i < len(data):
        f,i = varint(data,i)
        wire = f & 7
        if wire == 0:
            obj,i = varint(data,i)
        elif wire == 2:
            size,i = varint(data,i)
            obj = data[i:i+size]
            i += size
        elif wire in (1,5):
            i += 8 if wire == 1 else 4
            continue
        else:
            raise ValueError('Invalid protobuf field')
        if i > len(data):
            raise ValueError('Truncated map data')
        yield f>>3, obj


def numbers(data):
    pos = 0
    while pos < len(data):
        n,pos = varint(data,pos)
        yield n


def paths(data,dx,dy,scale):
    values=iter(numbers(data))
    x=y=0
    result=[]
    for command in values:
        op,count = command&7,command>>3
        if op==7:  # closed automatically for SVG fills
            continue
        if op not in (1,2):
            raise ValueError('Invalid MVT geometry')
        for _ in range(count):
            a,b=next(values),next(values)
            x += (a >> 1) ^ -(a & 1)
            y += (b >> 1) ^ -(b & 1)
            result.append(('M' if op==1 else ' ')+str(round(dx+x*scale))+','+str(round(dy+y*scale)))
    return ''.join(result)


def select(name, category):
    if name == b'water':
        return 'water'
    if name == b'waterway':
        return 'river'
    if name == b'park' or name == b'landcover' and category in (b'wood',b'grass'):
        return 'park'
    if name == b'transportation':
        if category in (b'rail',b'transit'):
            return 'rail'
        if category in (b'motorway',b'trunk',b'primary',b'secondary'):
            return 'main'
        if category in (b'tertiary',b'minor',b'residential',b'unclassified'):
            return 'road'


def decode(tile, dx, dy, tile_size, output):
    for field,raw in fields(tile):
        if field != 3:
            continue
        layer=defaultdict(list)
        for k,v in fields(raw):
            layer[k].append(v)
        name=layer[1][0]
        if name not in (b'water',b'waterway',b'landcover',b'park',b'transportation'):
            continue
        values=[dict(fields(v)).get(1) for v in layer[4]]
        for feature in layer[2]:
            obj=dict(fields(feature))
            if obj.get(3) not in (2,3):
                continue
            tags=iter(numbers(obj.get(2,b'')))
            category=next((values[v] for k,v in zip(tags,tags) if layer[3][k]==b'class'),None)
            key=select(name,category)
            if key:
                output[key].append(paths(obj[4],dx,dy,tile_size/(layer[5] or [4096])[0]))


TILE_LIMIT = 120


def region(t, max_zoom=13):
    pts=t.get('bases',[])+[p for d in t['days'] for p in d['spots']]
    xs=[p[2] for p in pts]
    ys=[p[1] for p in pts]
    if max(xs)-min(xs)>180 or max(map(abs,ys))>84:
        raise ValueError('跨日界线或极地请改用分区地图')
    for z in range(max_zoom,1,-1):
        n=2**z
        x0,x1=[(v+180)*n/360 for v in (min(xs),max(xs))]
        y0,y1=[(180-merc(v))*n/360 for v in (max(ys),min(ys))]
        pad=max(.25,.21*max(x1-x0,y1-y0))
        w,e=max(0,math.floor(x0-pad)),min(n,math.ceil(x1+pad))
        north,south=max(0,math.floor(y0-pad)),min(n,math.ceil(y1+pad))
        if (e-w)*(south-north)<=12:
            return z,w,north,e,south
    raise ValueError('请按地区分别准备底图')


def tile_keys(box):
    z,w,n,e,s=box
    return {(z,x,y) for x in range(w,e) for y in range(n,s)}


def day_boxes(days, whole, limit=TILE_LIMIT):
    """Spend the existing tile allowance across dates before any downloads."""
    options = {}
    for i,day in enumerate(days):
        boxes = []
        z = 13
        while z > whole[0]:
            box = region(dict(days=[day]),z)
            if box[0] <= whole[0]:
                break
            boxes.append(box)
            z = box[0] - 1
        if boxes:
            options[i] = boxes + [whole]
    selected = {i:boxes[0] for i,boxes in options.items()}
    while True:
        keys = tile_keys(whole)
        for box in selected.values():
            keys.update(tile_keys(box))
        if len(keys) <= limit:
            break
        candidates = []
        for i,box in selected.items():
            if box == whole:
                continue
            others = tile_keys(whole)
            for j,other in selected.items():
                if j != i:
                    others.update(tile_keys(other))
            for small in options[i]:
                if small[0] >= box[0]:
                    continue
                saved = len(keys) - len(others | tile_keys(small))
                # Preserve local detail on all days ahead of extra zoom on one.
                penalty = (options[i][0][0] - small[0])**2
                if small == whole:
                    penalty += 1000
                candidates.append((saved/penalty, -penalty, i, small))
        if not candidates:
            raise ValueError('全程总览超过地图预算')
        _,_,idx,replacement=max(candidates)
        selected[idx] = replacement
    return {i:box for i,box in selected.items() if box != whole}


class Tiles:
    def __init__(self):
        template = json.loads(unpack(fetch(BASE,2_000_000)))['tiles'][0]
        if not template.startswith(BASE+'/'):
            raise ValueError('Unexpected tile host')
        self.template = template
        self.cache = {}
        self.remaining = CAP

    def get(self,z,x,y):
        key=(z,x,y)
        if key not in self.cache:
            if len(self.cache)>=TILE_LIMIT or self.remaining<500_000:
                raise ValueError('已达小区域地图预算，余下地点仅显示标记')
            data=fetch(self.template.format(z=z,x=x,y=y),self.remaining)
            self.remaining-=len(data)
            self.cache[key]=data
        return unpack(self.cache[key])


def layer_for(bounds,tiles):
    z,w,n,e,s=bounds
    template=tiles.template
    size=12000/(e-w)
    output=defaultdict(list)
    for x in range(w,e):
        for y in range(n,s):
            decode(tiles.get(z,x,y),(x-w)*size,(y-n)*size,size,output)
    if not output:
        raise ValueError('缺少地图数据')
    def lat(y):
        return math.degrees(math.atan(math.sinh(math.pi*(1-2*y/2**z))))
    def lon(x):
        return x*360/2**z-180
    bounds=[lat(s),lon(w),lat(n),lon(e)]
    version=re.search(r'/(\d{8})_',template)
    layer=dict(bounds=bounds,width=12000,height=round((s-n)*size),
               paths={k:''.join(v) for k,v in output.items()},
               provider='OpenFreeMap',source=template,zoom=z,
               asof=version[1] if version else str(date.today()))
    return layer


def prepare(src):
    target=src.with_name('map.json')
    if target.exists():
        raise ValueError('已有 map.json，请先保留旧版并改名')
    trip=json.loads(src.read_text(encoding='utf-8'))
    alternatives=list(choices(trip))
    for _,_,alt in alternatives:
        trip.setdefault('bases',[]).extend(alt.get('bases',[]))
        for day,other in zip(trip['days'],alt['days']):
            day['spots'].extend(other['spots'])
    whole=region(trip)
    tiles=Tiles()
    layer=layer_for(whole,tiles)
    if whole[0]<12:
        layer['details']={}
        for i,box in day_boxes(trip['days'],whole).items():
            try:
                layer['details'][str(i)]=layer_for(box,tiles)
            except (OSError,ValueError) as err:
                print(f'D{i+1} 无精细底图',err,file=sys.stderr)
                continue
    target.write_text(json.dumps(layer,separators=(',',':')),encoding='utf-8')
    print(target, 'OpenFreeMap © OpenMapTiles · OpenStreetMap contributors ODbL',
          whole[0],len(tiles.cache),CAP-tiles.remaining,len(layer.get('details',{})))


if __name__=='__main__':
    prepare(Path(sys.argv[1]))
