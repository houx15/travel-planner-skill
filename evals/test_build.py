"""Local invariants for the renderer, separate from independent trip tests."""
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'travel-planner/scripts'))
import build


class Render(unittest.TestCase):
    def setUp(self):
        ref = (ROOT / 'travel-planner/references/web.md').read_text()
        self.data = json.loads(re.search(r'```json\n(.*?)\n```', ref, re.S)[1])
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'trip.json'

    def render(self):
        self.path.write_text(json.dumps(self.data))
        build.build(self.path)
        return (self.path.parent/'index.html').read_text()

    def test_embed(self):
        self.data['title'] = '</script> & scenic'
        html = self.render()
        self.assertNotIn('</script> & scenic', html)
        self.assertNotIn('@@TRIP@@', html)
        self.assertIn('Redistribution and use', html)

    def test_nights(self):
        self.data['end'] = '2027-01-02'
        with self.assertRaises(ValueError):
            self.render()
        self.data['days'].append(copy.deepcopy(self.data['days'][0]))
        with self.assertRaises(ValueError):
            self.render()
        self.data['days'][0]['stay'] = 'A'
        self.render()
        self.data['days'][1]['stay'] = 'B'
        with self.assertRaises(ValueError):
            self.render()

    def test_mixed_costs(self):
        self.data['costs'][1][1] = 0
        with self.assertRaises(ValueError):
            self.render()

    def test_broken_reference(self):
        self.data['days'][0]['spots'][0][-1] = 'absent'
        with self.assertRaises(ValueError):
            self.render()

    def test_link(self):
        self.data['sources']['a'][1] = 'javascript:alert(1)'
        with self.assertRaises(ValueError):
            self.render()

    def test_wrong_allocation(self):
        self.data['info'] = dict(start='A',end='B',transport=[0],allocation='x',
                                 labels=['A','B'],weights=[[0],[1]])
        with self.assertRaisesRegex(ValueError, '权重'):
            self.render()

    def test_duplicate_booking(self):
        self.data['info'] = dict(start='A',end='B',transport=[0],passes=[0],allocation='x')
        with self.assertRaisesRegex(ValueError, '分类'):
            self.render()

    def test_invalid_pick(self):
        self.data['days'][0]['picks']=[['景点','馆','位置',1,'','']]
        with self.assertRaisesRegex(ValueError,'推荐链接'):
            self.render()

    def test_delivery_photo_coverage(self):
        self.data['info'] = dict(start='A',end='B',transport=[0],allocation='x',
                                 labels=['A','B'],weights=[[1],[1]])
        d=self.data['days'][0]
        d.update(story='园中小桥',activity='步行',picks=[['景点','桥','位置',0,'','']])
        self.path.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,'photoGap'):
            build.build(self.path,strict=True)
        d['picks'][0][4:]=[d['photo'],d['credit']]
        self.path.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,'重复展示'):
            build.build(self.path,strict=True)


if __name__ == '__main__':
    unittest.main()
