"""Trips which look plausible in a calendar but break on the ground."""
from pathlib import Path
import sys
import unittest
from copy import deepcopy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'travel-planner/scripts'))
from check_plan import audit, challenges


class Route(unittest.TestCase):
    def setUp(self):
        self.day = dict(kind='full',why='步道',walkKm=6,drive=60,fallback='折返',
            blocks=[['08:30','09:00','drive','家','湖','停车','x'],
                    ['09:00','13:00','visit','湖','湖','环湖','x'],
                    ['13:00','14:00','meal','湖','湖','野餐',''],
                    ['14:00','14:30','drive','湖','家','回家','x']])
        self.p = dict(start='2027-02-01',end='2027-02-01',days=[self.day],
            sources={'x':['湖','https://example.org']},limit=100,currency='USD',
            costs=[['交通',20,80,'往返']],
            pace=dict(minVisit=240,maxWalk=7,maxDrive=60,extendedDrive=90,extendedDays=1))

    def reject(self, term):
        self.assertIn(term, ' '.join(audit(self.p)[1]))

    def test_short_transfer(self):
        self.day.update(kind='transfer',reason='下午入住')
        self.day['blocks'][1:2]=[['09:00','09:50','visit','湖','湖','看水鸟','x'],
                                 ['09:50','13:00','rest','湖','湖','等入住','']]
        self.reject('换住日净体验 50')
        self.day['transferException']=dict(constraint='只有一班船',alternative='提前一天，需多住一晚',source='unknown')
        self.reject('transferException')
        self.day['transferException']['source']='x'
        self.assertFalse(audit(self.p)[1])
        self.assertIn('人工核对限制',str(audit(self.p)[2]))

    def test_intentional_slow_transfer(self):
        self.p['pace']['minVisit']=90
        self.day.update(kind='transfer',reason='短途')
        self.day['blocks'][1][1]='09:50'
        self.day['blocks'][2][0]='09:50'
        self.day['blocks'][2][1]='10:15'
        self.day['blocks'][3][:2]=['10:15','10:45']
        self.assertFalse(audit(self.p)[1])

    def test_venue_date(self):
        self.day['blocks'][1][5]='游览湖心城堡'
        self.reject('缺 eventChecks')
        self.day['eventChecks']={'09:00':['2027-02-01','x','举行音乐节','改去水鸟保护区']}
        self.assertFalse(audit(self.p)[1])
        self.p['start']=self.p['end']='2027-02-02'
        self.reject('核对日期 2027-02-02')

    def test_sailing(self):
        self.day['blocks'][1][5]='乘船看湖中岛屿'
        self.reject('核对船班')
        slot=[['08:40','09:10'],240,'x','错过改岸上步行']
        self.day['slots']={'09:00':slot}
        self.reject('未匹配公布班次')
        slot[0]=['09:00']
        slot[1]=180
        self.reject('活动耗时不符')
        slot[1]=240
        self.assertFalse(audit(self.p)[1])
        self.day['slots']={'10:00':slot}
        self.reject('与当前方案的活动不符')

    def test_closed_room(self):
        visit=self.day['blocks'][1]
        visit[5]='博物馆里看古船'
        self.reject('缺 access')
        self.day['access']={'09:00':[['x'],'东侧展厅封闭','西翼壁画',['古船']]}
        self.reject('排除项')
        visit[5]='博物馆里看壁画'
        self.assertFalse(audit(self.p)[1])
        visit[2]='move'
        self.reject('必须对应')

    def test_padded_time(self):
        self.day['blocks'][1:2]=[['09:00','11:00','visit','湖','湖','小径','x'],
                                ['11:00','13:00','visit','湖','湖','林间','x']]
        self.assertIn('支撑 240 分钟',' '.join(audit(self.p)[2]))

    def test_hike(self):
        rows, errors, notes = audit(self.p)
        self.assertFalse(errors)
        self.assertEqual(rows[0][2:8], (240,60,0,60,0,0))
        self.assertIn('240 分钟',str(notes))

    def test_event_search_uses_dates_and_real_venues(self):
        self.p.update(end='2027-02-02',days=[self.day,self.day])
        checks=list(challenges(self.p,audit(self.p)[0]))
        self.assertIn('2027-02-02 活动日历：湖',str(checks))

    def test_padding(self):
        self.day['blocks'][1][1] = self.day['blocks'][2][0] = '09:50'
        self.reject('净体验仅 50')

    def test_pressures_are_not_quotes_or_changes_to_the_plan(self):
        self.p['costs'].append(['车票',None,None,'未知'])
        before=deepcopy(self.p)
        lines=list(challenges(self.p,audit(self.p)[0]))
        self.assertIn('合计最多 20.00 USD',lines[0])
        self.assertIn('驾驶 120 分钟',lines[1])
        self.assertIn('高于下限 0 分钟',lines[-1])
        self.assertEqual(before,self.p)

    def test_recurring_alerts_and_empty_days(self):
        self.day.update(kind='rest', decisions=[['07:00','07:45','查看路况']])
        self.day['blocks'][1][2]='rest'
        self.p.update(end='2027-02-03',days=[self.day]*3)
        lines=list(challenges(self.p,audit(self.p)[0]))
        self.assertIn('3 次要求 07:00',str(lines))
        self.assertIn('D2 整天没有游览',str(lines))

    def test_light_is_not_an_excuse_for_underfill(self):
        self.day.update(kind='light', reason='上午恢复')
        self.day['blocks'][1][1]=self.day['blocks'][2][0]='09:40'
        rows,errors,_=audit(self.p)
        self.assertFalse(errors)
        self.assertIn('轻松日仅 40 分钟',str(list(challenges(self.p,rows))))

    def test_explicit_easy_day(self):
        self.day.update(kind='light')
        self.reject('非普通日')
        self.day.update(reason='约定休息')
        self.day['blocks'][1][1] = self.day['blocks'][2][0] = '09:50'
        self.assertFalse(audit(self.p)[1])

    def test_too_late_to_act(self):
        self.day.update(fallback='若停运，改为 07:30 集合')
        self.reject('提前检查')
        self.day['decisions']=[['08:00','07:30','查停运，改集合时间']]
        self.reject('决定时间')
        self.day['decisions'][0][0]='06:30'
        self.assertFalse(audit(self.p)[1])

    def test_breaks(self):
        self.day['blocks'][1][0]='08:45'
        self.day['blocks'][2][3]='山'
        self.day['blocks'][3][-1]='y'
        for reason in ['重叠','缺少转场','缺可追溯来源']:
            self.reject(reason)

    def test_limits(self):
        self.day.update(walkKm=8,drive=30)
        self.p['pace'].update(maxDrive=30,extendedDrive=55)
        for reason in ['步行量','自驾总时长','驾驶超限']:
            self.reject(reason)

    def test_duplicate(self):
        self.p['end']='2027-02-02'
        second=deepcopy(self.day)
        self.p['days'].append(second)
        self.p['pace']['maxDrive']=50
        second['blocks'][0][3]='别处'
        self.reject('重访')
        self.reject('缺少转场')
        self.reject('延长驾驶')

    def test_budget(self):
        self.p['costs'] += [['食物',30,40,'餐'], ['票',None,None,'未知']]
        self.assertIn('20.00',str(audit(self.p)[2]))
        self.assertIn('缺价',str(audit(self.p)[2]))





class Map(unittest.TestCase):
    def test_wrong_entrance(self):
        from traces import validate_traces
        d=dict(legs=[['去入口','A','B','walking']],spots=[['A',40,0],['B',40.01,0]],
               traces=[[0,0,1,'x',[[40,0],[40.005,.001],[40.01,0]]]])
        validate_traces(d,{'x':1})
        d['spots'][1][1] += .005
        with self.assertRaisesRegex(ValueError,'偏离'):
            validate_traces(d,{'x':1})
        d['traces'][0][4].pop(1)
        with self.assertRaisesRegex(ValueError,'起终点'):
            validate_traces(d,{'x':1})


if __name__=='__main__':
    unittest.main()
