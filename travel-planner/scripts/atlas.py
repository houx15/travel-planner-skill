"""Portable map overview. Base paths and pins share Web Mercator coordinates."""
from html import escape
from math import asinh, degrees, radians, tan
import re
import json


def merc(lat):
    return degrees(asinh(tan(radians(max(-85,min(85,lat))))))


def backdrop(path):
    if not path.exists():return ''
    m=json.loads(path.read_text(encoding='utf8'))
    return draw(m)


def draw(m):
    w,h=m['width'],m['height']
    free=m.get('provider')=='OpenFreeMap'
    rule="nonzero" if free else "evenodd"
    provider="openfreemap" if free else "osm"
    assert isinstance(w,int) and isinstance(h,int) and w>0 and h>0
    shapes=[f'<svg data-provider="{provider}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="none"><rect width="100%" height="100%" fill="#f4f1e8"/>']
    for k,color,px in [('park','#c1dbbf',0),('water','#a9d6e3',0),('coast','#78aabc',13),('river','#a9d6e3',29),('road','#dbd5c8',10),('road','#fff',7),('main','#e9c79c',20),('main','#ffefcb',12),('rail','#989c98',7)]:
        d=m['paths'].get(k,'')
        if not d:continue
        if not re.fullmatch(r'[M0-9, -]+',d):raise ValueError('invalid paths')
        attrs=f'fill="{color}" fill-rule="{rule}"' if not px else f'fill="none" stroke="{color}" stroke-width="{px}"'
        shapes.append(f'<path {attrs} d="{d}"/>')
    return ''.join(shapes)+'</svg>',m['bounds'],m['asof']


def fallback(t, base):
    pts=[(i+1,s) for i,d in enumerate(t['days']) for s in d['spots']]
    if t.get('bases'):
        pts=[(row[3]+1,row) for row in t['bases']]
    elif len(t['days'])>1:
        pts=[(i+1,d['spots'][d.get('focus',0)]) for i,d in enumerate(t['days'])]
    if base:
        _,(s,w,n,e),_=base
    else:
        lons=[p[2] for i,p in pts]
        lats=[p[1] for i,p in pts]
        s,n=min(lats),max(lats)
        w,e=min(lons),max(lons)
        x=max(e-w,.005)*.16
        y=max(n-s,.005)*.16
        s,w,n,e=s-y,w-x,n+y,e+x
    def pct(p):
        return 100*(p[2]-w)/(e-w),100*(merc(n)-merc(p[1]))/(merc(n)-merc(s))
    pins=[]
    for j,(i,p) in enumerate(pts):
        x,y=pct(p)
        pins.append(f'<span style="left:{x:.2f}%;top:{y:.2f}%">{i if len(t["days"])>1 else j+1}</span>')
    head='<h1>'+escape(t['title'])+'</h1>'
    days=''.join(f'<h3>D{i+1} · {escape(d["title"])}</h3><p>{escape(d["route"])}</p><p>{escape(d["transport"])}</p>' for i,d in enumerate(t['days']))
    credit='© OpenStreetMap contributors · ODbL · 简化底图' if base else '地点相对位置示意'
    if base and 'data-provider="openfreemap"' in base[0]:
        credit='<a href="https://openfreemap.org/">OpenFreeMap</a> © <a href="https://www.openmaptiles.org/">OpenMapTiles</a> · '+credit
    return head+'<div class="preview">'+('' if not base else base[0])+''.join(pins)+'</div><small>'+credit+' · 下载文件后在浏览器打开可用交互地图与行程预算。</small>'+days
