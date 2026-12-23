from pathlib import Path
import json
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'travel-planner/scripts'))
from offline_map import region, select, paths, prepare, day_boxes, tile_keys


class Offline(unittest.TestCase):
    def test_daily_insets(self):
        trip = dict(days=[dict(spots=[['a',38,5]]),dict(spots=[['b',41,8]])])
        with TemporaryDirectory() as folder, patch('offline_map.Tiles') as tiles, \
                patch('offline_map.layer_for',side_effect=lambda box,cache:dict(zoom=box[0])), \
                patch('builtins.print'):
            src = Path(folder)/'trip.json'
            src.write_text(json.dumps(trip))
            prepare(src)
            result=json.loads(src.with_name('map.json').read_text())
            self.assertLess(result['zoom'],12)
            self.assertEqual(result['details'],{'0':{'zoom':13},'1':{'zoom':13}})
            tiles.assert_called_once()
            with self.assertRaisesRegex(ValueError,'已有'):
                prepare(src)

    def test_long_route_shares_tiles(self):
        days=[dict(spots=[['a',48+i*.25,1],['b',48+i*.25+.025,1.06]]) for i in range(20)]
        whole=region(dict(days=days))
        raw = [region(dict(days=[d])) for d in days]
        self.assertGreater(len(tile_keys(whole).union(*map(tile_keys,raw))),120)
        boxes = day_boxes(days,whole)
        self.assertEqual(set(boxes),set(range(20)))
        self.assertLessEqual(len(tile_keys(whole).union(*map(tile_keys,boxes.values()))),120)
        self.assertTrue(all(b[0]>whole[0] for b in boxes.values()))
        self.assertEqual(day_boxes(days[:1]*20,whole),dict.fromkeys(range(20),raw[0]))

    def test_zoom(self):
        def choose(d):
            z,w,n,e,s=region(dict(days=[dict(spots=[['a',38,5],['b',38+d,5+d]])]))
            self.assertTrue(1<=(e-w)*(s-n)<=12)
            return z
        self.assertGreater(choose(.02),choose(3))
        self.assertEqual(choose(0),13)

    def test_line_geometry(self):
        # Move, then two relative line segments with signed deltas.
        self.assertEqual(paths(bytes([9,2,4,18,6,2,1,5]),0,0,1),'M1,2 4,3 3,0')
        self.assertEqual(select(b'transportation',b'primary'),'main')
        self.assertEqual(select(b'water',b'lake'),'water')
        self.assertIsNone(select(b'building',b'yes'))

    def test_dateline(self):
        with self.assertRaisesRegex(ValueError,'日界线'):
            region(dict(days=[dict(spots=[['a',0,179],['b',0,-179]])]))
