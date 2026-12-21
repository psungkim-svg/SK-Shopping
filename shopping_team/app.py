import os,json,sqlite3,secrets,threading,urllib.request,urllib.parse,urllib.error,time
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from contextlib import contextmanager
ROOT=Path(__file__).parent
DB=ROOT/'shopping.db'
TOKEN=secrets.token_urlsafe(32)
LOCK=threading.Lock()
KEY=os.environ.get('BRAVE_API_KEY','')
LIMIT=max(0,int(os.environ.get('DAILY_SEARCH_LIMIT','10')))
@contextmanager
def connect():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
 try:
  with c: yield c
 finally: c.close()
def init():
 with connect() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,created TEXT,query TEXT,must TEXT,status TEXT,result TEXT);CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY,calls INTEGER);')
def reserve():
 with LOCK,connect() as c:
  day=time.strftime('%Y-%m-%d'); c.execute('INSERT OR IGNORE INTO usage VALUES(?,0)',(day,))
  used=c.execute('SELECT calls FROM usage WHERE day=?',(day,)).fetchone()[0]
  if used>=LIMIT:return False
  c.execute('UPDATE usage SET calls=calls+1 WHERE day=?',(day,));return True
def plan(q):
 return [{'name':n,'url':u+urllib.parse.quote(q)} for n,u in [('일반 웹 · Brave','https://search.brave.com/search?q='),('eBay','https://www.ebay.com/sch/i.html?_nkw='),('Amazon','https://www.amazon.com/s?k='),('Walmart','https://www.walmart.com/search?q=')]]
def search(q):
 if not KEY:return {'status':'not_connected','message':'Brave API 미연결: 자동 검색을 실행하지 않았습니다. 아래 링크는 직접 여는 검색 경로입니다.','items':[],'calls':0}
 if not reserve():return {'status':'limit','message':'앱의 일일 호출 상한에 도달했습니다.','items':[],'calls':0}
 params=urllib.parse.urlencode({'q':q,'country':'US','search_lang':'en','count':10})
 req=urllib.request.Request('https://api.search.brave.com/res/v1/web/search?'+params,headers={'Accept':'application/json','X-Subscription-Token':KEY})
 try:
  with urllib.request.urlopen(req,timeout=25) as r:data=json.load(r)
  items=[]
  for x in data.get('web',{}).get('results',[]):
   url=x.get('url','')
   if urllib.parse.urlsplit(url).scheme not in ('https','http'):continue
   items.append({'title':x.get('title',''),'url':url,'snippet':x.get('description',''),'verification':'UNKNOWN','checked_at':time.strftime('%Y-%m-%dT%H:%M:%S%z')})
  return {'status':'searched','message':'실제 Brave 웹 검색 결과입니다. 상품 적합성·가격·재고·배송은 아직 검증하지 않았습니다. 독립 검색 공급자는 1곳입니다.','items':items,'calls':1}
 except urllib.error.HTTPError as e:return {'status':'error','message':f'검색 공급자 HTTP {e.code}. 자동 재시도하지 않았습니다.','items':[],'calls':1}
 except Exception:return {'status':'error','message':'검색 연결 실패 또는 시간 초과. 자동 재시도하지 않았습니다.','items':[],'calls':1}
class Handler(BaseHTTPRequestHandler):
 def send(self,status,obj,kind='application/json; charset=utf-8'):
  b=obj.encode() if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False).encode()
  self.send_response(status); self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.path=='/':return self.send(200,(ROOT/'index.html').read_text(encoding='utf-8').replace('__TOKEN__',TOKEN),'text/html; charset=utf-8')
  if self.path=='/version.json':return self.send(200,json.loads((ROOT/'version.json').read_text(encoding='utf-8')))
  if self.path=='/health':return self.send(200,{'ok':True})
  if self.headers.get('X-App-Token')!=TOKEN:return self.send(403,{'error':'인증 실패'})
  if self.path=='/api/state':
   with connect() as c:
    rows=[dict(x) for x in c.execute('SELECT * FROM requests ORDER BY id DESC LIMIT 30')]
    used=c.execute('SELECT calls FROM usage WHERE day=?',(time.strftime('%Y-%m-%d'),)).fetchone()
   return self.send(200,{'connected':bool(KEY),'daily_limit':LIMIT,'used':used[0] if used else 0,'history':rows})
  self.send(404,{'error':'not found'})
 def do_POST(self):
  if self.headers.get('X-App-Token')!=TOKEN:return self.send(403,{'error':'인증 실패'})
  if self.path!='/api/search':return self.send(404,{'error':'not found'})
  try:
   size=int(self.headers.get('Content-Length',0))
   if not 0<size<=16000:raise ValueError()
   d=json.loads(self.rfile.read(size));q=str(d.get('query','')).strip();must=str(d.get('must','')).strip()
   if not q or len(q)>1500 or len(must)>4000:raise ValueError()
  except Exception:return self.send(400,{'error':'요청과 조건 길이를 확인해 주세요.'})
  result=search(q);result['links']=plan(q);result['conditions']=[{'text':s.strip(),'verdict':'UNKNOWN'} for s in must.splitlines() if s.strip()]
  with connect() as c:
   cur=c.execute('INSERT INTO requests(created,query,must,status,result) VALUES(?,?,?,?,?)',(time.strftime('%Y-%m-%d %H:%M:%S'),q,must,result['status'],json.dumps(result,ensure_ascii=False)));rid=cur.lastrowid
  self.send(200,{'id':rid,**result})
if __name__=='__main__':
 init();host=os.environ.get('HOST','127.0.0.1');port=int(os.environ.get('PORT','8765'))
 print(f'Shopping team: http://{host}:{port}',flush=True)
 ThreadingHTTPServer((host,port),Handler).serve_forever()
