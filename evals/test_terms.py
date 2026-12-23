from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'travel-planner/scripts'))
from terms import locate
from check_plan import challenges


class Terms(unittest.TestCase):
    def test_local_conditions(self):
        page = ('<script>only ignored</script><p>Tap to pay.</p>'
                '<p>At <b>West</b> Pier you cannot tap.</p><p>Use the ticket office.</p>'
                '<p>空港は対象外</p>')
        hits = list(locate(page, ['west pier']))
        self.assertIn('West Pier you cannot tap. | Use the ticket office.', hits[0])
        self.assertIn('対象外',hits[-1])
        self.assertNotIn('ignored',str(hits))

    def test_station_eligibility(self):
        text = '<p>Payment</p><p>We serve deplaning customers.</p>'
        self.assertIn('deplaning',str(list(locate(text,['Example terminal']))))
        t = dict(limit=None,costs=[],pace=dict(minVisit=1,maxDrive=None),days=[
            dict(kind='light',blocks=[['10:15','10:25','drive','Example Airport','Shop','Go','']])])
        self.assertIn('机场取车资格',' '.join(challenges(t,[(1,'light',0,10)])))

    def test_transfer_risk(self):
        trip = dict(limit=None,costs=[],pace=dict(minVisit=1),days=[
            dict(kind='light',blocks=[['10:15','10:20','buffer','港','码头','去闸机刷卡','']])])
        self.assertIn('港 → 码头',' '.join(challenges(trip,[(1,'light',0,0)])))
