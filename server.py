"""Local-only read-only Kobo snapshot reader. No external packages."""
import argparse, json, sqlite3, tempfile, datetime, pathlib, math
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlsplit
ROOT=pathlib.Path(__file__).resolve().parent/'web'
LIMIT=64*1024*1024

def read_snapshot(path):
    def number(x,maximum=None):
        try:
            n=float(x)
            return n if math.isfinite(n) and n>=0 and (maximum is None or n<=maximum) else None
        except (ValueError,TypeError): return None
    def s(x): return str(x) if x is not None else ''
    con=sqlite3.connect(pathlib.Path(path).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    con.row_factory=sqlite3.Row
    try:
        con.execute('PRAGMA query_only=ON');con.execute('PRAGMA trusted_schema=OFF')
        tables={r[0].lower():r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if 'content' not in tables: raise ValueError('Not a supported Kobo database: content table missing.')
        def columns(table): return {r[1].lower():r[1] for r in con.execute(f'PRAGMA table_info("{table}")')}
        def query(table,fields,where=''):
            cols=columns(table)
            select=', '.join((f'"{cols[f.lower()]}"' if f.lower() in cols else 'NULL')+f' AS "{f}"' for f in fields)
            return con.execute(f'SELECT {select} FROM "{table}" {where} LIMIT 200001')
        cols=columns('content'); required={'contentid','contenttype','title'}
        if not required<=cols.keys(): raise ValueError('Unsupported Kobo content schema.')
        warnings=[]; books=[]; seen=set()
        for r in query('content',['ContentID','Title','Attribution','___PercentRead','TimeSpentReading'], 'WHERE CAST(ContentType AS INTEGER)=6'):
            i=s(r['ContentID']);
            if not i or i in seen: continue
            seen.add(i);books.append(dict(id=i,title=s(r['Title']) or 'Untitled',author=s(r['Attribution']) or 'Unknown author',source='local' if i.startswith('file:') else 'unknown',progress=number(r['___PercentRead'],100),seconds=number(r['TimeSpentReading'])))
            if len(books)>100000: raise ValueError('Too many book records.')
        for f in ['___percentread','timespentreading']:
            if f not in cols: warnings.append(f'{f} unavailable in this database schema.')
        notes=[]; notes_available=False
        if 'bookmark' in tables and {'bookmarkid','volumeid','text','annotation'}<=columns('Bookmark').keys():
            notes_available=True; ids=set()
            for r in query('Bookmark',['BookmarkID','VolumeID','Text','Annotation','Hidden']):
                if s(r['Hidden']).lower() in ('true','1'): continue
                if not (r['Text'] or r['Annotation']): continue
                i=s(r['BookmarkID'])
                if not i or i in ids: continue
                ids.add(i);notes.append(dict(id=i,bookId=s(r['VolumeID']),text=s(r['Text']),annotation=s(r['Annotation'])))
                if len(notes)>200000: raise ValueError('Too many annotation records.')
        else: warnings.append('Annotation table or required fields unavailable; note comparisons disabled.')
        warnings.append('Database records only; ebook files, My Words, stylus markups and uncheckpointed WAL changes are not captured.')
        return dict(version=1,label='Kobo database snapshot',capturedAt=datetime.datetime.now(datetime.timezone.utc).isoformat(),books=books,notes=notes,notesAvailable=notes_available,warnings=warnings)
    finally: con.close()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer');self.send_header('Cache-Control','no-store');super().end_headers()
    def do_POST(self):
        if urlsplit(self.path).path!='/api/import': self.send_error(404);return
        try:
            if self.headers.get('Origin') not in (None,f'http://localhost:{self.server.server_port}',f'http://127.0.0.1:{self.server.server_port}'): raise ValueError('Local origin required.')
            n=int(self.headers.get('Content-Length','0'))
            if not 16<=n<=LIMIT: raise ValueError('Choose a SQLite database up to 64 MB.')
            data=self.rfile.read(n)
            if not data.startswith(b'SQLite format 3\x00'): raise ValueError('Invalid SQLite database.')
            with tempfile.TemporaryDirectory() as d:
                path=pathlib.Path(d)/'snapshot.sqlite';path.write_bytes(data);result=read_snapshot(path)
            self.reply(200,result)
        except (ValueError,sqlite3.Error,OSError) as e: self.reply(400,{'error':str(e)})
    def reply(self,status,obj):
        data=json.dumps(obj,ensure_ascii=True,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--extract',type=pathlib.Path);p.add_argument('--output',type=pathlib.Path);a=p.parse_args()
    if a.extract:
        if not a.output: p.error('--output required with --extract')
        if a.extract.resolve()==a.output.resolve():p.error('Output cannot overwrite source database')
        a.output.write_text(json.dumps(read_snapshot(a.extract),indent=2),encoding='utf-8')
    else:
        print(f'Reading Safe: http://127.0.0.1:{a.port}',flush=True);ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
