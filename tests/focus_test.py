# Must-dos, Just one thing and drifts. Run: python tests/focus_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark');DAY='days/2027-01-12'
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);B.goto(L);B.wait_for_selector('#lf');signin(B)
  day=lambda:DB[DAY]['data'];settle=lambda g:g.wait_for_timeout(1200)
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png',full_page=True)
  total=A.locator('#daily .task').count()
  A.click('#daily [data-a^=must]');c=A.locator('#df [name=must]')
  for i in(1,2,3):c.nth(i).check()
  ok('only three can be picked',c.nth(0).is_disabled() and c.nth(4).is_disabled());c.nth(3).uncheck();ok('can swap a pick',c.nth(0).is_enabled());c.nth(3).check();ids=[c.nth(i).get_attribute('value') for i in(1,2,3)]
  A.click('#df .b');settle(A);ok('must-dos saved',sorted(day()['must'])==sorted(ids));ok('bonus is folded',A.locator('#daily .task').count()==3 and f'Show {total-3} bonus' in A.inner_text('#daily') and '0/3' in A.inner_text('#daily'))
  A.click('[data-a=bonus]');ok('bonus opens',A.locator('#daily .task').count()==total);A.click('[data-a=bonus]');shot(A,'pc-must')
  sync(B);go(B,'overview');ok('must-dos reach phone',B.locator('#daily .task').count()==3);go(B,'today');ok('Today shows must-dos',B.locator('.task').count()==3);go(B,'overview')
  B.click('[data-a="go|focus"]');B.wait_for_timeout(300);name=lambda g:g.inner_text('.one h1');one=name(B);ok('one task shown',B.locator('.one').count()==1 and B.locator('.task').count()==0);shot(B,'phone-focus')
  B.click('[data-a=later]');two=name(B);ok('Not now moves on',two!=one);B.click('[data-a=later]');B.click('[data-a=later]');ok('comes back round',name(B)==one)
  want=B.locator('[data-a^=start]').first.get_attribute('data-a').split('|')[1];m=re.search(r'(\d+)\s*min',one);ok('timer uses task length',want==(m.group(1) if m else '15'))
  B.locator('[data-a^=start]').first.click()
  try:B.wait_for_function("m=>document.getElementById('clk')?.textContent.startswith(m)".replace('startswith','startsWith'),arg=str(int(want)-1)+':',timeout=8000)
  except Exception:pass
  ok('timer counts down',B.inner_text('#clk').startswith(str(int(want)-1)+':'));shot(B,'phone-timer')
  B.click('[data-a=pause]');x=B.inner_text('#clk');B.wait_for_timeout(1300);ok('pause holds',B.inner_text('#clk')==x);B.reload();B.wait_for_timeout(1300);ok('timer survives restart',B.inner_text('#clk')==x and name(B)==one)
  B.click('[data-a=pause]');B.clock.set_system_time('2027-01-12T12:30:00');B.wait_for_timeout(1300);ok('says time is up','Time is up' in B.inner_text('.one') and B.inner_text('#clk')=='0:00')
  B.click('[data-a=done1]');settle(B);ok('Done ticks the task',len(day()['done'])==1 and name(B)!=one);B.click('[data-a=undo]');settle(B);ok('Done can be undone',len(day()['done'])==0)
  for _ in range(3):B.click('[data-a=done1]')
  settle(B);ok('must-dos finish the day',name(B)=='Must-dos done' and sorted(day()['done'])==sorted(ids));shot(B,'phone-finished');B.click('[data-a=more]');ok('bonus on request',B.locator('[data-a=done1]').count()==1)
  B.click('[data-a=drift]');settle(B);d=day()['drift'];ok('drift saved in one tap',len(d)==1 and d[0]['t']=='12:30' and day()['done'].get('drift')==1);shot(B,'phone-drift')
  B.click('[data-a="dset|why|Phone"]');B.click('[data-a="dset|m|15"]');B.click('#dlg [data-a=x]');settle(B);d=day()['drift'][0];ok('trigger and length saved',d['why']=='Phone' and d['m']==15)
  bo['v']=True;B.click('[data-a=drift]');B.click('#dlg [data-a=x]');go(A,'overview');A.click('[data-a=drift]');A.click('[data-a="dset|why|Bored"]');A.click('#dlg [data-a=x]');settle(A);bo['v']=False;sync(B);sync(B);sync(A);ok('drifts from both devices kept',len(day()['drift'])==3)
  go(A,'reflect');s=A.inner_text('#drifts');ok('weekly summary','3 noticed this week, about 15 min' in s and 'Phone' in s and 'Bored' in s);shot(A,'pc-reflect')
  A.locator('#drifts [data-a^=drx]').first.click();settle(A);ok('drift can be removed',len(day()['drift'])==2);A.click('[data-a=undo]');settle(A);ok('removal can be undone',len(day()['drift'])==3)
  for t in 'overview today focus reflect'.split():go(B,t);w=B.evaluate("document.documentElement.scrollWidth");ok('fits phone: '+t,w<=375)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
