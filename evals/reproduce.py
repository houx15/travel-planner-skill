"""Verify original output by rebuilding trusted sources in a clean folder."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from build import build


def compare(root):
    src=root/'trip.json'
    trip=json.loads(src.read_text(encoding='utf8'))
    plan=json.loads((root/'plan.json').read_text(encoding='utf8'))
    for name in ('start','end','people','pace','costs','currency','limit'):
        if trip[name]!=plan[name]:
            raise ValueError(f'路线与网页的 {name} 不一致')
    if len(trip['days'])!=len(plan['days']):
        raise ValueError('天数不同')
    for n,(d,approved) in enumerate(zip(trip['days'],plan['days']),1):
        for field in ('blocks','fallback','walkKm','drive','kind','decisions','why'):
            if d.get(field)!=approved.get(field):
                raise ValueError(f'D{n} {field} 与审阅稿不同')
        for *_,ref in d['blocks']:
            if ref and plan['sources'][ref]!=trip['sources'][ref]:
                raise ValueError(f'D{n} {ref} 依据变化')
    with tempfile.TemporaryDirectory() as tmp:
        scratch=Path(tmp)
        for f in root.iterdir():
            if f.is_file() and not f.is_symlink() and (f.name in ('map.json','trip.json') or
                    f.suffix.lower() in ('.png','.jpg','.jpeg','.webp')):
                copyfile(f,scratch/f.name)
        build(scratch/'trip.json',True)
        page=(root/'index.html').read_bytes()
        print(sha256(page).hexdigest(),root.name)
        if page!=(scratch/'index.html').read_bytes():
            raise ValueError('页面与原生模板重建结果不同，请检查模板版本或人工修改')


if __name__=='__main__':
    compare(Path(sys.argv[1]))
