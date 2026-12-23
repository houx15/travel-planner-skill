from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from route_probe import waypoints,parse


class Probe(unittest.TestCase):
    def setUp(self):
        self.d=dict(legs=[['甲','A','B','walking'],['乙','B','C','walking']],
            walkKm=1, spots=[['A',40,0],['B',40,.001],['C',40,.002]])
        self.response=dict(code='Ok',routes=[dict(legs=[
            dict(distance=87,duration=84,steps=[dict(geometry=dict(coordinates=[
                [i/1000,40],[(i+.5)/1000,40.0001],[(i+1)/1000,40]]))]) for i in range(2)])])

    def test_endpoint_and_mode(self):
        result=parse(self.d,[0,1],self.response)
        self.assertIn('/routed-foot/',next(iter(result['sources'].values()))[1])
        self.assertEqual(result['measurements'][1]['offsets'],[0,0])
        self.assertEqual(result['traces'][1][4][-1],[40,.002])
        self.assertEqual(result['measurements'][1]['minutes'],1.4)

    def test_refuse_wrong_network(self):
        with self.assertRaisesRegex(ValueError,'连续'):
            waypoints(self.d,[1,0])
        self.d['legs'][0][3]='transit'
        with self.assertRaisesRegex(ValueError,'公交'):
            waypoints(self.d,[0])

    def test_wrong_gate(self):
        self.d['spots'][0][1]=45
        with self.assertRaisesRegex(ValueError,'偏离'):
            parse(self.d,[0,1],self.response)
