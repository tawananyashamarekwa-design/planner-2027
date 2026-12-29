# Editing one day or one week: remove, put back and add tasks. Run: python tests/edit_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,offB=dev(b,360,'light');T='2027-01-12';W='2027-01-11'
  settle=lambda g:g.wait_for_timeout(1300);shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png')
  day=lambda s=T:DB.get('days/'+s,{}).get('data',{});acts=lambda:DB['plan/actions']['data']['items'];box=lambda g=A:g.inner_text('#dlg')
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500);plan0=json.dumps(acts())
  tasks=lambda g=A:g.eval_on_selector_all('#daily .task[data-a^="tog|"]',"l=>l.map(x=>x.dataset.a.split('|')[2])")
  total=lambda:int(A.inner_text('#daily .n >> nth=0').split('/')[1]);cl=lambda g=A:g.click('#dlg [data-a=edx]')
  t0=tasks();n0=total();x=t0[0];y=t0[1];ed=lambda g=A:g.click(f'[data-a="edd|{T}"]')
  # one day
  A.click(f'#daily .task[data-a="tog|{T}|{x}"]');ed();ok('lists every task of the day',A.locator('#dlg [data-a^="cutd|"]').count()==len(t0));shot(A,'edit-day')
  A.click(f'#dlg [data-a="cutd|{T}|{x}"]');settle(A);ok('removed from the day',x not in tasks() and total()==n0-1 and x not in day()['done']);ok('window stays open with Put back',A.locator(f'#dlg [data-a="putd|{T}|{x}"]').count()==1)
  ok('the plan itself is unchanged',json.dumps(acts())==plan0)
  A.click(f'#dlg [data-a="putd|{T}|{x}"]');settle(A);ok('put back with its tick',x in tasks() and day()['done'].get(x)==1 and total()==n0)
  A.click(f'#dlg [data-a="cutd|{T}|{y}"]');cl();settle(A);A.evaluate("location.hash='planner'");A.wait_for_timeout(200)
  A.evaluate("location.hash='overview'");A.wait_for_timeout(200);ok('stays removed',y not in tasks())
  A.clock.set_system_time('2027-01-13T10:00:00');A.reload();A.wait_for_selector('#daily');ok('the next day still has it',y in tasks() or not any(a['id']==y and 2 in a['days'] for a in acts()));A.clock.set_system_time('2027-01-12T10:00:00');A.reload();A.wait_for_selector('#daily');A.wait_for_timeout(900)
  def add(t=None,pick=None,sc='',days=None,ref='addd|'+T):
    A.click(f'#dlg [data-a="{ref}"]')
    if pick:A.select_option('#f-pick',pick);ok('no name asked for a planned task',not A.is_visible('#f-t'))
    else:A.fill('#f-t',t)
    if days is not None:
      for c in A.locator('#df [name=days]').all():c.set_checked(int(c.get_attribute('value')) in days)
    A.select_option('#f-sc',sc);A.click('#df .b');settle(A)
  ed();add('Call <b>home</b>');ok('new task for this day only',[e['t'] for e in day()['extra']]==['Call <b>home</b>'] and json.dumps(acts())==plan0);ok('saved text is shown as text','Call <b>home</b>' in box() and A.locator('#dlg .edr b').count()==0)
  A.click(f'#dlg [data-a="cutx|{T}|0"]');settle(A);ok('new task removed',day()['extra']==[]);A.click('#dlg [data-a^="putx|"]');settle(A);ok('and put back',len(day()['extra'])==1)
  A.click(f'#dlg [data-a="exn|{T}|0"]');A.fill('#f-t','Call home');A.click('#df .b');settle(A);ok('to-do can be renamed',day()['extra'][0]['t']=='Call home' and 'Edit today' in box())
  oth=[a for a in acts() if 1 not in a['days'] and 1 in a['cycles']][0];add(pick=oth['id']);ok('a task from another day joins today',oth['id'] in tasks() and day()['on']=={oth['id']:1} and json.dumps(acts())==plan0)
  A.click(f'#dlg [data-a="cutd|{T}|{oth["id"]}"]');settle(A);ok('and leaves again',oth['id'] not in tasks())
  add(pick=y);ok('adding a removed task brings it back',y in tasks() and not day()['off'].get(y))
  add('Stretch',sc='1');s=acts()[-1];ok('every week adds it to the plan',s['t']=='Stretch' and s['days']==[1] and s['cycles']==[1,2,3,4] and s['id'] in tasks())
  A.click('#dlg [data-a^="addd|"]');A.fill('#f-t','   ');A.click('#df .b');A.wait_for_timeout(200);ok('an empty name adds nothing',len(day()['extra'])==1);cl()
  # phone gets it, and both devices can edit the same day
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);ok('phone shows the same day',sorted(tasks(B))==sorted(tasks()))
  offB['v']=True;ed(B);B.click(f'#dlg [data-a="cutd|{T}|{t0[2]}"]');B.wait_for_timeout(300);shot(B,'edit-day-ph');ok('fits a small phone',B.evaluate("document.documentElement.scrollWidth<=360&&document.querySelector('#dlg').scrollWidth<=document.querySelector('#dlg').clientWidth"));cl(B)
  ed();A.click(f'#dlg [data-a="cutd|{T}|{t0[3]}"]');cl();settle(A);offB['v']=False;both=lambda:all(i not in tasks() and i not in tasks(B) for i in t0[2:4])
  for _ in range(5):
    sync(B);sync(A)
    if both():break
  ok('edits on two devices both count',both())
  # one week
  sc=lambda:A.evaluate("document.querySelector('#week').innerText");w=[a for a in acts() if len(a['days'])<7 and 1 not in a['days'] and 1 in a['cycles'] and len(a['days'])>1][0];wi=w['id'];p1=json.dumps(acts())
  ok('week lists it',w['t'] in sc());A.click(f'[data-a="edw|{W}"]');shot(A,'edit-week');A.click(f'#dlg [data-a="cutw|{W}|{wi}"]');settle(A);ok('removed from this week',w['t'] not in sc() and json.dumps(acts())==p1)
  ok('every planned day is off',all(day(f'2027-01-{11+d}').get('off',{}).get(wi)==1 for d in w['days']))
  A.click(f'#dlg [data-a="putw|{W}|{wi}"]');settle(A);ok('put back in the week',w['t'] in sc())
  add('Fix the bike',days=[3,5],ref='addw|'+W);o=acts()[-1];ok('new task for this week only',o['only']==W and o['days']==[3,5] and o['cycles']==[] and 'Fix the bike' in sc() and 'Thu, Sat' in sc())
  A.click(f'#dlg [data-a="eda|{o["id"]}"]');ok('one-week task has no cycles to pick',A.locator('#df [name=cycles]').count()==0);A.fill('#f-t','Fix bike');A.click('#df .b');settle(A);ok('renaming keeps it to one week',acts()[-1].get('only')==W and acts()[-1]['t']=='Fix bike' and 'Edit this week' in box())
  free=[d for d in (6,5,4,3,2) if d not in w['days']][0];add(pick=wi,days=[free],ref='addw|'+W);ok('an extra day for a planned task',day(f'2027-01-{11+free}')['on']=={wi:1} and wi in [a['id'] for a in acts()]);cl();shot(A,'edit-home')
  A.clock.set_system_time('2027-01-19T10:00:00');A.reload();A.wait_for_selector('#week');ok('gone next week','Fix bike' not in sc() and w['t'] in sc() and all(i in tasks() for i in t0))
  A.click('#week [data-a^="win|"]');A.wait_for_timeout(300);A.click('[data-a="wn|1"]');A.click('[data-a="edw|2027-01-25"]');ok('can edit a coming week','Edit week of 25 January' in box());cl()
  # score and streak
  A.clock.set_system_time('2027-01-19T10:00:00');A.evaluate("location.hash='overview'");A.wait_for_timeout(300)
  z=[a for a in acts() if a.get('habit') and len(a['days'])==7][0]['id'];ok('there is a daily habit to test',bool(z))
  for s in [f'2027-01-{d:02}' for d in range(4,11)]:
    r=DB.setdefault('days/'+s,{'path':'days/'+s,'data':{'done':{},'extra':[],'top':['','','']},'version':0});r['data']['done'][z]=1;r['version']+=1
  for s in [f'2027-01-{d}' for d in range(11,18)]:
    r=DB.setdefault('days/'+s,{'path':'days/'+s,'data':{'done':{},'extra':[],'top':['','','']},'version':0});r['data'].setdefault('off',{})[z]=1;r['data']['done'].pop(z,None);r['version']+=1
  sync(A);A.reload();A.wait_for_selector('#week');go(A,'progress');A.click(f'[data-a="hab|{z}"]');ok('a week off does not break a streak','1 week streak' in box())
  # a tap outside closes any window
  A.click('#dlg [data-a=x]');isop=lambda g:g.evaluate("document.querySelector('#dlg').open")
  for g,n in((A,'PC'),(B,'phone')):
    out=lambda:(g.mouse.click(4,400),g.wait_for_timeout(120))
    go(g,'goals');shut=[]
    for s in('.vt[data-a^="vis|"]','[data-a=tops]','[data-a=addg]','[data-a=acct]'):
      g.locator(s).first.click();was=isop(g);out();shut.append(was and not isop(g))
    go(g,'overview')
    for s in('[data-a^="edd|"]','[data-a^="edw|"]','[data-a=opts]','.tm','[data-a=drift]'):
      g.locator(s).first.click();was=isop(g);out();shut.append(was and not isop(g))
    ok(n+': a tap outside closes every window',all(shut));
    g.locator('[data-a^="edd|"]').first.click();r=g.locator('#dlg').bounding_box();g.mouse.click(r['x']+6,r['y']+6);ok(n+': a tap on its edge does not',isop(g))
    g.mouse.move(r['x']+40,r['y']+40);g.mouse.down();g.mouse.move(4,400);g.mouse.up();ok(n+': dragging out does not',isop(g))
    g.click('#dlg [data-a^="addd|"]');g.fill('#f-t','Half typed');out();ok(n+': unsaved typing is kept once',isop(g) and g.input_value('#f-t')=='Half typed' and 'Not saved yet' in box(g));shot(g,'unsaved-'+n);out();ok(n+': a second tap closes it',not isop(g))
    g.locator('[data-a=opts]').first.click();g.keyboard.press('Escape');ok(n+': Escape still works',not isop(g))
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
