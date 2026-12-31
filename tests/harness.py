# Shared by the tests: a local copy of the app and a fake Supabase.
import atexit,os,shutil,tempfile,json,re,sys,pathlib,time,base64,functools,http.server,threading
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
PLAN=sys.argv[1]
# Most tests check the full layout. They get a temporary copy of the plan with Show everything on. SIMPLE=1 keeps the plan as it is.
if not os.environ.get('SIMPLE'):
  _d=json.loads(pathlib.Path(PLAN).read_text('utf-8'));_d['docs']['plan/core'].setdefault('view',{})['full']=1
  _f=pathlib.Path(tempfile.mkdtemp())/'plan.json';_f.write_text(json.dumps(_d),'utf-8');PLAN=str(_f);atexit.register(shutil.rmtree,_f.parent,True)
TITLE=json.loads(pathlib.Path(PLAN).read_text('utf-8'))['docs']['plan/core']['title']
BAD=[]
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:0
sv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT/'docs')));threading.Thread(target=sv.serve_forever,daemon=True).start()
DB={};U={'id':'00000000-0000-0000-0000-000000000001','email':'me@x.co','aud':'authenticated','role':'authenticated','app_metadata':{},'user_metadata':{},'created_at':'2026-01-01'}
b64=lambda o:base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
# A second person: emails at friend.co get their own rows, as the database rule does.
F={**U,'id':'00000000-0000-0000-0000-000000000002','email':'pat@friend.co'};DBF={};PW=[];SIGN=[];CLOSED=[]
MFA=[] # second login step: the fake account's authenticator apps
def tok(l='aal1',u=U):return '.'.join([b64({'alg':'HS256','typ':'JWT'}),b64({'sub':u['id'],'aal':l,'exp':int(time.time())+3600}),'c2ln'])
def session(l,u=U):return dict(access_token=tok(l,u),refresh_token=l if u is U else 'friend',token_type='bearer',expires_in=3600,expires_at=int(time.time())+3600,user={**u,'factors':[dict(f) for f in MFA] if u is U else []})
def person(q):
  try:return F if json.loads(base64.urlsafe_b64decode(q.headers['authorization'].split('.')[1]+'=='))['sub']==F['id'] else U
  except Exception:return U
def level(q):
  try:return json.loads(base64.urlsafe_b64decode(q.headers['authorization'].split('.')[1]+'=='))['aal']
  except Exception:return ''
H={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*','access-control-expose-headers':'*'}
def api(off):
  def h(r):
    q=r.request;me=person(q);DB=globals()['DB'] if me is U else DBF;u=urlparse(q.url);a=parse_qs(u.query)
    if off['v']:return r.abort('internetdisconnected')
    J=lambda o,s=200:r.fulfill(status=s,headers={**H,'content-type':'application/json'},body=json.dumps(o))
    if q.method=='OPTIONS':return r.fulfill(status=200,headers=H)
    if 'token' in u.path:
      d=json.loads(q.post_data)
      if d.get('password')=='bad':return J({'code':400,'error_code':'invalid_credentials','msg':'Invalid login credentials'},400)
      return J(session('aal1',F) if d.get('email','').endswith('@friend.co') or d.get('refresh_token')=='friend' else session(d.get('refresh_token') or 'aal1'))
    if u.path.endswith('/signup'): # what invites.sql does
      d=json.loads(q.post_data);SIGN.append(d)
      if CLOSED:return J({'code':422,'error_code':'signup_disabled','msg':'Signups not allowed for this instance'},422)
      if d['email']=='me@x.co':return J({'code':422,'error_code':'user_already_exists','msg':'User already registered'},422)
      if d.get('data',{}).get('invite')!='goodcode1234':return J({'code':500,'error_code':'unexpected_failure','msg':'Database error saving new user'},500)
      return J(session('aal1',F))
    if u.path.endswith('/user'):
      if q.method=='PUT':PW.append((me['email'],json.loads(q.post_data)['password']))
      return J(session('',me)['user'])
    if '/factors' in u.path:
      d=json.loads(q.post_data or '{}');w=u.path.split('/factors')[1].strip('/').split('/')
      if q.method=='DELETE':
        f=[x for x in MFA if x['id']==w[0]][0]
        if f['status']=='verified' and level(q)!='aal2':return J({'code':'insufficient_aal','msg':'AAL2 required'},422)
        MFA.remove(f);return J({'id':w[0]})
      if w==['']:
        f={'id':f'f{len(MFA)+1}','factor_type':'totp','status':'unverified','friendly_name':d['friendly_name'],'created_at':'2027-01-01','updated_at':'2027-01-01'};MFA.append(f)
        return J({'id':f['id'],'type':'totp','friendly_name':f['friendly_name'],'totp':{'qr_code':'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" fill="#000"/></svg>','secret':'FAKESECRET','uri':'otpauth://totp/x'}})
      if w[1]=='challenge':return J({'id':'c1','type':'totp','expires_at':int(time.time())+300})
      if d['code']!='123456':return J({'code':'mfa_verification_failed','msg':'Invalid TOTP code entered'},422)
      for f in MFA:
        if f['id']==w[0]:f['status']='verified'
      return J(session('aal2'))
    if 'logout' in u.path:return r.fulfill(status=204,headers=H)
    if '/rest/v1/docs' in u.path:
      eq=lambda k:a[k][0][3:] if k in a else None
      if me is U and any(f['status']=='verified' for f in MFA) and level(q)!='aal2': # what the "second step" rule does
        LEAK.append(q.method);return J({'code':'42501','message':'row-level security'},403) if q.method=='POST' else J([] if 'vnd.pgrst.object' not in q.headers.get('accept','') else None)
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
errs=[];LEAK=[]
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
  c.add_init_script("localStorage.pclock??='0'") # tests jump in time; lock_test turns the PC lock on
  g=c.new_page();g.on('console',lambda m:errs.append(m.text) if 'Content Security Policy' in m.text else None);g.on('pageerror',lambda e:errs.append(str(e)));g.clock.set_system_time('2027-01-12T10:00:00');return g,off
def signin(g,pw='good'):g.fill('#em','me@x.co');g.fill('#pw',pw);g.click('#lf .b');g.wait_for_timeout(900)
go=lambda g,t:(g.evaluate(f"location.hash='{t}'"),g.wait_for_timeout(250))
sync=lambda g:(g.evaluate("dispatchEvent(new Event('online'))"),g.wait_for_timeout(1300))
L=f'http://127.0.0.1:{sv.server_port}/index.html'
