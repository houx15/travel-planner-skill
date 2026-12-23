"""List research questions before pricing and validate the selected rates offline."""
from datetime import date
import json
from pathlib import Path
import sys

from options import choices


def validate_prices(t):
    checks=t.get('priceChecks',{})
    first,last=map(date.fromisoformat,(t['start'],t['end']))
    for title,lo,hi,_ in t['costs']:
        row=checks.get(title) if isinstance(checks,dict) else None
        error=f'priceChecks 缺少 {title} 的适用日期与核价记录，见 references/web.md'
        if not isinstance(row,list) or len(row)!=4:
            raise ValueError(error)
        when,kind,refs,reason=row
        if (kind not in ('公共票价','报价','现价','估算','待查','预留')
                or not isinstance(when,str) or not first<=date.fromisoformat(when)<=last
                or not isinstance(reason,str) or not reason.strip() or not isinstance(refs,list)
                or any(not isinstance(r,str) or r not in t['sources'] for r in refs)):
            raise ValueError(error)
        if not refs and kind!='预留':
            raise ValueError(error)
        if kind=='公共票价' and len({t['sources'][r][1] for r in refs})<2:
            raise ValueError(f'{title} 请查主管单位改价公告或新闻目录，并与票页交叉核实。查不到第二来源用现价标注不确定性')
        if (kind=='待查') != (lo is None or hi is None):
            raise ValueError(f'{title} 待查与金额不一致')


def questions(t):
    for label,route in [('主线',t)]+[(label,r) for label,_,r in choices(t)]:
        print(label,route['start'],route['end'])
        for name,*_ in route['costs']:
            print('·',name)
        print('按下面场馆的原名分别查运营方上级单位。日本用「施設名 観覧料金 改定」「運営法人名 料金改定」并查 pdf。不要限定年份或只搜场馆域名。')
        for name in dict.fromkeys(b[3] for d in route['days'] for b in d['blocks'] if b[2]=='visit'):
            print(' ',name)


if __name__=='__main__':
    questions(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
