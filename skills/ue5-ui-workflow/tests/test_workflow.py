import json
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from concepts import concepts
from theme import read
from server import dispatch
from compare import measure


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.ui = self.root/'UI'
        (self.ui/'screens').mkdir(parents=True)
        self.theme = dict(ink='000000',panel='121212',accent='00ffcc',paper='ffffff',
                          warm='ffdddd',muted='dddddd',unit=8,body=18,caption=14,heading=32,display=60)
        (self.ui/'theme.json').write_text(json.dumps(self.theme))
        self.data = dict(subjects=['A','B'],title='<script>',action='Done',location='Home',
                         traits=[['Speed',1,2]],status='OK',goal='Arrive',conditions='Rain',
                         forecast=[['Top speed','3']],note='Test')
        (self.ui/'screens/one.json').write_text(json.dumps(self.data))

    def test_concepts_are_stable_and_private(self):
        page = concepts(self.root,'one')
        html = page.read_text(encoding='utf8')
        self.assertEqual(html.count('<section '),3)
        self.assertNotIn('<script>',html)
        self.assertEqual(page,concepts(self.root,'one'))
        page.write_text('hand edit')
        with self.assertRaises(ValueError):
            concepts(self.root,'one')
        self.assertEqual(page.read_text(),'hand edit')

    def test_contrast(self):
        self.theme['accent']='111111'
        (self.ui/'theme.json').write_text(json.dumps(self.theme))
        with self.assertRaises(ValueError):
            read(self.ui/'theme.json')

    def test_panel(self):
        self.data.update(kind='panel', rows=[['Health','Full']], choices=['Go', 'Stop'],
                         summary='Test', section='Inventory')
        (self.ui/'screens/panel.json').write_text(json.dumps(self.data))
        html = concepts(self.root,'panel').read_text(encoding='utf8')
        self.assertEqual(html.count('<li>Go</li>'),3)
        self.assertEqual(html.count('Health'),3)

    def test_mcp_boundaries(self):
        for name,args in [('ui_concepts',dict(screen='../private')),('ui_capture',dict(resolution='640x480')),
                          ('ui_status',dict(command='bad'))]:
            reply=dispatch(self.root,dict(id=1,method='tools/call',params=dict(name=name,arguments=args)))
            self.assertTrue(reply['result']['isError'])

    def test_pixel_metrics(self):
        a, b = self.root/'a.png', self.root/'b.png'
        Image.new('RGB',(8,8),'black').save(a)
        Image.new('RGB',(8,8),'white').save(b)
        self.assertEqual(measure(a,b)['changed'],1)
        self.assertEqual(measure(a,a)['changed'],0)
        Image.new('RGB',(4,8),'white').save(b)
        with self.assertRaises(ValueError):
            measure(a,b)
