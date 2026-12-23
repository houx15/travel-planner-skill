"""Build an offline-readable trip file from reviewed data. Requires Python 3.9+."""
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
import base64
import json
import math
import sys
from atlas import backdrop, fallback

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(record, names):
    for name in names.split():
        check(isinstance(record.get(name), str) and record[name].strip(), f'请补充 {name}')


def url(value):
    parts = urlsplit(value)
    check(parts.scheme in ('http', 'https') and parts.hostname and not parts.username, f'网址错误 {value}')


def number(x):
    return type(x) in (float, int) and math.isfinite(x) and x >= 0


def validate(t, folder):
    fields(t, 'title intro start end checked currency')
    date.fromisoformat(t['checked'])
    check(type(t['people']) is int and t['people'] > 0, '人数错误')
    check(t['limit'] is None or number(t['limit']), '预算上限错误')
    for name in ('days', 'costs', 'tasks', 'bookings'):
        check(isinstance(t.get(name), list) and t[name], f'请补充 {name}')
    check(all(isinstance(x, str) and x.strip() for x in t['tasks']), '请填写具体待办')
    sources = t['sources']
    for key, (title, link) in sources.items():
        check(title and key, '缺来源名')
        url(link)
    days = t['days']
    count = (date.fromisoformat(t['end']) - date.fromisoformat(t['start'])).days + 1
    check(len(days) == count, f'日期应有 {count} 天，实际 {len(days)} 天')
    for i, d in enumerate(days, 1):
        fields(d, 'stage title route transport walk extra fallback food')
        check(bool(d.get('stay')) == (i < count), f'D{i} 过夜安排错误')
        if i < count:
            fields(d, 'stay')
        check(number(d['drive']), f'D{i} 驾驶分钟数错误')
        check(d['spots'] and isinstance(d['refs'], list) and d['refs'], f'D{i} 至少需要一站和参考资料')
        check(type(d.get('focus',0)) is int and 0 <= d.get('focus',0)<len(d['spots']),f'D{i} 主景点下标无效')
        for ref in d['refs']:
            check(ref in sources, f'D{i} 缺来源 {ref}')
        for name, lat, lon, desc, key in d['spots']:
            check(name and desc and key in sources, f'D{i} 景点或来源缺失 {key}')
            check(-90 <= lat <= 90 and -180 <= lon <= 180, f'{name} 坐标错误')
        for category,name,description,link,photo,credit in d.get('picks',[]):
            check(category in ('景点','饮食','住宿') and name and description, f'D{i} 推荐不完整')
            check((isinstance(link,str) and link in sources) or (type(link) is int and 0<=link<len(d['spots'])),f'D{i} 推荐链接无效 {name}')
            if photo:
                check(credit in sources, f'D{i} 配图缺来源 {name}')
                if photo.startswith('https://'):
                    url(photo)
                else:
                    f=(folder/photo).resolve()
                    check(f.parent==folder and f.suffix.lower() in ('.png','.jpg','.jpeg','.webp') and f.is_file(),f'配图不可读取 {name}')
        img = d.get('photo')
        if img:
            check(d.get('credit') in sources, f'D{i} 照片缺出处')
            if img.startswith('https://'):
                url(img)
            else:
                f = (folder / img).resolve()
                fmt = {'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.webp':'webp'}.get(f.suffix.lower())
                check(f.parent == folder and fmt and f.is_file(), f'D{i} 图片文件无效')
                d['photo'] = 'data:image/' + fmt + ';base64,' + base64.b64encode(f.read_bytes()).decode('ascii')
    for item, detail, key in t['bookings']:
        check(item and detail and key in sources, f'预订缺信息或来源 {item}')
    for item, lo, hi, note in t['costs']:
        check(item and note and ((lo is None and hi is None) or
              (number(lo) and number(hi) and lo <= hi)), f'金额区间或依据错误 {item}')
    if 'info' in t:
        info=t['info']
        fields(info, 'start end allocation')
        indexes=[i for k in ('transport','stay','rental','passes') for i in info.get(k,[])]
        check(all(type(i) is int for i in indexes) and sorted(indexes)==list(range(len(t['bookings']))), '预订条目须逐一分类且不重复')
        check(len(info['weights'])==len(t['costs'])==len(info['labels']), '费用列数与分摊组数不一致')
        for col,weights in enumerate(info['weights']):
            check(len(weights)==count and all(number(v) for v in weights) and sum(weights)>0, f'费用列 {col} 每日权重错误')
        blocks=[i for i,d in enumerate(days[:-1]) if not i or d['stay']!=days[i-1]['stay']]
        check(len(blocks)==len(info.get('stays',[])), '住宿摘要与连续住宿段数不符')
        for start,stop,stay in zip(blocks,blocks[1:]+[count-1],info.get('stays',[])):
            name,room,amenity,cancel,key,col=stay
            check(name and room and amenity and cancel and key in sources, f'住宿信息不全 {name}')
            check(type(col) is int and 0<=col<len(t['costs']), f'住宿费用索引无效 {name}')
            weights=info['weights'][col]
            check(all(x>0 for x in weights[start:stop]) and weights[-1]==0,f'房费必须只计在入住夜 {name}')


def build(src, strict=False):
    t = json.loads(src.read_text(encoding='utf-8'))
    if strict:
        check('info' in t, '请按 references/web.md 补全行程与预算分栏 info')
    validate(t, src.resolve().parent)
    for i,d in enumerate(t['days'],1):
        if strict:
            fields(d,'story activity')
            check(d.get('picks'), f'D{i} 缺图文推荐')
            photos=[p[4] for p in d['picks'] if p[4]]
            check(len(set(photos))==len(photos) and d.get('photo') not in photos,
                  f'D{i} 同一张图不应重复展示')
            if not photos or not d.get('photo'):
                check(str(d.get('photoGap') or '').strip(),f'D{i} 缺主图或推荐配图，请补图或在 photoGap 说明原因')
        for pick in d.get('picks',[]):
            if pick[4] and not pick[4].startswith('https://'):
                f=src.resolve().parent/pick[4]
                fmt=f.suffix.lower()[1:].replace('jpg','jpeg')
                pick[4]='data:image/'+fmt+';base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
    html = (ASSETS / 'page.html').read_text(encoding='utf-8')
    for key in ('leaflet.css','leaflet.js','leaflet-LICENSE'):
        html = html.replace('@@'+key+'@@', (ASSETS / key).read_text(encoding='utf-8'))
    base = backdrop(src.resolve().parent / 'map.json')
    if base:
        s,w,n,e = base[1]
        check(-86<s<n<86 and -181<w<e<181, '底图坐标错误')
        bounds = [[s,w],[n,e]]
    else:
        bounds = None
    html = html.replace('@@BOUNDS@@',json.dumps(bounds)).replace('@@FALLBACK@@',fallback(t,base))
    data = json.dumps(t, ensure_ascii=False, allow_nan=False).replace('<', r'\u003c')
    out = src.with_name('index.html')
    check(src.resolve() != out.resolve(), '输入必须是 JSON 文件')
    out.write_text(html.replace('@@TRIP@@', data), encoding='utf-8')
    print(out, len(t['days']), '天', len(t['sources']), '项来源')


if __name__ == '__main__':
    build(Path(sys.argv[1]), '--check-delivery' in sys.argv[2:])
