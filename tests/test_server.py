import tempfile,sqlite3,unittest,pathlib,hashlib
from server import read_snapshot
class ImportTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.tmp.name)/'fixture.sqlite'
 def tearDown(self): self.tmp.cleanup()
 def fixture(self,notes=True,metrics=True):
  with sqlite3.connect(self.p) as c:
   c.execute('CREATE TABLE content(ContentID TEXT, ContentType INTEGER, Title TEXT, Attribution TEXT'+(', ___PercentRead REAL, TimeSpentReading INTEGER' if metrics else '')+')')
   c.execute('INSERT INTO content VALUES('+','.join('?' for _ in range(6 if metrics else 4))+')',('file:///book.epub',6,'Book','Author')+((42,120) if metrics else ()))
   c.execute('INSERT INTO content VALUES('+','.join('?' for _ in range(6 if metrics else 4))+')',('chapter',9,'Chapter','Author')+((0,0) if metrics else ()))
   if notes:
    c.execute('CREATE TABLE Bookmark(BookmarkID TEXT, VolumeID TEXT, Text TEXT, Annotation TEXT, Hidden TEXT)')
    c.executemany('INSERT INTO Bookmark VALUES(?,?,?,?,?)',[('n1','file:///book.epub','Saved text','My note','false'),('n2','file:///book.epub','Hidden','','true'),('n3','file:///book.epub','','','false')])
 def test_import_filters_chapters_and_hidden(self):
  self.fixture();s=read_snapshot(self.p);self.assertEqual(len(s['books']),1);self.assertEqual(len(s['notes']),1);self.assertEqual(s['books'][0]['progress'],42);self.assertEqual(s['books'][0]['source'],'local')
 def test_source_unchanged(self):
  self.fixture();a=hashlib.sha256(self.p.read_bytes()).digest();read_snapshot(self.p);self.assertEqual(a,hashlib.sha256(self.p.read_bytes()).digest())
 def test_missing_annotation_table(self):
  self.fixture(notes=False);self.assertFalse(read_snapshot(self.p)['notesAvailable'])
 def test_missing_metrics(self):
  self.fixture(metrics=False);self.assertIsNone(read_snapshot(self.p)['books'][0]['progress'])
 def test_invalid_schema(self):
  with sqlite3.connect(self.p) as c:c.execute('CREATE TABLE unrelated(id TEXT)')
  with self.assertRaises(ValueError):read_snapshot(self.p)
if __name__=='__main__':unittest.main()
