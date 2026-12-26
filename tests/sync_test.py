# Sync, merging, plan editing and the Overview. Run: python tests/sync_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch()
  A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark')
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
