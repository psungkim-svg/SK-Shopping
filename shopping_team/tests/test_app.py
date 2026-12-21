import unittest,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=app.DB;self.key=app.KEY;self.limit=app.LIMIT
  app.DB=Path(self.tmp.name)/'test.db';app.init()
 def tearDown(self):
  app.DB=self.old;app.KEY=self.key;app.LIMIT=self.limit;self.tmp.cleanup()
 def test_no_key_no_search(self):
  app.KEY='';r=app.search('test');self.assertEqual(r['calls'],0);self.assertEqual(r['items'],[])
 def test_limit(self):
  app.LIMIT=2;self.assertTrue(app.reserve());self.assertTrue(app.reserve());self.assertFalse(app.reserve())
 def test_zero_limit(self):
  app.LIMIT=0;self.assertFalse(app.reserve())
 def test_query_encoded(self):
  links=app.plan('a & b #한글');self.assertEqual(len(links),4);self.assertIn('%26',links[0]['url']);self.assertNotIn(' ',links[0]['url'])
if __name__=='__main__':unittest.main()
