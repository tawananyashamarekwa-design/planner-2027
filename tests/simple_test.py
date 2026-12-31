# The simple layout: three pages, a calm Today, short Add goal, hidden extras and Show everything. Run: python tests/simple_test.py PLAN [SCREENSHOT_FOLDER]
import os;os.environ['SIMPLE']='1'
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,360,'dark');B,_=dev(b,1100,'light')
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/simple-{n}.png',full_page=True)
  def until(f,g=A):
    for _ in range(24):
      if f():return True
      g.wait_for_timeout(250)
    return False
  P=lambda k:DB['plan/'+k]['data'];day=lambda:DB.get('days/2027-01-12',{}).get('data',{});M=lambda:A.inner_text('#m');dl=lambda:A.inner_text('#dlg');tabs=lambda g=A:g.locator('#tabs a').all_inner_texts()
  wide=lambda g:g.evaluate('document.documentElement.scrollWidth-innerWidth')<=0
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);before=json.dumps({k:P(k) for k in('goals','actions','miles')},sort_keys=True)
  # today
  ok('three tabs',tabs()==['Today','Goals','Review']);ok('next 3 tasks',A.locator('#daily .task').count()==3);ok('and the rest behind one button','Show 5 more' in M());ok('no Set time on every row','Set time' not in M());ok('one Edit button',A.locator('#daily [data-a^="edit|"]').count()==1 and A.locator('#daily [data-a^="edd|"],#daily [data-a^="ord|"],#daily [data-a^="must|"],#daily [data-a=opts]').count()==0)
  ok('plain words',not re.search(r'Cycle|[Dd]rift\b(?! log)|[Mm]ust-do|Execution',M()) and 'Week 2 of 51' in M());ok('no distraction button',A.locator('[data-a=drift]').count()==0);ok('week is folded',A.locator('#week .task,#week .wkr').count()==0 and 'Later this week' in M())
  A.click('[data-a="det|wk1"]');ok('week opens',A.locator('#week .wkr').count()>0 and A.locator('#week [data-a^="edw|"]').count()==1);A.click('[data-a="det|wk1"]')
  first=A.locator('#daily .task .tx').first.inner_text();A.locator('#daily .task').first.click();A.wait_for_timeout(200)
  ok('a ticked task makes room for the next',A.locator('#daily .task').count()==3 and first not in A.locator('#daily .task .tx').all_inner_texts() and '1/8' in M());ok('the button counts it','Show 4 more, 1 done' in M());ok('and offers undo','Undo' in A.inner_text('#toast'));A.click('#toast [data-a=undo]');A.wait_for_timeout(200);ok('undo brings it back','0/8' in M() and A.locator('#daily .task .tx').first.inner_text()==first)
  A.click('[data-a=allt]');ok('show all',A.locator('#daily .task').count()==8 and 'Show less' in M())
  for _ in range(8):A.locator('#daily .task:not(.on)').first.click()
  ok('all done','All done for today' in M() and '8/8' in M());A.click('[data-a=allt]');ok('done tasks fold away',A.locator('#daily .task').count()==0 and 'Show 8 done' in M());A.click('[data-a=allt]')
  for _ in range(8):A.locator('#daily .task.on').first.click()
  A.click('[data-a=allt]');A.fill('#exi','Call <b>mum</b>');A.click('#exf .g');A.wait_for_timeout(200);ok('an extra to-do shows, text stays text','Call <b>mum</b>' in M() and '0/9' in M())
  # edit
  A.locator('#daily [data-a^="edit|"]').click();shot(A,'edit');t=dl();ok('Edit holds everything',all(x in t for x in('Add or remove tasks','Change the order','Pick my top 3','Set times','Edit the whole week','low energy')))
  A.click('#dlg [data-a^="must|"]');A.locator('#df [name=must]').nth(4).check();A.click('#df .b');A.wait_for_timeout(200);ok('top 3 comes first',A.locator('#daily .task[data-a^="tog|"]').count()==1 and 'My top 3 for today' in M() and 'Show 7 more' in M())
  A.locator('#daily .task[data-a^="tog|"]').click();A.wait_for_timeout(200);ok('top 3 done is a good day','so today is a good day' in M())
  A.locator('#daily [data-a^="edit|"]').click();A.click('#dlg [data-a="low|1"]');ok('low energy','Small versions count today' in M());A.locator('#daily [data-a^="edit|"]').click();A.click('#dlg [data-a="low|0"]')
  A.locator('#daily [data-a^="edit|"]').click();A.click('#dlg [data-a^="edd|"]');A.locator('#dlg [data-a^="cutd|"]').first.click();A.wait_for_timeout(200);A.keyboard.press('Escape');ok('remove works from there','/8' in M())
  A.locator('#daily [data-a^="edit|"]').click();A.click('#dlg [data-a=times]');A.fill('#f-a0','14:00');A.click('#df .b');A.wait_for_timeout(200);ok('times can be set',any(x.get('at')=='14:00' for x in P('actions')['items']) or until(lambda:any(x.get('at')=='14:00' for x in P('actions')['items'])))
  # goals and plan
  go(A,'goals');ok('plan opens from Goals','Plan' not in tabs());A.click('[data-a="go|planner"]');A.wait_for_timeout(300);ok('Goals tab stays lit',A.inner_text('#tabs [aria-current]')=='Goals' and 'My plan' in M());bad=[]
  for v in('year','cycle','month','week'):A.click(f'[data-a="view|{v}"]');bad+=re.findall(r'Cycle|must-do|undefined|NaN',M());bad+=[] if wide(A) else ['wide '+v]
  ok('plan pages use plain words and fit',not bad);print(bad) if bad else None
  A.click('[data-a="view|cycle"]');A.locator('[data-a="cyn|1"]').click();ok('second part counts on from the first',A.locator('[data-a^="win|"]').first.inner_text()=='14');A.click('[data-a="view|week"]');A.locator('[data-a="go|goals"]').click();A.wait_for_timeout(300)
  # add goal
  A.click('[data-a=addg]');A.wait_for_timeout(200);vis=A.locator('#df>label:visible,#df>.fl:visible').count();ok('Add goal asks three things',vis==3 and 'More options' in dl());shot(A,'addgoal');ok('fits a small phone',wide(A));n=len(P('goals')['items'])
  A.fill('#f-t','Run <i>5 km</i>');A.fill('#f-act','Run, 20 min')
  for i in range(7):A.locator('#df [name=days]').nth(i).set_checked(i in(1,3))
  A.click('#df .b');A.wait_for_timeout(300);ok('the new goal is shown, text stays text','Run <i>5 km</i>' in M() and A.locator('.vt.lit').count()==1);until(lambda:len(P('goals')['items'])==n+1);G=P('goals')['items'][-1];a=P('actions')['items'][-1]
  ok('goal and task are saved and linked',G['type']=='auto' and G['action']==a['id'] and a['goal']==G['id'] and a['days']==[1,3] and G['target']>80);go(A,'overview');A.click('[data-a=allt]');ok('the task is on today, a Tuesday','Run, 20 min' in M())
  A.locator('#daily .task',has_text='Run, 20 min').click();A.wait_for_timeout(200);go(A,'goals');A.click(f'[data-a="vis|{G["id"]}"]');ok('ticking it moves the goal','1 of' in dl().replace('\n',' '));A.keyboard.press('Escape')
  A.click('[data-a=addg]');A.fill('#f-t','Save');A.fill('#f-act','Put money aside');A.locator('#df summary').click();A.select_option('#f-kit','');A.fill('#f-target','');A.locator('#df summary').click();A.click('#df .b');A.wait_for_timeout(200);ok('a missed field opens More options',A.locator('#df details[open]').count()==1);A.fill('#f-target','50');A.fill('#f-unit','coins');A.click('#df .b');until(lambda:len(P('goals')['items'])==n+2);ok('can still count a number',P('goals')['items'][-1]['type']=='num' and P('goals')['items'][-1]['target']==50);A.keyboard.press('Escape')
  # review
  for h in('progress','reflect'):go(A,h);ok(f'old address #{h} opens Review','Review' in M() and A.inner_text('#tabs [aria-current]')=='Review')
  t=M();ok('extras are hidden',not re.search('Screen time|Distractions|Energy|Life areas|Execution|Drifts',t));ok('tasks done, habits and money are there',all(x in t for x in('Tasks done','Habits','Money')));ok('two questions first',A.locator('#rev textarea').count()==2);shot(A,'review');A.click('[data-a="det|mq"]');ok('the rest on request',A.locator('#rev textarea').count()==4)
  A.fill('#rev textarea >> nth=0','Slept well');until(lambda:any(k.startswith('reviews/') for k in DB));A.click('[data-a="rv|cycle"]');ok('12 weeks view','Weeks 1 to 12' in M() and 'Past reviews' in M());shot(A,'review12');A.click('[data-a="det|past"]');A.click('[data-a^="old|"]');A.wait_for_timeout(200);ok('past review opens',A.input_value('#rev textarea >> nth=0')=='Slept well')
  # extras
  def views():A.click('#ac');A.click('#dlg [data-a=views]')
  views();shot(A,'views');ok('all extras start off',A.locator('#dlg [aria-checked=true]').count()==0 and A.locator('#dlg [role=switch]').count()==5)
  for k in('scr','drift','en','areas'):A.click(f'#dlg [data-a="vw|{k}"]')
  ok('switches turn on',A.locator('#dlg [aria-checked=true]').count()==4);A.click('#dlg [data-a=edx]');t=M();ok('extras appear in Review',all(x in t for x in('Screen time','Distractions','Energy','Life areas')));shot(A,'extras');ok('still fits',wide(A));go(A,'overview');A.click('[data-a=drift]');ok('I got distracted logs it','Saved at' in dl());A.keyboard.press('Escape')
  views();A.click('#dlg [data-a="vw|drift"]');A.click('#dlg [data-a=edx]');ok('and can be hidden again',A.locator('[data-a=drift]').count()==0);ok('hiding keeps the data',until(lambda:len(day().get('drift',[]))==1))
  # show everything, on every device
  views();A.click('#dlg [data-a="vw|full"]');A.wait_for_timeout(200);A.click('#dlg [data-a=edx]');ok('Show everything brings five pages back',tabs()==['Today','Goals','Plan','Progress','Reflect'] and 'Log a drift' in M() and 'Set time' in M() and 'Cycle 1' in M());ok('synced',until(lambda:P('core').get('view',{}).get('full')==1))
  B.goto(L);B.wait_for_selector('#lf');signin(B);ok('the other device follows',until(lambda:len(tabs(B))==5,B));go(A,'reflect');A.click('#ac');A.click('#dlg [data-a=views]');A.click('#dlg [data-a="vw|full"]');A.wait_for_timeout(200);A.click('#dlg [data-a=edx]');ok('back to simple from any page',len(tabs())==3 and 'Review' in M());until(lambda:'full' not in P('core')['view']);sync(B);ok('there too',until(lambda:len(tabs(B))==3,B));shot(B,'wide')
  go(A,'goals');now={k:P(k) for k in('goals','actions','miles')};old=json.loads(before);ok('no goal, task or milestone was lost',all({x['id'] for x in old[k]['items']}<={x['id'] for x in now[k]['items']} for k in old))
  # another day
  go(A,'planner');A.click('[data-a="view|month"]');A.click('[data-a="day|2027-01-11"]');A.wait_for_timeout(300);ok('another day shows every task','Show ' not in A.inner_text('#daily') and A.locator('#daily .task').count()>3)
  A.click('#ac');shot(A,'account');A.click('#dlg summary >> text=Backups');ok('backups are in the account window',A.locator('#dlg [data-a=copyall]:visible').count()==1);A.keyboard.press('Escape')
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
