"""Index local research pages for human review. Does not fetch or license images."""
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote,quote


def clean(markup):
    return ' '.join(html.unescape(re.sub('<[^>]+>',' ',markup)).split())


def extract(markup):
    data=markup.replace('&#95;','_')
    def first(pattern):
        result=re.search(pattern,data,re.S|re.I)
        return clean(result[1]) if result else ''
    name=first(r'<title>(.*?)</title>')
    if 'class="fullImageLink"' not in data:
        files=re.findall(r'/commons/(?:thumb/)?[a-f0-9]/[a-f0-9]{2}/([^/"?#]+?\.(?:jpe?g|png|webp))(?=[/?"#])',data,re.I)
        candidates=['https://commons.wikimedia.org/wiki/File:'+quote(unquote(f),safe='_-.,()') for f in files]
        return dict(page=name,candidates=list(dict.fromkeys(candidates)))
    author=first(r'id="fileinfotpl_aut".*?</td>\s*<td[^>]*>(.*?)</td>')
    subject=first(r'id="fileinfotpl_desc".*?</td>\s*<td[^>]*>(.*?)</td>')
    rights=list(dict.fromkeys(clean(x) for x in re.findall(r'class="licensetpl_(?:short|link)"[^>]*>(.*?)</span>',data,re.S)))
    preview=first(r'class="fullImageLink".*?<img[^>]*?src="(https://(?:thumb|upload)\.wikimedia\.org/[^"]+)"')
    return dict(page=name,subject=subject[:350],author=author,licenseHints=rights,preview=preview,
                review='人工对照原页作者、许可全文、照片主体、拍摄位置与使用场景')


if __name__=='__main__':
    for arg in sys.argv[1:]:
        src=Path(arg)
        print(json.dumps(dict(file=src.name,**extract(src.read_text(encoding='utf8'))),ensure_ascii=False))
