# Screen time: connecting, what is saved and synced, limit, comparison. Run: python tests/screen_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
PHONE='''window.N={ok:false,lim:null,opened:0,use:{days:{},names:{'x.vid':'Clips <b>','x.chat':'Chat','x.map':'Maps'},first:0}};window.Capacitor={Plugins:{App:{addListener(){}},Planner:{setWidget:async()=>{},takeTicks:async()=>({json:'[]'}),setLimits:async o=>{N.lim=JSON.parse(o.json)},lockState:async()=>({on:N.lock!==false,can:!N.nopin}),setLock:async o=>{if(N.refuse)throw 0;N.lock=o.on;return{on:o.on,can:true}},
 usageAllowed:async()=>({ok:N.ok}),openUsage:async()=>{N.opened++},getUsage:async()=>{if(!N.ok)throw Error('off');return{json:JSON.stringify(N.use)}}}}};'''
with sync_playwright() as p:
  b=p.chromium.launch();A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark');B.add_init_script(PHONE);D0='days/2027-01-12'
  settle=lambda g:g.wait_for_timeout(1300);scr=lambda d='2027-01-12':DB.get('days/'+d,{}).get('data',{}).get('scr')
  shot=lambda g,n:len(sys.argv)>2 and g.locator('#scr').screenshot(path=f'{sys.argv[2]}/{n}.png')
  back=lambda:(B.evaluate("document.dispatchEvent(new Event('visibilitychange'))"),settle(B))
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500)
  go(A,'progress');ok('PC says to connect on the phone','Android phone' in A.inner_text('#scr') and A.locator('[data-a=scon]').count()==0)
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);go(B,'progress');ok('nothing read before connecting',scr() is None)
  B.click('[data-a=scon]');ok('steps shown','Usage access' in B.inner_text('#dlg'));B.click('[data-a=scopen]');ok('settings opened',B.evaluate('N.opened')==1)
  back();ok('still off: nothing saved',scr() is None)
  B.evaluate("N.use.days={'2027-01-12':{'x.vid':2400,'x.chat':1200,'x.map':600},'2027-01-11':{'x.vid':3600,'x.map':1800},'2027-01-10':{'x.vid':60}};N.use.first=+new Date(2027,0,10,12);N.ok=true");back()
  ok('connected, asks for apps','Apps that pull you away' in B.inner_text('#dlg'));ok('total saved',scr()=={'t':70,'a':{}});ok('half-remembered day is skipped',scr('2027-01-10') is None)
  ok('names are safe','Clips <b>' in B.inner_text('#dlg'));B.locator('[name=apps][value="x.vid"]').check();B.locator('[name=apps][value="x.chat"]').check();B.click('#df .b');B.wait_for_timeout(300);ok('then asks for limits','Clips <b>' in B.inner_text('#dlg'));B.fill('#f-l0','60');B.fill('#f-all','90');B.click('#df .b');settle(B);settle(B)
  ok('only picked apps saved',scr()=={'t':70,'a':{'x.vid':40,'x.chat':20}} and 'x.map' not in json.dumps(DB));s=B.inner_text('#scr');ok('limit shown','40 min of 1 h' in s and 'All together' in s and 'past your limit' not in s);ok('phone watches the limits',B.evaluate('N.lim')==[{'n':'Clips <b>','s':3600,'a':['x.vid']},{'n':'Your picked apps','s':5400,'a':['x.vid','x.chat']}]);ok('full list on the phone only when opened','Maps' not in s);B.click('[data-a="det|scw"]');ok('week details open','Maps' in B.inner_text('#scw'));shot(B,'ph-screen')
  # the phone forgets part of yesterday: the saved number stays; today grows
  B.evaluate("N.use.days['2027-01-11']={'x.vid':600};N.use.days['2027-01-12']['x.vid']=6000");back();settle(B);ok('past day never shrinks',scr('2027-01-11')=={'t':90,'a':{'x.vid':60,'x.chat':0}});s=B.inner_text('#scr');ok('over the limit, kindly','Clips <b>: 40 min past your limit' in s and 'All your picked apps: 30 min past' in s)
  go(B,'overview');ok('line on the main page','40 min past your limit' in B.inner_text('#daily'));ok('fits phone',B.evaluate('document.documentElement.scrollWidth')<=375)
  # PC sees it, and compares lighter with heavier days
  acts=[a['id'] for a in DB['plan/actions']['data']['items'] if len(a['days'])==7][:1] or ['work']
  for i,(m,done) in enumerate([(20,1),(25,1),(30,1),(150,0),(160,0),(170,0)]):
    d=f'2027-01-0{4+i}';DB['days/'+d]={'path':'days/'+d,'version':1,'data':{'done':{'mind':1} if done else {},'must':{'mind':1},'extra':[],'top':['','',''],'scr':{'t':m+10,'a':{'x.vid':m}}}}
  sync(A);go(A,'progress');settle(A);A.click('[data-a="det|scw"]');s=A.inner_text('#m');ok('PC shows the phone data','Clips <b>' in s and 'Maps' not in s and '2 h' in s);ok('comparison','Lighter days and heavier days' in s and '100%' in s and 'not a cause' in s);shot(A,'pc-screen')
  # stop, and sign out
  go(B,'progress');settle(B);B.click('[data-a=scoff]');settle(B);ok('stopping also stops the limit watch',B.evaluate('N.lim')==[]);v=json.dumps(scr());B.evaluate("N.use.days['2027-01-12']['x.vid']=9000");back();ok('stopped reading',json.dumps(scr())==v)
  # app lock: the phone does the check, the page only asks for it
  B.click('#ac');B.click('[data-a=lock]');B.wait_for_timeout(200);ok('lock is on by default','App lock is on' in B.inner_text('#dlg'));B.evaluate('N.refuse=1');B.click('[data-a^=setlock]');B.wait_for_timeout(200);ok('not confirmed changes nothing',B.evaluate('N.lock')is None and 'App lock is on' in B.inner_text('#dlg'))
  B.evaluate('N.refuse=0');B.click('[data-a^=setlock]');B.wait_for_timeout(200);ok('lock can be turned off',B.evaluate('N.lock')is False);B.evaluate('N.nopin=1');B.click('#ac');B.click('[data-a=lock]');B.wait_for_timeout(200);ok('needs a phone PIN first','First set a PIN' in B.inner_text('#toast'));B.click('#dlg [data-a=x]')
  A.click('#ac');ok('no lock button on the PC page',A.locator('[data-a=lock]').count()==0);A.click('#dlg [data-a=x]')
  B.evaluate("localStorage.setItem('usage','1')");B.click('#ac');B.click('[data-a=out]');settle(B);ok('sign out disconnects',B.evaluate("localStorage.getItem('usage')") is None)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
