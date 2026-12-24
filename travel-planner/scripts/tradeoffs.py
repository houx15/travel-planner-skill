"""Compare complete group budgets without imputing missing quotes or approving changes."""
from decimal import Decimal
import json
from pathlib import Path
import sys


def money(value):
    if type(value) not in (int, float, Decimal):
        raise ValueError('金额应为非负数')
    x=Decimal(str(value))
    if not x.is_finite() or x<0:
        raise ValueError('金额应为有限非负数')
    return x


def assess(costs,limit):
    low=high=Decimal(0)
    missing=[]
    if not costs:
        raise ValueError('尚未列出费用')
    for name,lo,hi,why in costs:
        if lo is None and hi is None:
            missing.append(name)
        else:
            a,b=money(lo),money(hi)
            if a>b:
                raise ValueError(f'{name} 高值低于低值')
            low+=a
            high+=b
    cap=money(limit)
    state=('over' if low>cap else 'unknown' if missing else
           'risk' if high>cap else 'within')
    return state,low,high,missing,cap-high


def decision(trip):
    state,low,high,missing,room=assess(trip['costs'],trip['limit'])
    currency=trip['currency']
    cap=money(trip['limit'])
    text=f'有金额项 {low:.2f}–{high:.2f} {currency}。'
    if missing:
        text+='待核 '+ '、'.join(missing)+'。'
        if room>=0:
            text+=f'其余按高值，待核项合计最多 {room:.2f} {currency}。这是采购上限，不能填作报价。'
        else:
            text+=f'已有项按高值就超 {-room:.2f} {currency}，另有缺价。'
        text+='总价未知，不能据此要求加预算。'
    if state=='over':
        text+=f'当前组合的低值已超 {low-cap:.2f} {currency}。不能外推为全目的地不可行。'
    elif state=='risk':
        text+=f'估算跨过上限，低值余 {cap-low:.2f} {currency}，高值超 {-room:.2f} {currency}，先核实哪些开支可控。'
    elif state=='within':
        text+=f'高值余 {room:.2f} {currency}。仍要核实覆盖、依据、库存与变动风险。'
    if state!='within':
        text+='先找满足原条件的替代。若需要取舍，比较具体改法与净损失，等旅客决定。'
    return text


def compare(base,choices):
    yield '原条件　'+decision(base)
    first=assess(base['costs'],base['limit'])
    for choice in choices:
        if any(k in choice and choice[k]!=base.get(k) for k in ('currency','people')):
            raise ValueError('请统一人数与币种，不能用减员或换币种制造节省')
        row={**base,**choice}
        if 'costs' not in choice:
            raise ValueError('每个选项都要列完整费用表')
        current=assess(row['costs'],row['limit'])
        note='至少一侧缺价，不比较全程差额。'
        if not first[3] and not current[3]:
            note=f'与原组合高值差 {current[2]-first[2]:+.2f}，不是保证节省额。'
        yield choice['label']+'　'+decision(row)+note


if __name__=='__main__':
    t=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'),parse_float=Decimal)
    print(*compare(t,t.get('choices',[])),sep='\n')
