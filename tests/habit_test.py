# Cues, never miss twice and identity lines. Run: python tests/habit_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark');DAY='days/2027-01-12'
  settle=lambda g:g.wait_for_timeout(1200)
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png',full_page=True)
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);ok('no nagging on a fresh start',A.locator('#miss').count()==0)
  # history: read and chess done before, then missed on Monday 11; workout done on Monday
  for d,ids in(('2027-01-08',['chess','read']),('2027-01-10',['read']),('2027-01-11',['work'])):DB['days/'+d]={'path':'days/'+d,'version':1,'data':{'done':{i:1 for i in ids},'extra':[],'top':['','','']}}
  sync(A);go(A,'overview');m=A.locator('#miss .task');s=A.inner_text('#miss');ok('missed habits offered',m.count()==2 and 'Reading' in s and 'Chess' in s and 'Workout' not in s)
  A.locator('#miss .task',has_text='Reading').click();settle(A);ok('small version counts',DB[DAY]['data']['done'].get('read')=='l' and m.count()==1)
  A.click('[data-a=undo]');settle(A);ok('small version can be undone','read' not in DB[DAY]['data']['done'] and m.count()==2)
  # cue, with markup and a repeated prefix
  go(A,'progress');A.click('[data-a="hab|read"]');A.click('#dlg [data-a="eda|read"]');A.fill('#f-cue','After I brush <i>my teeth</i>');A.click('#df .b');settle(A);x=[a for a in DB['plan/actions']['data']['items'] if a['id']=='read'][0];ok('cue saved',x['cue']=='brush <i>my teeth</i>');ok('cue on habit card','After I brush <i>my teeth</i>' in A.inner_text('#dlg'));A.click('#dlg [data-a="tog|2027-01-09|read"]');settle(A);ok('forgotten day can be filled in',DB['days/2027-01-09']['data']['done'].get('read')==1);A.click('#dlg [data-a="tog|2027-01-09|read"]');settle(A);A.click('#dlg [data-a=x]')
  B.goto(L);B.wait_for_selector('#lf');signin(B);ok('cue reaches phone',B.locator('#daily .task',has_text='After I brush <i>my teeth</i>').count()==1)
  # identity
  go(A,'goals');A.click('[data-a="vis|books"]');A.click('[data-a="edg|books"]');A.fill('#f-who','I am someone who reads daily');A.click('#df .b');settle(A);c=A.locator('#dlg');ok('identity with votes','I am someone who reads daily' in c.inner_text() and '2 votes so far' in c.inner_text())
  shot(A,'pc-goal-who');ok('goal lists what gets you there','Read 10 pages' in c.inner_text() and 'Every day' in c.inner_text());A.click('#dlg [data-a=x]')
  sync(B);go(B,'overview');B.click('#daily [data-a^=must]');B.locator('#df [name=must][value=read]').check();B.click('#df .b');shot(B,'phone-cue');B.click('[data-a="go|focus"]');B.wait_for_timeout(300);ok('cue in Just one thing','After I brush' in B.inner_text('.one'));shot(B,'phone-focus-cue')
  B.click('[data-a=done1]');ok('Done shows the vote','I am someone who reads daily' in B.inner_text('#toast'));settle(B);sync(A);go(A,'goals');A.click('[data-a="vis|books"]');ok('vote counted','3 votes so far' in A.inner_text('#dlg'));A.click('#dlg [data-a=x]')
  go(A,'overview');ok('finished habit leaves the list','Reading' not in A.inner_text('#miss'));shot(A,'pc-miss')
  for t in 'overview goals progress'.split():go(B,t);w=B.evaluate("document.documentElement.scrollWidth");ok('fits phone: '+t,w<=375)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
