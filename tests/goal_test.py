# Editing everything about a goal in one window. Run: python tests/goal_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,_=dev(b,360,'light')
  settle=lambda g:g.wait_for_timeout(1300);shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png')
  acts=lambda:DB['plan/actions']['data']['items'];box=lambda g=A:g.inner_text('#dlg')
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B)
  # everything about a goal in one window
  gl=lambda i:[x for x in DB['plan/goals']['data']['items'] if x['id']==i][0];ms=lambda:DB['plan/miles']['data']['items']
  def opn(i,g=A):g.keyboard.press('Escape');g.wait_for_timeout(100);go(g,'overview');go(g,'goals');g.click(f'[data-a="vis|{i}"]');g.click(f'[data-a="edg|{i}"]')
  def sv(g=A):g.click('#df .b');settle(g)
  u=[x for x in DB['plan/goals']['data']['items'] if x['type']=='auto'][0]['id'];ai=[k for k,a in enumerate(acts()) if a['goal']==u][0];keep=json.dumps([a for a in acts() if a['goal']!=u]);h0=json.dumps(DB['plan/miles']['data'])
  opn(u);bx=lambda s:A.locator('#df '+s).bounding_box();ok('Delete left, Save right',bx('[data-a=del]')['x']<bx('.fr [data-a=x]')['x']<bx('.fr .b')['x']);v0=DB['plan/goals']['version'];sv();ok('saving without changes writes nothing',DB['plan/goals']['version']==v0)
  A.click(f'[data-a="edg|{u}"]');shot(A,'goal-edit');A.fill('#f-t','Move more');A.fill('#f-by','2027-08-31');A.fill('#f-target','200');A.fill('#f-an0','Train, 30 min');A.fill('#f-aa0','06:30')
  for c in A.locator('#df [name=ad0]').all():c.set_checked(c.get_attribute('value') in('0','2','4'))
  sv();g=gl(u);a=acts()[ai];ok('goal, date and target saved',(g['t'],g['by'],g['target'])==('Move more','2027-08-31',200));ok('days, time and name of its task saved',(a['t'],a['days'],a['at'],a['goal'])==('Train, 30 min',[0,2,4],'06:30',u) and a['cycles']);ok('other tasks and milestones untouched',json.dumps([a for a in acts() if a['goal']!=u])==keep and json.dumps(DB['plan/miles']['data'])==h0)
  ok('finish date shows on the goal','Finish by 31 August 2027' in box() and 'days left' in box());shot(A,'goal-view')
  A.click(f'[data-a="edg|{u}"]');A.click('summary:has-text("Add a weekly action")');A.fill('#f-anN','Swim');A.locator('#df [name=adN][value="5"]').check();A.click('summary:has-text("Add a milestone")');A.fill('#f-mtN','Halfway');A.select_option('#f-mmN','2027-06');A.fill('#f-by','');sv()
  ok('new weekly action',acts()[-1]['t']=='Swim' and acts()[-1]['days']==[5] and acts()[-1]['goal']==u);ok('new milestone',(ms()[-1]['t'],ms()[-1]['m'],ms()[-1]['goal'])==('Halfway','2027-06',u) and ms()[-1]['c'] in(1,2,3,4));ok('date can be cleared','by' not in gl(u))
  A.click(f'[data-a="edg|{u}"]');A.click('summary:has-text("1 milestone")');A.select_option('#f-mm0','2027-11');A.fill('#f-mt0','Nearly');sv();ok('milestone moved and renamed',(ms()[-1]['t'],ms()[-1]['m'])==('Nearly','2027-11'));A.click('#dlg [data-a=x]')
  for k in('ladder','stages','grades','shelf','fees','rating','income','keys','teeth'):
    l=[x for x in DB['plan/goals']['data']['items'] if x['type']==k]
    if not l:continue
    i=l[0]['id'];was=json.dumps(l[0],sort_keys=True);opn(i);A.fill('#f-why','Because');sv();n={**gl(i),'why':l[0]['why']};ok(k+': editing one thing keeps the rest',json.dumps(n,sort_keys=True)==was and gl(i)['why']=='Because')
  L_=[x for x in DB['plan/goals']['data']['items'] if x['type']=='ladder'][0];i=L_['id'];L_=[x for x in L_['items']];A.keyboard.press('Escape');go(A,'overview');go(A,'goals');A.click(f'[data-a="vis|{i}"]');A.click(f'[data-a="step|{i}|0"]');settle(A);A.click(f'[data-a="edg|{i}"]')
  s=A.input_value('#f-steps').split('\n');A.fill('#f-steps','\n'.join(['Brand new | A note']+s));sv();q=gl(i)['items'];ok('a step added on top is not ticked, old ones keep ticks and notes',(q[0]['t'],q[0]['when'],q[0]['done'])==('Brand new','A note',False) and q[1]['done'] and [x.get('when','') for x in q[1:]]==[x.get('when','') for x in L_])
  sync(B);opn(u,B);B.wait_for_timeout(200);shot(B,'goal-edit-phone');ok('goal editor fits a phone',B.evaluate("document.querySelector('#dlg').scrollWidth<=document.querySelector('#dlg').clientWidth"));ok('Save is in view without scrolling',B.locator('#df .fr .b').bounding_box()['y']<760)
  B.keyboard.press('Escape');A.keyboard.press('Escape');go(A,'overview');go(A,'goals');A.click('[data-a=addg]');A.fill('#f-t','Hike');A.fill('#f-by','2027-10-01');A.fill('#f-target','12');A.fill('#f-unit','times');sv();n=DB['plan/goals']['data']['items'][-1]
  ok('a new goal can have a finish date',(n['t'],n['by'],n['target'],n['unit'],n['cur'])==('Hike','2027-10-01',12,'times',0));opn(n['id']);A.fill('#f-cur','3');sv();ok('count can be edited',gl(n['id'])['cur']==3 and '3 of 12 times' in box())
  # a new goal is shown straight away
  for g,n in((A,'PC'),(B,'phone')):
    g.keyboard.press('Escape');go(g,'overview');go(g,'goals');g.evaluate('scrollTo(0,0)');g.click('[data-a=addg]');g.fill('#f-t','Swimming '+n);g.select_option('#f-area','health');g.click('#df .b');g.wait_for_timeout(1500)
    c=g.locator('.vt.lit');ok(n+': new goal is lit up and on screen',c.count()==1 and 'Swimming '+n in c.inner_text() and 0<=c.bounding_box()['y']<=800-c.bounding_box()['height']);shot(g,'new-goal-'+n)
  lift=A.locator('[data-a="vis|work"] .vp').inner_html();ok('swimming has its own drawing',A.locator('.vt.lit .vp').inner_html()!=lift);A.wait_for_timeout(5200);ok('the light goes out',A.locator('.vt.lit').count()==0)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
