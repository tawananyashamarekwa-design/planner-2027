# Schedule, reminders, widget data, fair score, look back and daily copies. Run: python tests/time_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
# Stand-in for the phone: records what the app asks Android to do.
PHONE='''window.N={pend:[],calls:0,wid:null,ticks:[],on:{}};window.Capacitor={Plugins:{App:{addListener(){}},LocalNotifications:{
 requestPermissions:async()=>({display:'granted'}),createChannel:async()=>{},registerActionTypes:async o=>{N.types=o.types},addListener(e,f){N.on[e]=f},
 getPending:async()=>({notifications:N.pend.map(x=>({id:x.id}))}),cancel:async o=>{const s=new Set(o.notifications.map(x=>x.id));N.pend=N.pend.filter(x=>!s.has(x.id))},
 schedule:async o=>{N.calls++;const l=JSON.parse(JSON.stringify(o)).notifications;for(const x of l)if(N.pend.some(y=>y.id==x.id))throw Error('same id');N.pend.push(...l)}},
 Planner:{setWidget:async o=>{N.wid=JSON.parse(o.json)},takeTicks:async()=>{const j=JSON.stringify(N.ticks);N.ticks=[];return{json:j}}}}};'''
with sync_playwright() as p:
  b=p.chromium.launch();A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark');B.add_init_script(PHONE);DAY='days/2027-01-12'
  settle=lambda g:g.wait_for_timeout(1300)
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png',full_page=True)
  day=lambda:DB[DAY]['data'];act=lambda i:[a for a in DB['plan/actions']['data']['items'] if a['id']==i][0]
  pend=lambda:B.evaluate('N.pend');local=lambda x:B.evaluate('s=>{const d=new Date(s);return d.getDate()+" "+d.getHours()+":"+d.getMinutes()}',x['schedule']['at'])
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500)
  # usual times
  go(A,'schedule');ok('every task has a time button',A.locator('#daily .tm',has_text='Set time').count()==A.locator('#daily .task').count()>3);A.click('[data-a=opts]');A.click('[data-a=times]')
  ids=[a['id'] for a in DB['plan/actions']['data']['items']]
  for i,v in(('read','21:30'),('work','10:30'),('ea1','14:00')):A.fill(f'#f-a{ids.index(i)}',v)
  A.click('#df .b');settle(A);ok('usual times saved',act('work')['at']=='10:30' and act('read')['at']=='21:30' and act('ny')['at']=='')
  ok('sorted by time',A.locator('#daily .tx').all_inner_texts()[0].startswith('Work out') and A.locator('#daily .tm:not(.dim)').all_inner_texts()==['10:30','14:00','21:30']);ok('next shown','at 10:30, in 30 min' in A.inner_text('#nx'))
  # one day only, and overlap
  A.locator('#daily .tm').nth(1).click();A.fill('#f-at','11:00');A.select_option('#f-sc','day');A.click('#df .b');settle(A);ok('one-day change',day()['at']=={'ea1':'11:00'} and act('ea1')['at']=='14:00');ok('overlap flagged','Overlaps with Work out' in A.inner_text('#m'))
  A.fill('#exi','Call <i>bank</i>');A.click('#exf button');A.locator('#daily .tm').last.click();A.fill('#f-at','12:30');A.fill('#f-len','20');A.click('#df .b');settle(A);ok('one-off added',day()['extra'][0]['at']=='12:30' and 'Call <i>bank</i>' in A.inner_text('#m'));shot(A,'pc-schedule')
  go(A,'planner');A.click('[data-a="view|month"]');A.click('[data-a="day|2027-01-13"]');A.wait_for_timeout(300);ok('tomorrow uses usual time, ticks locked','14:00' in A.locator('#daily .tm').all_inner_texts() and A.locator('#daily .task').first.is_disabled());A.click('[data-a="dn|-1"]');A.wait_for_timeout(300);ok('one day back is the main page',A.locator('#week').count()==1)
  # phone reminders
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);ok('no reminders until turned on',pend()==[]);go(B,'overview');B.click('[data-a=opts]');B.click('[data-a=rem]');B.click('[data-a=remon]');settle(B);l=pend()
  today=[x for x in l if local(x).startswith('12 ')];ok('today planned: '+', '.join(local(x) for x in today),[local(x) for x in today]==['12 10:30','12 11:0','12 12:30','12 21:0','12 21:30'])
  ok('later days planned too',len({local(x).split()[0] for x in l})==10 and len(l)<200);ok('tasks have buttons',today[0]['actionTypeId']=='task' and 'Work out' in today[0]['title'] and B.evaluate('N.types[0].actions.length')==2);shot(B,'phone-schedule')
  B.click('[data-a=remset]');B.select_option('#f-lead','10');B.fill('#f-pm','');B.click('#df .b');settle(B);B.click('#dlg [data-a=x]');t=[local(x) for x in pend() if local(x).startswith('12 ')];ok('early warning and evening off',t==['12 10:20','12 10:50','12 12:20','12 21:20'])
  # tick cancels the reminder, buttons work, snooze returns
  B.locator('#daily .task').first.click();settle(B);ok('done task is not announced',not any('Work out' in x['title'] and local(x).startswith('12 ') for x in pend()))
  tap=lambda x,a:B.evaluate('([x,a])=>N.on.localNotificationActionPerformed({actionId:a,notification:{extra:x}})',[x,a]);ea={'k':'a','i':'ea1','d':'2027-01-12'}
  tap(ea,'snooze');settle(B);s=[x for x in pend() if x['title'].startswith('Again')];ok('snooze comes back in 10 min',len(s)==1 and local(s[0]) in('12 10:10','12 10:11'))
  tap(ea,'tap');B.wait_for_timeout(300);ok('tap opens that task','EA build' in B.inner_text('.one h1'));tap(ea,'done');settle(B);ok('Done from reminder',day()['done'].get('ea1')==1 and not any(x['title'].startswith('Again') for x in pend()))
  # timer is announced
  go(B,'focus');B.locator('[data-a="start|5"]').click();settle(B);ok('timer end planned',sum(x['title']=='Time is up' for x in pend())==1);B.click('[data-a=pause]');settle(B);ok('pause cancels it',not any(x['title']=='Time is up' for x in pend()))
  # widget
  w=B.evaluate('N.wid.days');ok('widget list',len(w)==7 and all(x['i'] not in('work','ea1') for x in w['2027-01-12']) and any(x['i']=='read' for x in w['2027-01-12']))
  B.evaluate("N.ticks=[{d:'2027-01-12',i:'read'}];document.dispatchEvent(new Event('visibilitychange'))");settle(B);settle(B);ok('widget tick is saved',day()['done'].get('read')==1 and all(x['i']!='read' for x in B.evaluate("N.wid.days['2027-01-12']")))
  # fair score: Monday two of three must-dos plus a bonus, Tuesday as above without picks (3 done of 3)
  DB['days/2027-01-11']={'path':'days/2027-01-11','version':1,'data':{'done':{'ny':1,'work':1,'mind':1},'must':{'ny':1,'work':1,'chess':1},'extra':[],'top':['','','']}}
  sync(A);go(A,'reflect');s=A.inner_text('#m');n=sum(min(3,sum(d in a['days'] and 1 in a['cycles'] for a in DB['plan/actions']['data']['items'])) for d in range(1,7))+3;ok(f'must-dos count, bonus is extra: 5 of {n}',f'{round(500/n)}%' in s and 'plus 1 bonus' in s)
  go(A,'progress');A.click('[data-a="det|back"]');s=A.inner_text('#back');ok('look back','showed up on 2 of 12 days' in s and 'Workout' in s and '6 ticks' in s);shot(A,'pc-back');A.click('#back [data-a="day|2027-01-11"]');A.wait_for_timeout(300);ok('a day opens','11 January' in A.inner_text('#m'))
  # daily copies
  A.wait_for_timeout(1500);go(A,'overview');A.click('#ac');A.click('[data-a=title]');A.fill('#f-title','Oops');A.click('#df .b');settle(A);A.click('#ac');A.click('[data-a=backs]');A.wait_for_timeout(400);ok('one copy a day',A.locator('[data-a^=bk]').count()==1)
  A.click('[data-a^=bk]');A.wait_for_timeout(300);shot(A,'pc-restore');A.click('[data-a=bkgo]');settle(A);settle(A);ok('going back works',DB['plan/core']['data']['title']==TITLE and TITLE in A.inner_text('h1') and len(day()['done'])>=3)
  A.click('#ac');A.click('[data-a=backs]');A.wait_for_timeout(400);ok('copy kept from before',A.locator('[data-a^=bk]').count()==2);A.click('#dlg [data-a=x]')
  # sign out
  B.click('#ac');B.click('[data-a=out]');settle(B);ok('sign out clears reminders, widget and copies',pend()==[] and B.evaluate('N.wid')=={} and B.evaluate("new Promise(r=>{const q=indexedDB.open('planner-backups',1);q.onsuccess=()=>{const g=q.result.transaction('b').objectStore('b').count();g.onsuccess=()=>r(g.result)}})")==0)
  signin(B)
  for t in 'overview goals planner focus progress reflect'.split():go(B,t);w=B.evaluate("document.documentElement.scrollWidth");ok('fits phone: '+t,w<=375)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
