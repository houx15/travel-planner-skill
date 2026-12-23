"""Synthetic examples only. No agent receives a solution from this folder."""
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'travel-planner/scripts'))
from build import build


def fixture():
    raw=(ROOT/'travel-planner/references/web.md').read_text()
    trip=json.loads(re.search(r'```json\n(.*?)\n```',raw,re.S)[1])
    trip.update(title='测试线路',primaryLabel='上午出发',
        pace=dict(minVisit=240,maxWalk=8,maxDrive=None,extendedDrive=None,extendedDays=0),
        info=dict(start='09:00 出发',end='结束',transport=[0],allocation='测试',
                  labels=['交通','餐费'],weights=[[1],[1]]))
    trip['days'][0].update(kind='full',why='看馆',walkKm=3,visitPins=[0],
        story='上午入馆',activity='步行',picks=[['景点','馆','画廊',0,'','']],
        photoGap='仅用于程序测试',tip=['决定','提前看天气'],
        stationChecks={n:['a','测试'] for n in 'AB'},
        legs=[['公交','A','B','transit']],blocks=[
            ['09:00','09:30','move','A','B','公交','a'],
            ['09:30','13:30','visit','B','B','看展','a']])
    checks=deepcopy(trip['priceChecks'])
    checks['餐费'][1]='预留'
    trip['variants']=[dict(label='稍晚出发',priceChecks=checks,when='晚起时使用，少看庭园',
        days={'1':dict(stationChecks={n:['a','测试'] for n in 'CB'},blocks=[['10:00','10:30','move','C','B','改从 C 出发','a'],
                                ['10:30','14:30','visit','B','B','只看室内','a']],
                       story='十点半入馆',legs=[['公交','C','B','transit']],why='略过庭园')},
        costs=[['交通',50,50,'实测单价'],['餐费',60,65,'午饭']],
        info=dict(start='10:00 出发'))]
    return trip


def save(root,data):
    path=root/'trip.json'
    path.write_text(json.dumps(data))
    for name in ('reservations.md','route-review.md'):
        (root/name).write_text('programmatic test')
    (root/'plan.json').write_text(json.dumps(data))
    return path


class Options(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.data=fixture()
        self.alt=self.data['variants'][0]

    def test_changed_schedule(self):
        build(save(self.root,self.data),True)
        markup=(self.root/'index.html').read_text()
        model=json.loads(re.search('id="alternatives">(.*?)</script>',markup)[1])
        delta=model[0][2]
        self.assertEqual(delta['days']['0']['steps'][0][0],'10:00–10:30')
        self.assertEqual(delta['costs'][0][1],50)
        self.assertEqual(delta['info']['start'],'10:00 出发')
        self.assertNotIn('photo',delta['days']['0'])

    def test_missing_public_authority(self):
        self.data['priceChecks']['交通'][1:3]=['公共票价',['a','a']]
        with self.assertRaisesRegex(ValueError,'主管单位'):
            build(save(self.root,self.data),True)

    def test_missing_option_price(self):
        self.alt['costs'][0][0]='新车票'
        with self.assertRaisesRegex(ValueError,'priceChecks'):
            build(save(self.root,self.data),True)

    def test_wrong_price_day(self):
        self.data['priceChecks']['交通'][0]='2027-01-02'
        with self.assertRaisesRegex(ValueError,'priceChecks'):
            build(save(self.root,self.data),True)

    def test_wrong_leg(self):
        del self.alt['days']['1']['legs']
        with self.assertRaisesRegex(ValueError,'核对导航'):
            build(save(self.root,self.data),True)

    def test_unreviewed_price(self):
        path=save(self.root,self.data)
        self.alt['costs'][1][2]=100
        path.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,'costs'):
            build(path,True)

    def test_inadequate_day(self):
        self.alt['days']['1']['blocks'][-1][1]='11:20'
        with self.assertRaisesRegex(ValueError,'净体验仅 50'):
            build(save(self.root,self.data),True)

    def test_missing_car_park(self):
        self.data.pop('variants')
        d=self.data['days'][0]
        d['drive']=30
        d['blocks'][0][2]='drive'
        d['legs'][0][3]='driving'
        with self.assertRaisesRegex(ValueError,'驾车落点'):
            build(save(self.root,self.data),True)

    def test_limit_override(self):
        self.alt['limit']=400
        with self.assertRaisesRegex(ValueError,'不允许'):
            build(save(self.root,self.data),True)


if __name__=='__main__':
    path=Path(sys.argv[1])
    path.mkdir(exist_ok=True,parents=True)
    build(save(path,fixture()),True)
