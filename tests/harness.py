# Shared by the tests: a local copy of the app and a fake Supabase.
import json,re,sys,pathlib,time,base64,functools,http.server,threading
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
PLAN=sys.argv[1]
TITLE=json.loads(pathlib.Path(PLAN).read_text('utf-8'))['docs']['plan/core']['title']
BAD=[]
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:0
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT/'docs')));threading.Thread(target=sv.serve_forever,daemon=True).start()
DB={};U={'id':'00000000-0000-0000-0000-000000000001','email':'me@x.co','aud':'authenticated','role':'authenticated','app_metadata':{},'user_metadata':{},'created_at':'2026-01-01'}
b64=lambda o:base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def tok():return '.'.join([b64({'alg':'HS256','typ':'JWT'}),b64({'sub':U['id'],'exp':int(time.time())+3600}),'c2ln'])
H={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*','access-control-expose-headers':'*'}
def api(off):
  def h(r):
    q=r.request;u=urlparse(q.url);a=parse_qs(u.query)
    if off['v']:return r.abort('internetdisconnected')
    J=lambda o,s=200:r.fulfill(status=s,headers={**H,'content-type':'application/json'},body=json.dumps(o))
    if q.method=='OPTIONS':return r.fulfill(status=200,headers=H)
    if 'token' in u.path:
      d=json.loads(q.post_data)
      if d.get('password')=='bad':return J({'code':400,'error_code':'invalid_credentials','msg':'Invalid login credentials'},400)
      return J(dict(access_token=tok(),refresh_token='r',token_type='bearer',expires_in=3600,expires_at=int(time.time())+3600,user=U))
    if 'logout' in u.path:return r.fulfill(status=204,headers=H)
    if '/rest/v1/docs' in u.path:
      eq=lambda k:a[k][0][3:] if k in a else None
      if q.method=='GET':
        f=a.get('path',[''])[0];m=lambda k:k==f[3:] if f.startswith('eq.') else not k.startswith(f[9:].rstrip('%*')) if f.startswith('not.like.') else k.startswith(f[5:].rstrip('%*')) if f.startswith('like.') else True
        l=[x for k,x in sorted(DB.items()) if m(k)];c=a.get('select',['*'])[0].split(',');l=[{k:x[k] for k in c if k in x} for x in l] if c!=['*'] else l
        return J(l if 'vnd.pgrst.object' not in q.headers.get('accept','') else l[0] if l else None)
      if q.method=='DELETE':DB.pop(eq('path'),None);return r.fulfill(status=204,headers=H)
      d=json.loads(q.post_data)
      if q.method=='POST':
        if d['path'] in DB:return J({'code':'23505','message':'dup'},409)
        DB[d['path']]={k:d[k] for k in('path','data','version')};return r.fulfill(status=201,headers=H)
      if q.method=='PATCH':
        x=DB.get(eq('path'))
        if not x or x['version']!=int(eq('version')):return J([])
        DB[eq('path')]={**x,**d};return J([{'version':d['version']}])
    J({},404)
  return h
errs=[]
# The page may only talk to the Supabase address in config.js. The tests swap it for the fake one.
HOST=re.search(r'https://([\w.-]+)',(ROOT/'docs/config.js').read_text('utf-8').split('url:')[1])[1]
PAGE=(ROOT/'docs/index.html').read_text('utf-8');assert f'https://{HOST} wss://{HOST};' in PAGE,'Page rules and config.js name different servers';PAGE=PAGE.replace(HOST,'demo.supabase.co')
def ok(n,c):
  print('PASS' if c else 'FAIL',n)
  if not c:BAD.append(n)
def dev(b,w,sch):
  c=b.new_context(viewport={'width':w,'height':800},color_scheme=sch);off={'v':False}
  c.route('https://demo.supabase.co/**',api(off));c.route('**/index.html*',lambda r:r.fulfill(body=PAGE,content_type='text/html'))
  c.route('**/config.js',lambda r:r.fulfill(body='window.PLANNER_CONFIG={url:"https://demo.supabase.co",key:"sb_publishable_x"}',content_type='text/javascript'))
  g=c.new_page();g.on('console',lambda m:errs.append(m.text) if 'Content Security Policy' in m.text else None);g.on('pageerror',lambda e:errs.append(str(e)));g.clock.set_system_time('2027-01-12T10:00:00');return g,off
def signin(g,pw='good'):g.fill('#em','me@x.co');g.fill('#pw',pw);g.click('#lf .b');g.wait_for_timeout(900)
go=lambda g,t:(g.evaluate(f"location.hash='{t}'"),g.wait_for_timeout(250))
sync=lambda g:(g.evaluate("dispatchEvent(new Event('online'))"),g.wait_for_timeout(1300))
L=f'http://127.0.0.1:{sv.server_port}/index.html'
