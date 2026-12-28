"""Compile mutually exclusive trip choices, retaining the reviewed base."""
from copy import deepcopy


def expand(base, choice):
    allowed={'label','when','days','costs','info','bookings','tasks','priority',
             'priorityPage','intro','bases','priceChecks','packing'}
    extra=set(choice)-allowed
    if extra:
        raise ValueError(f'方案不允许更改这些字段 {sorted(extra)}')
    for k in ('label','when'):
        if not isinstance(choice.get(k),str) or not choice[k].strip():
            raise ValueError(f'缺少方案 {k}')
    alt=deepcopy({k:v for k,v in base.items() if k!='variants'})
    for k,v in choice.items():
        if k not in ('label','when','days','info'):
            alt[k]=deepcopy(v)
    if 'info' in choice:
        alt.setdefault('info',{}).update(deepcopy(choice['info']))
    for n,change in choice.get('days',{}).items():
        i=int(n)-1
        if not 0<=i<len(alt['days']) or str(i+1)!=n:
            raise ValueError('方案日期须为从 1 开始的天数')
        if 'blocks' in change and 'why' not in change:
            raise ValueError(f'D{n} 方案需要说明改动后保留什么、舍弃什么')
        day=alt['days'][i]
        if 'blocks' in change and change['blocks']!=day.get('blocks'):
            for key in ('meeting','notice'):
                if day.get(key) and key not in change:
                    raise ValueError(f'D{n} 时间线变化，请重核 {key} 或显式填写 null')
        day.update(deepcopy(change))
    if alt['costs']==base['costs'] and alt['days']==base['days']:
        raise ValueError('方案未改变任何费用或日程')
    return alt


def choices(base):
    names=set()
    for change in base.get('variants',[]):
        alt=expand(base,change)
        label=change['label'].strip()
        if label in names:
            raise ValueError(f'重复的方案名 {label}')
        names.add(label)
        yield label,change['when'],alt


def differences(base, alt):
    patch={k:v for k,v in alt.items() if k!='days' and base.get(k)!=v}
    patch['days']={str(i):{k:v for k,v in d.items() if base['days'][i].get(k)!=v}
                   for i,d in enumerate(alt['days']) if d!=base['days'][i]}
    return patch
