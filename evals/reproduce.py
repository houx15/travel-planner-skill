"""Verify original output by rebuilding trusted sources in a clean folder."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from build import build


def compare(root):
    with tempfile.TemporaryDirectory() as tmp:
        scratch=Path(tmp)
        for f in root.iterdir():
            if f.is_file() and not f.is_symlink() and (f.name in ('map.json','trip.json','plan.json','route-review.md','reservations.md') or
                    f.suffix.lower() in ('.png','.jpg','.jpeg','.webp')):
                copyfile(f,scratch/f.name)
        build(scratch/'trip.json',True)
        page=(root/'index.html').read_bytes()
        print(sha256(page).hexdigest(),root.name)
        if page!=(scratch/'index.html').read_bytes():
            raise ValueError('页面与原生模板重建结果不同，请检查模板版本或人工修改')


if __name__=='__main__':
    compare(Path(sys.argv[1]))
