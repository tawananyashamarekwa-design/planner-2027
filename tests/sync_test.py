# Sync, merging, plan editing and the Overview. Run: python tests/sync_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch()
  A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark')
  A.goto(L);A.wait_for_selector('#lf');signin(A,'bad');ok('wrong password message','Wrong email' in A.inner_text('#m'))
  B.goto(L);B.wait_for_selector('#lf');
  signin(A);ok('a new account starts or loads a plan','Start your planner' in A.inner_text('#m') and 'plan or backup file' in A.inner_text('#m'))
  A.set_input_files('#pf',str(ROOT/'package.json'));A.wait_for_timeout(200);ok('rejects wrong file','not a planner file' in A.inner_text('#m'))
  A.set_input_files('#pf',PLAN);A.wait_for_timeout(2000);ok('plan uploaded',len(DB)==6 and TITLE in A.inner_text('#m'))
  signin(B);ok('second device has plan',TITLE in B.inner_text('#m'));
  go(A,'today');A.click('.task >> nth=0');A.wait_for_timeout(1300);sync(B);go(B,'today');ok('PC tick reaches phone',B.locator('.task.on').count()==1)
  # conflicting offline edits
  bo['v']=True;B.click('.task >> nth=1');B.click('.task >> nth=2');B.evaluate("dispatchEvent(new Event('offline'))");B.wait_for_timeout(1500);ok('offline notice','offline' in B.inner_text('#note').lower())
  A.click('.task >> nth=3');A.fill('#exi','from pc');A.click('#exf button');A.wait_for_timeout(1300)
  B.reload();B.wait_for_timeout(2500);go(B,'today');ok('opens offline with edits kept',B.locator('.task.on').count()==3)
  
  def until(f): # a busy computer can need more than one round
    for _ in range(6):
      if f():return
      sync(B);sync(A)
  bo['v']=False;sync(B);sync(B);sync(A);until(lambda:A.locator('.task.on').count()==4==B.locator('.task.on').count());d=DB['days/2027-01-12']['data'];ok('merged: '+json.dumps(d),len(d['done'])==4 and d['extra'][0]['t']=='from pc')
  ok('both screens agree',A.locator('.task.on').count()==4==B.locator('.task.on').count())
  # both add income + untick
  bo['v']=True;go(B,'goals');B.click('[data-a="vis|money"]');B.click('#dlg [data-a=inc]');B.fill('#f-amt','100');B.click('#df .b');ok('back to the goal after a form','$100' in B.inner_text('#dlg'));B.click('#dlg [data-a=x]')
  go(A,'goals');A.click('[data-a="vis|money"]');A.click('#dlg [data-a=inc]');A.fill('#f-amt','250');A.click('#df .b');A.click('#dlg [data-a=x]');A.click('[data-a="vis|ladder"]');A.click('[data-a="step|ladder|0"]');ok('step shows in the open goal',A.locator('#dlg .rung.on').count()==1);A.click('#dlg [data-a=x]');go(A,'today');A.click('.task >> nth=0');A.wait_for_timeout(1300)
  paid=lambda:sorted(x['amt'] for x in DB['plan/income']['data']['items'])==[100,250];bo['v']=False;sync(B);sync(B);sync(A);until(lambda:paid() and len(DB['days/2027-01-12']['data']['done'])==3);ok('both payouts kept',paid());ok('untick kept',len(DB['days/2027-01-12']['data']['done'])==3);ok('ladder step synced',DB['plan/goals']['data']['items'][0]['items'][0]['done'])
  A.click('#ac');A.wait_for_timeout(200);ok('all synced','Everything is synced' in A.inner_text('#dlg'));A.click('[data-a=out]');A.wait_for_timeout(500);ok('sign out clears device',A.locator('#lf').count()==1 and 'planner:' not in A.evaluate("Object.keys(localStorage).join()"))
  signin(A);go(A,'reflect');A.fill('#r-win','typed');A.wait_for_timeout(1300);ok('review saved',DB['reviews/w-2027-01-11']['data']['win']=='typed')
  # overview: rename, daily habit, tick, fold, new day
  go(A,'overview');A.click('#ac');A.click('[data-a=title]');A.fill('#f-title','My test year');A.click('#df .b');A.wait_for_timeout(1300);sync(B);go(B,'overview');ok('new title reaches phone','My test year' in B.inner_text('h1'))
  go(A,'progress');A.click('#habits [data-a="eda||h"]');A.fill('#f-t','Test <b>habit</b>');A.click('#df .b');A.wait_for_timeout(1300);h=DB['plan/actions']['data']['items'][-1]
  ok('daily habit saved',h['t']=='Test <b>habit</b>' and len(h['days'])==7 and h['habit'] and h['rest'] and h['goal']=='')
  sync(B);T=lambda g:g.locator('#daily .task',has_text='Test <b>habit</b>');ok('habit on phone overview',T(B).count()==1);go(A,'overview')
  T(B).click();B.wait_for_timeout(1300);sync(A);ok('overview tick reaches PC','on' in T(A).get_attribute('class').split() and DB['days/2027-01-12']['data']['done'].get(h['id'])==1)
  go(A,'today');ok('old Today address still works',A.locator('.task.on',has_text='Test <b>habit</b>').count()==1)
  go(A,'habits');ok('habit in Progress','Test <b>habit</b>' in A.inner_text('#habits'))
  ok('details start folded',A.locator('#back').count()==0);A.click('[data-a="det|back"]');A.reload();A.wait_for_timeout(1500);ok('opened details stay open',A.locator('#back').count()==1);A.click('[data-a="det|back"]');ok('and fold again',A.locator('#back').count()==0)
  # only this week: not on today's list, a tap counts for today
  go(A,'overview');X=[a for a in DB['plan/actions']['data']['items'] if len(a['days'])==1 and 1 not in a['days'] and 1 in a['cycles']][0];w=A.locator(f'#week [data-a$="|{X["id"]}"]');ok('this week lists other days only',w.count()==1 and all(1 not in a['days'] for a in DB['plan/actions']['data']['items'] if A.locator(f'#week [data-a$="|{a["id"]}"]').count()))
  w.click();A.wait_for_timeout(1300);ok('tap counts for this week',DB['days/2027-01-12']['data']['done'].get(X['id'])==1 and w.get_attribute('aria-pressed')=='true');w.click()
  ok('five tabs, all fit on the phone',B.locator('#tabs a').count()==5 and B.evaluate("document.getElementById('tabs').scrollWidth<=document.getElementById('tabs').clientWidth"))
  go(B,'overview');B.clock.set_system_time('2027-01-13T08:00:00');B.evaluate("document.dispatchEvent(new Event('visibilitychange'))");B.wait_for_timeout(300);ok('new day starts clear','13 January' in B.inner_text('#daily') and B.locator('#daily .task.on').count()==0)
  if len(sys.argv)>2:
    for g,w in((A,'pc'),(B,'phone')):
      for s in('overview','goals'):go(g,s);g.wait_for_timeout(400);g.screenshot(path=f'{sys.argv[2]}/{w}-{s}.png',full_page=True)
  for t in 'overview goals planner habits progress reflect'.split():
    go(B,t);w=B.evaluate("document.documentElement.scrollWidth");w>375 and print('OVERFLOW',t,w)
  # page rules: no foreign script, no other server
  n=len(errs);A.evaluate("()=>{const s=document.createElement('script');s.textContent='window.bad1=1';document.body.append(s);const i=document.createElement('div');i.innerHTML='<img src=x onerror=\"window.bad2=1\">';document.body.append(i)}");A.wait_for_timeout(400)
  ok('injected scripts are refused',A.evaluate('!window.bad1&&!window.bad2'));ok('other servers are refused',A.evaluate("fetch('https://example.com/').then(()=>false,()=>true)"));ok('the page says so',len(errs)>n);del errs[n:]
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
