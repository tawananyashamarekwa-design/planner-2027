import json,re,sys,pathlib,time,base64,functools,http.server,threading
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
PLAN=sys.argv[1]
TITLE=json.loads(pathlib.Path(PLAN).read_text('utf-8'))['docs']['plan/core']['title']
BAD=[]
http.server.SimpleHTTPRequestHandler.log_message=lambda *a:0
sv=http.server.ThreadingHTTPServer(('127.0.0.1',8077),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT/'docs')));threading.Thread(target=sv.serve_forever,daemon=True).start()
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
      if q.method=='GET':return J([x for k,x in sorted(DB.items()) if not eq('path') or k==eq('path')])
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
def ok(n,c):
  print('PASS' if c else 'FAIL',n)
  if not c:BAD.append(n)
with sync_playwright() as p:
  b=p.chromium.launch()
  def dev(w,sch):
    c=b.new_context(viewport={'width':w,'height':800},color_scheme=sch);off={'v':False}
    c.route('https://demo.supabase.co/**',api(off));c.route('**/config.js',lambda r:r.fulfill(body='window.PLANNER_CONFIG={url:"https://demo.supabase.co",key:"sb_publishable_x"}',content_type='text/javascript'))
    g=c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));g.clock.set_system_time('2027-01-12T10:00:00');return g,off
  def signin(g,pw='good'):g.fill('#em','me@x.co');g.fill('#pw',pw);g.click('#lf .b');g.wait_for_timeout(900)
  go=lambda g,t:(g.evaluate(f"location.hash='{t}'"),g.wait_for_timeout(250))
  sync=lambda g:(g.evaluate("dispatchEvent(new Event('online'))"),g.wait_for_timeout(1300))
  L='http://127.0.0.1:8077/index.html'
  A,ao=dev(1100,'light');B,bo=dev(375,'dark')
  A.goto(L);A.wait_for_selector('#lf');signin(A,'bad');ok('wrong password message','Wrong email' in A.inner_text('#m'))
  B.goto(L);B.wait_for_selector('#lf');
  signin(A);ok('asks for plan','Load your plan' in A.inner_text('#m'))
  A.set_input_files('#pf',str(ROOT/'package.json'));A.wait_for_timeout(200);ok('rejects wrong file','not a planner file' in A.inner_text('#m'))
  A.set_input_files('#pf',PLAN);A.wait_for_timeout(2000);ok('plan uploaded',len(DB)==6 and TITLE in A.inner_text('#m'))
  signin(B);ok('second device has plan',TITLE in B.inner_text('#m'));
  go(A,'today');A.click('.task >> nth=0');A.wait_for_timeout(1300);sync(B);go(B,'today');ok('PC tick reaches phone',B.locator('.task.on').count()==1)
  # conflicting offline edits
  bo['v']=True;B.click('.task >> nth=1');B.click('.task >> nth=2');B.evaluate("dispatchEvent(new Event('offline'))");B.wait_for_timeout(1500);ok('offline notice','offline' in B.inner_text('#note').lower())
  A.click('.task >> nth=3');A.fill('#exi','from pc');A.click('#exf button');A.wait_for_timeout(1300)
  B.reload();B.wait_for_timeout(2500);go(B,'today');ok('opens offline with edits kept',B.locator('.task.on').count()==3)
  
  bo['v']=False;sync(B);sync(B);sync(A);A.wait_for_timeout(300);d=DB['days/2027-01-12']['data'];ok('merged: '+json.dumps(d),len(d['done'])==4 and d['extra'][0]['t']=='from pc')
  ok('both screens agree',A.locator('.task.on').count()==4==B.locator('.task.on').count())
  # both add income + untick
  bo['v']=True;go(B,'goals');B.click('[data-a=inc]');B.fill('#f-amt','100');B.click('#df .b')
  go(A,'goals');A.click('[data-a=inc]');A.fill('#f-amt','250');A.click('#df .b');A.click('[data-a="step|ladder|0"]');go(A,'today');A.click('.task >> nth=0');A.wait_for_timeout(1300)
  bo['v']=False;sync(B);sync(B);sync(A);ok('both payouts kept',sorted(x['amt'] for x in DB['plan/income']['data']['items'])==[100,250]);ok('untick kept',len(DB['days/2027-01-12']['data']['done'])==3);ok('ladder step synced',DB['plan/goals']['data']['items'][0]['items'][0]['done'])
  A.click('#ac');A.wait_for_timeout(200);ok('all synced','Everything is synced' in A.inner_text('#dlg'));A.click('[data-a=out]');A.wait_for_timeout(500);ok('sign out clears device',A.locator('#lf').count()==1 and 'planner:' not in A.evaluate("Object.keys(localStorage).join()"))
  signin(A);go(A,'reflect');A.fill('#r-win','typed');A.wait_for_timeout(1300);ok('review saved',DB['reviews/w-2027-01-11']['data']['win']=='typed')
  # overview: rename, daily habit, tick, fold, new day
  go(A,'overview');A.click('[data-a=title]');A.fill('#f-title','My test year');A.click('#df .b');A.wait_for_timeout(1300);sync(B);go(B,'overview');ok('new title reaches phone','My test year' in B.inner_text('h1'))
  A.click('#daily [data-a="eda||h"]');A.fill('#f-t','Test <b>habit</b>');A.click('#df .b');A.wait_for_timeout(1300);h=DB['plan/actions']['data']['items'][-1]
  ok('daily habit saved',h['t']=='Test <b>habit</b>' and len(h['days'])==7 and h['habit'] and h['rest'] and h['goal']=='')
  sync(B);T=lambda g:g.locator('#daily .task',has_text='Test <b>habit</b>');ok('habit on phone overview',T(B).count()==1)
  T(B).click();B.wait_for_timeout(1300);sync(A);ok('overview tick reaches PC','on' in T(A).get_attribute('class').split() and DB['days/2027-01-12']['data']['done'].get(h['id'])==1)
  go(A,'today');ok('same tick on Today',A.locator('.task.on',has_text='Test <b>habit</b>').count()==1)
  go(A,'habits');ok('habit in Habits','Test <b>habit</b>' in A.inner_text('#m'))
  go(A,'overview');n=A.locator('.rung').count();A.click('[data-a="fold|ladder"]');ok('ladder minimizes',n>0 and A.locator('.rung').count()==0)
  A.reload();A.wait_for_timeout(1500);ok('stays minimized',A.locator('.rung').count()==0);A.click('[data-a="fold|ladder"]');ok('ladder opens again',A.locator('.rung').count()==n)
  go(A,'goals');A.click('[data-a=foldall]');ok('all goals minimize',A.locator('article .rung').count()==0 and A.locator('[aria-expanded=true]').count()==0);A.click('[data-a=foldall]');ok('all goals open',A.locator('[aria-expanded=false]').count()==0)
  go(B,'overview');B.clock.set_system_time('2027-01-13T08:00:00');B.evaluate("document.dispatchEvent(new Event('visibilitychange'))");B.wait_for_timeout(300);ok('new day starts clear','13 January' in B.inner_text('#daily') and B.locator('#daily .task.on').count()==0)
  if len(sys.argv)>2:
    for g,w in((A,'pc'),(B,'phone')):
      for s in('overview','goals'):go(g,s);g.wait_for_timeout(400);g.screenshot(path=f'{sys.argv[2]}/{w}-{s}.png',full_page=True)
    A.click('[data-a=foldall]');A.wait_for_timeout(300);A.screenshot(path=sys.argv[2]+'/pc-goals-min.png',full_page=True)
  for t in 'overview goals planner habits progress reflect'.split():
    go(B,t);w=B.evaluate("document.documentElement.scrollWidth");w>375 and print('OVERFLOW',t,w)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
