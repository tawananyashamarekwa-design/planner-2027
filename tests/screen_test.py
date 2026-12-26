# Screen time: connecting, what is saved and synced, limit, comparison. Run: python tests/screen_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
PHONE='''window.N={ok:false,opened:0,use:{days:{},names:{'x.vid':'Clips <b>','x.chat':'Chat','x.map':'Maps'},first:0}};window.Capacitor={Plugins:{App:{addListener(){}},Planner:{setWidget:async()=>{},takeTicks:async()=>({json:'[]'}),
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
  ok('names are safe','Clips <b>' in B.inner_text('#dlg'));B.locator('[name=apps][value="x.vid"]').check();B.locator('[name=apps][value="x.chat"]').check();B.fill('#f-max','90');B.click('#df .b');settle(B);settle(B)
  ok('only picked apps saved',scr()=={'t':70,'a':{'x.vid':40,'x.chat':20}} and 'x.map' not in json.dumps(DB));s=B.inner_text('#scr');ok('limit shown','1 h' in s and '30 min left' in s);ok('full list on the phone','Maps' in s);shot(B,'ph-screen')
  # the phone forgets part of yesterday: the saved number stays; today grows
  B.evaluate("N.use.days['2027-01-11']={'x.vid':600};N.use.days['2027-01-12']['x.vid']=6000");back();settle(B);ok('past day never shrinks',scr('2027-01-11')=={'t':90,'a':{'x.vid':60,'x.chat':0}});ok('over the limit, kindly','30 min past your limit' in B.inner_text('#scr'))
  go(B,'overview');ok('line on Overview','Scrolling today' in B.inner_text('#daily'));ok('fits phone',B.evaluate('document.documentElement.scrollWidth')<=375)
  # PC sees it, and compares lighter with heavier days
  acts=[a['id'] for a in DB['plan/actions']['data']['items'] if len(a['days'])==7][:1] or ['work']
  for i,(m,done) in enumerate([(20,1),(25,1),(30,1),(150,0),(160,0),(170,0)]):
    d=f'2027-01-0{4+i}';DB['days/'+d]={'path':'days/'+d,'version':1,'data':{'done':{'mind':1} if done else {},'must':{'mind':1},'extra':[],'top':['','',''],'scr':{'t':m+10,'a':{'x.vid':m}}}}
  sync(A);go(A,'progress');settle(A);s=A.inner_text('#scr');ok('PC shows the phone data','Clips <b>' in s and 'Maps' not in s and '2 h' in s);ok('comparison','Lighter days and heavier days' in s and '100%' in s and 'not a cause' in s);shot(A,'pc-screen')
  # stop, and sign out
  go(B,'progress');settle(B);B.click('[data-a=scoff]');v=json.dumps(scr());B.evaluate("N.use.days['2027-01-12']['x.vid']=9000");back();ok('stopped reading',json.dumps(scr())==v)
  B.evaluate("localStorage.setItem('usage','1')");B.click('#ac');B.click('[data-a=out]');settle(B);ok('sign out disconnects',B.evaluate("localStorage.getItem('usage')") is None)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
