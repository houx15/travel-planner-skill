from decimal import Decimal
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from tradeoffs import assess, compare, decision


class Tradeoffs(unittest.TestCase):
    def setUp(self):
        self.base=dict(people=2,currency='EUR',limit=100,
                       costs=[['交通',60,70,'票价'],['房费',30,40,'季节区间']])

    def test_estimate_not_proof(self):
        self.assertEqual(assess(self.base['costs'],100)[0],'risk')
        self.assertIn('高值超 10.00',decision(self.base))
        self.assertEqual(assess(self.base['costs'],110)[0],'within')

    def test_unknown_not_zero(self):
        self.base['costs'][1][1:3]=[None,None]
        result=list(compare(self.base,[dict(label='改线',costs=[['交通',91,96,'试算']])]))
        self.assertIn('合计最多 30.00',result[0])
        self.assertIn('不比较全程差额',result[1])
        self.base['limit']=65
        self.assertIn('另有缺价',decision(self.base))
        self.assertNotIn('低值已超',decision(self.base))

    def test_known_floor_already_exceeds(self):
        self.base['costs'].append(['门票',None,None,'未发布'])
        self.base['limit']=80
        text=decision(self.base)
        self.assertIn('低值已超 10.00',text)
        self.assertIn('总价未知',text)

    def test_net_effect_and_permission(self):
        result=list(compare(self.base,[dict(label='缩短',costs=[
            ['交通',60,65,'重新报价'],['改签',10,10,'固定'],['房费',19,20,'新价']]),
            dict(label='提额',limit=115,costs=self.base['costs'])]))
        self.assertIn('高值差 -15.00',result[1])
        self.assertIn('余 5.00',result[2])
        self.assertEqual(self.base['limit'],100)
        with self.assertRaises(ValueError):
            list(compare(self.base,[dict(label='不同币种',currency='GBP',costs=self.base['costs'])]))

    def test_exact_and_incomplete(self):
        self.assertEqual(assess([['a',.1,.1,''],['b',.2,.2,'']],.3)[4],Decimal(0))
        for pair in [(10,5),(None,1),(-1,3),(True,3)]:
            with self.assertRaises(ValueError):
                assess([['a',*pair,'']],100)
