"""Prepare a local, simplified OSM layer from an Overpass out geom JSON file."""
import json
import math
import sys
from pathlib import Path
from collections import defaultdict


def project(lat):
    return math.degrees(math.asinh(math.tan(math.radians(lat))))


def osm(src, dst, bounds):
    data = json.loads(src.read_text(encoding='utf-8'))
    s,w,n,e = bounds
    top,bottom=project(n),project(s)
    scale=12000/(e-w)
    def xy(p):
        x=round((p['lon']-w)*scale)
        y=round((top-project(p['lat']))*scale)
        return (x,y)
    groups=defaultdict(list)
    for item in data['elements']:
        tags=item.get('tags',{})
        if item['type']!='way' or 'geometry' not in item:continue
        if tags.get('railway')=='rail':key='rail'
        elif 'highway' in tags:key='road' if tags['highway'] in ['tertiary','secondary'] else 'main'
        elif 'waterway' in tags:key='river'
        elif tags.get('natural')=='water':key='water'
        elif tags.get('natural')=='coastline':key='coast'
        elif tags.get('leisure')=='park' or tags.get('landuse')=='forest':key='park'
        else:continue
        line=[]
        for pt in item['geometry']:
            if pt is not None:
                pos=xy(pt)
                if not line or line[-1]!=pos:line.append(pos)
        if len(line)<2:continue
        if key in ('park','water') and line[0]!=line[-1]:continue
        groups[key].append('M'+' '.join(f'{x},{y}' for x,y in line))
    if not groups or data.get('remark'):raise ValueError('Incomplete OSM response')
    layer={'bounds':bounds,'width':12000,'height':round((top-bottom)*scale),
           'paths':{k:''.join(v) for k,v in groups.items()},
           'asof':data['osm3s']['timestamp_osm_base'][:10]}
    dst.write_text(json.dumps(layer,separators=(',',':')),encoding='utf-8')
    print('OpenStreetMap contributors · ODbL',layer['asof'],list(groups))


if __name__=='__main__':
    osm(Path(sys.argv[1]),Path(sys.argv[2]),list(map(float,sys.argv[3:7])))
