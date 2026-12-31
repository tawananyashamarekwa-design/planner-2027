# A new person's start, and two accounts kept apart. Run: python tests/friend_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,_=dev(b,360,'light')
  settle=lambda g:g.wait_for_timeout(1300);shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png');box=lambda g:g.inner_text('#dlg')
  def enter(g,em):g.wait_for_selector('#lf');g.fill('#em',em);g.fill('#pw','good');g.click('#lf .b');g.wait_for_timeout(900)
  plan=json.loads(pathlib.Path(PLAN).read_text('utf-8'))['docs'];mine=[x['t'] for k in('goals','actions','miles') for x in plan['plan/'+k]['items']]+[TITLE]
  B.goto(L);enter(B,'pat@friend.co');ok('a new person gets a start screen','Start your planner' in B.inner_text('#m'));shot(B,'friend-start');ok('fits a small phone',B.evaluate('document.documentElement.scrollWidth')<=360)
  B.fill('#s-name','Pat');B.fill('#s-goal','Learn <i>Spanish</i>');B.select_option('#s-area','study');B.fill('#s-act','Spanish, 15 min');B.locator('#sf [value="1"]').check();B.click('#sf .b');B.wait_for_selector('#daily');settle(B);shot(B,'friend-today')
  G=lambda k:DBF['plan/'+k]['data']
  ok('own title',"Pat's 2027" in B.inner_text('#m'));ok('saved to their account only',len(DBF)==6 and not DB);ok('today shows their task',"Spanish, 15 min" in B.inner_text('#daily'));ok('four cycles from the start date',[c['start'] for c in G('cycles')['items']]==['2027-01-11','2027-04-12','2027-07-12','2027-10-11'])
  B.click('#daily .task[data-a^="tog|"]');settle(B);go(B,'goals');t=B.inner_text('#m');ok('goal is shown, text stays text','Learn <i>Spanish</i>' in t and B.locator('#m i i').count()==0);B.locator('.vt').first.click();ok('ticks count','1 of 192' in box(B).replace('\n',' '));shot(B,'friend-goal');B.keyboard.press('Escape')
  bad=[];money=[]
  for v in('overview','goals','planner','progress','reflect'):
    go(B,v)
    for k in(('year','cycle','month','week') if v=='planner' else ('',)):
      if k:B.click(f'[data-a="view|{k}"]')
      t=B.inner_text('body');bad+=[x for x in mine if x in t];bad+=[w for w in('undefined','NaN','${') if w in t];money+=[w for w in('$','Money log','payout','Braces','School fees') if w in t]
  ok('nothing of the owner on any page',not bad);print(bad[:5]) if bad else None;ok('no money or payout parts',not money);print(money) if money else None
  B.click('[data-a="view|cycle"]') if B.locator('[data-a="view|cycle"]').count() else (go(B,'planner'),B.click('[data-a="view|cycle"]'));B.click('[data-a^="edc|"]');ok('no earnings field in a cycle',B.locator('#f-money').count()==0);B.keyboard.press('Escape')
  B.click('[data-a=edm]');ms=B.eval_on_selector_all('#f-m option','l=>l.map(o=>o.value)');ok('milestone months follow the cycles into next year',ms[0]=='2027-01' and ms[-1]=='2028-01' and len(ms)==13);B.fill('#f-t','First chat');B.select_option('#f-m','2028-01');B.click('#df .b');settle(B);ok('milestone saved',G('miles')['items'][0]['m']=='2028-01')
  gid=G('goals')['items'][0]['id'];go(B,'goals');B.click(f'[data-a="vis|{gid}"]');B.click(f'[data-a="edg|{gid}"]');B.on('dialog',lambda d:d.accept());B.click('#dlg [data-a=del]');settle(B);ok('works with no goals','No goals yet' in B.inner_text('#m'))
  go(B,'progress');B.click('[data-a="eda||h"]');B.fill('#f-t','Read');B.click('#df .b');settle(B);ok('can add a habit without a goal',G('actions')['items'][-1]['t']=='Read');go(B,'planner');B.click('[data-a="view|week"]');B.click('[data-a="eda"]');ok('can add an action without a goal',B.locator('#f-t').count()==1);B.keyboard.press('Escape')
  # password
  def pw(a,c):B.click('#ac');B.click('#dlg summary >> text=Password and locks');B.click('[data-a=npw]');B.fill('#f-p1',a);B.fill('#f-p2',c);B.click('#df .b');B.wait_for_timeout(500);return B.inner_text('#toast')
  ok('short password refused','12 characters' in pw('short','short') and not PW);ok('different passwords refused','different' in pw('longenough-1234','longenough-1235') and not PW);ok('password changed','Password changed' in pw('longenough-1234','longenough-1234') and PW==[('pat@friend.co','longenough-1234')])
  # owner and friend on the same computer
  fr=json.dumps(DBF,sort_keys=True);A.goto(L);enter(A,'me@x.co');A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);ok("the owner's plan still loads",TITLE in A.inner_text('#m') and len(DB)==6);go(A,'progress');ok('and keeps the money log','Money' in A.inner_text('#m'))
  A.click('#ac');A.click('#dlg [data-a=out]');enter(A,'pat@friend.co');settle(A);t=''
  for v in('overview','goals','planner','progress','reflect'):go(A,v);t+=A.inner_text('body')
  ok('friend signing in on the same computer sees only theirs',"Pat's 2027" in t and not any(x in t for x in mine));ok('and changes nothing in either account',json.dumps(DBF,sort_keys=True)==fr and len(DB)==6)
  A.click('#ac');A.click('#dlg [data-a=out]');enter(A,'me@x.co');settle(A);go(A,'overview');ok('owner comes back to their own',TITLE in A.inner_text('#m') and 'Spanish' not in A.inner_text('body'))
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
