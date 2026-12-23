"""Use supplied route geometry. Never interpolate a connection between stops."""
from math import radians, sin, cos, asin, sqrt, isfinite


def distance(a,b):
    lat, lon = map(radians, a)
    other, east = map(radians, b)
    h = sin((lat-other)/2)**2 + cos(lat)*cos(other)*sin((lon-east)/2)**2
    return 12742000*asin(sqrt(min(1,h)))


def validate_traces(day, sources):
    seen = set()
    for leg, start, finish, source, line in day.get('traces', []):
        if not all(type(i) is int and 0 <= i < size for i, size in
                   ((leg,len(day.get('legs',[]))),(start,len(day['spots'])),(finish,len(day['spots'])))):
            raise ValueError('轨迹没有对应的导航或地点')
        if not source or source not in sources or leg in seen:
            raise ValueError('轨迹缺来源或重复')
        seen.add(leg)
        _, a, b, mode = day['legs'][leg]
        p, q = day['spots'][start], day['spots'][finish]
        if (a,b) != (p[0],q[0]):
            raise ValueError('导航目的地与轨迹地点不一致')
        if len(line)<3 or any(len(v)!=2 or not all(isfinite(x) for x in v) or
                             abs(v[0])>90 or abs(v[1])>180 for v in line):
            raise ValueError('需要实际路线坐标，不能仅连接起终点')
        tolerance = 150 if mode=='driving' else 80
        if distance(p[1:3],line[0])>tolerance or distance(q[1:3],line[-1])>tolerance:
            raise ValueError(f'道路吸附点偏离实际入口 {a} → {b}')
        length = sum(distance(x,y) for x,y in zip(line,line[1:]))
        if length < 1:
            raise ValueError('空轨迹')
        if mode=='walking' and 'walkKm' in day and length > day['walkKm']*1000+50:
            raise ValueError('单段步行轨迹超过全天步行量')
