"""Read an unedited route before the sales copy and the generator's verdict."""
import json
import sys
from datetime import date,timedelta
from pathlib import Path
from hashlib import sha256

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from check_plan import audit, minutes


def inspect(folder):
    path=folder/'plan.json'
    t=json.loads(path.read_text(encoding='utf8'))
    rows, errors, notes=audit(t)
    print('# 路线复核底稿')
    print('\n原始文件指纹',sha256(path.read_bytes()).hexdigest())
    for i,kind,visit,drive,move,meal,buffer,rest,km in rows:
        d=t['days'][i-1]
        day=date.fromisoformat(t['start'])+timedelta(days=i-1)
        print(f'\n## D{i} · {day} 周{"一二三四五六日"[day.weekday()]} · {kind}')
        print(f'\n游览 {visit} 分钟，开车 {drive} 分钟，其他移动 {move} 分钟，步行 {km} 公里，缓冲 {buffer} 分钟。\n')
        for a,b,mode,start,end,note,ref in d['blocks']:
            target=start if start==end else f'{start} → {end}'
            source='[依据]('+t['sources'][ref][1]+')' if ref in t['sources'] else ''
            print(f'- {a}–{b} {mode} {target} · {note} {source}')
        print('\n备选',d['fallback'])
    print('\n## 隐去地名后的体验比较\n')
    for i,d in enumerate(t['days'],1):
        actions=[]
        for a,b,mode,start,end,note,ref in d['blocks']:
            if mode=='visit':
                actions.append(str(minutes(b)-minutes(a))+' 分 '+note.replace(start,'…').replace(end,'…'))
        print(f'- D{i}', ' / '.join(actions) or '无游览')
    print('\n## 成本与尚待核实的问题\n')
    for k,lo,hi,why in t['costs']:
        print('-',k,lo,'–',hi,why)
    for s in notes+errors:
        print('-',s)
    print('\n待评审人逐日核实。请另写最弱日、最像两天、一个行不通的条件与证据。')
    return int(bool(errors))


if __name__=='__main__':
    sys.exit(inspect(Path(sys.argv[1])))
