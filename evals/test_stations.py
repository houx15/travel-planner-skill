import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from stations import searches, missing


class PassengerStops(unittest.TestCase):
    def test_alternate_only_stops(self):
        base=dict(legs=[['main','A','B','transit'],['walk','B','C','walking']])
        other=dict(legs=[['transfer','A','D','transit'],['bus','D','B','transit']])
        trip=dict(start='2027-06-01',days=[base],costs=[],variants=[
            dict(label='慢车',when='改点',days={'1':other})])
        lines=list(searches(trip))
        self.assertEqual(len(lines),3)
        self.assertIn('慢车 D1 2027-06-01 · D',lines[-1])
        other.update(stationChecks={'A':['ok','北门'],'D':['missing','换车'],'B':['ok',' ']})
        self.assertEqual(list(missing(other,{'ok':['title','url']})),['D','B'])
