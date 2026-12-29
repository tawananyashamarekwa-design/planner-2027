# Putting tasks and goals in your own order. Run: python tests/order_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,offB=dev(b,360,'light');T='2027-01-12'
  settle=lambda g:g.wait_for_timeout(1300);shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png');core=lambda:DB['plan/core']['data'];plan=lambda:json.dumps([DB['plan/goals']['data'],DB['plan/actions']['data']])
  day=lambda g=A:g.eval_on_selector_all('#daily .task[data-a^="tog|"]',"l=>l.map(x=>x.dataset.a.split('|')[2])");keys=lambda g=A,k='day':g.eval_on_selector_all(f'#dlg .ord[data-o^="{k}|"] li',"l=>l.map(x=>x.dataset.k)");cards=lambda g=A:g.eval_on_selector_all('#m .vis [data-a^="vis|"]',"l=>l.map(x=>x.dataset.a.split('|')[1])")
  def drag(g,i,j,k='day'):
    h=g.locator(f'#dlg .ord[data-o^="{k}|"] .hd');g.evaluate("e=>document.querySelector('#dlg').scrollTop=e?1e5:0",k=='extra');a=h.nth(i).bounding_box();c=h.nth(j).bounding_box();x=a['x']+20;g.mouse.move(x,a['y']+20);g.mouse.down();g.mouse.move(x,(a['y']+c['y'])/2+20,steps=4);g.mouse.move(x,c['y']+20+(6 if j>i else -6),steps=4)
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);[A.wait_for_timeout(500) for _ in range(20) if len(DB)<6];A.wait_for_timeout(1000);p0=plan();d0=day()
  # tasks
  A.click(f'#daily .task[data-a="tog|{T}|{d0[0]}"]');A.click(f'[data-a="ord|day|{T}"]');ok('window lists the day in its order',keys()==d0);ok('nothing saved by looking','dord' not in core())
  drag(A,0,3);shot(A,'order-drag');A.mouse.up();settle(A);w=d0[1:4]+[d0[0]]+d0[4:];ok('dragged down three places',keys()==w and day()==w);ok('ticks and plan are untouched',DB['days/'+T]['data']['done']=={d0[0]:1} and plan()==p0)
  drag(A,3,0);A.mouse.up();settle(A);ok('dragged back up',day()==d0)
  A.click(f'#dlg [data-a="mv|day|{T}|{d0[1]}|-1"]');settle(A);w=[d0[1],d0[0]]+d0[2:];ok('arrow moves up',day()==w);ok('focus stays on that arrow',A.evaluate('document.activeElement.dataset.a')==f'mv|day|{T}|{d0[1]}|-1')
  A.keyboard.press('Enter');settle(A);ok('arrow at the top does nothing',day()==w);h=A.locator('#dlg .hd').first.bounding_box();A.mouse.click(h['x']+20,h['y']+20);settle(A);ok('a tap on the handle changes nothing',day()==w and keys()==w)
  drag(A,0,2);A.keyboard.press('Escape');A.mouse.up();settle(A);ok('Escape while dragging cancels',day()==w and not A.evaluate("document.querySelector('#dlg').open"))
  
  A.clock.set_system_time('2027-01-13T10:00:00');A.reload();A.wait_for_selector('#daily');n=day();both=[i for i in n if i in w];ok('the next day uses the order',both==[i for i in w if i in n]);A.clock.set_system_time('2027-01-12T10:00:00');A.reload();A.wait_for_selector('#daily');A.wait_for_timeout(900);ok('kept after a reload',day()==w)
  for t in('One <b>x</b>','Two','Three'):A.fill('#exi',t);A.keyboard.press('Enter')
  settle(A);A.click(f'[data-a="ord|day|{T}"]');ok('text is shown as text',A.locator('#dlg .ord b').count()==0);drag(A,2,0,'extra');A.mouse.up();settle(A);ex=lambda:[x['t'] for x in DB['days/'+T]['data']['extra']];ok('to-dos of the day move too',ex()==['Three','One <b>x</b>','Two']);A.click(f'#dlg [data-a="mv|extra|{T}|0|1"]');settle(A);ok('also with arrows',ex()==['One <b>x</b>','Three','Two']);A.click('#dlg [data-a=edx]')
  # a new task goes to the end, the phone follows
  A.click(f'[data-a="edd|{T}"]');A.click('#dlg [data-a^="addd|"]');A.fill('#f-t','New one');A.select_option('#f-sc','1');A.click('#df .b');settle(A);A.click('#dlg [data-a=edx]');ok('a new task goes last',day()[:-1]==w)
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);ok('phone shows the same order',day(B)==day())
  # goals
  g0=(go(A,'goals'),cards())[1];top0=core()['tops'];A.click('[data-a="ord|goal"]');G=lambda:keys(k='goal');gl=G();ok('all goals listed, Top 3 first',gl[:3]==top0 and sorted(gl)==sorted(x['id'] for x in DB['plan/goals']['data']['items']));shot(A,'order-goals')
  drag(A,4,0,'goal');A.mouse.up();settle(A);w=[gl[4]]+gl[:4]+gl[5:];ok('goal dragged to first',G()==w and cards()[:len(w)]==w);ok('first three are the Top 3',core()['tops']==w[:3] and A.eval_on_selector_all('.vis.top [data-a^="vis|"]','l=>l.length')==3);ok('goals themselves are untouched',json.loads(plan())[0]==json.loads(p0)[0])
  A.click('#dlg [data-a=edx]');A.reload();A.wait_for_selector('.vis');A.wait_for_timeout(900);ok('goal order kept after a reload',cards()[:len(w)]==w)
  go(B,'goals');sync(B);ok('phone shows the same goals',cards(B)[:len(w)]==w);B.click('[data-a="ord|goal"]');B.wait_for_timeout(200);shot(B,'order-goals-ph');ok('fits a small phone',B.evaluate("document.documentElement.scrollWidth<=360&&document.querySelector('#dlg').scrollWidth<=document.querySelector('#dlg').clientWidth"))
  # a long drag scrolls the window
  h=B.locator('#dlg .hd').first.bounding_box();box=B.locator('#dlg').bounding_box();B.mouse.move(h['x']+20,h['y']+20);B.mouse.down();B.mouse.move(h['x']+20,box['y']+box['height']-90,steps=5);B.mouse.move(h['x']+20,box['y']+box['height']-12,steps=3);B.wait_for_timeout(2500);shot(B,'order-long-ph');B.mouse.up();settle(B);ok('a long drag scrolls to the end',cards(B)[:len(w)]==w[1:]+w[:1]);B.click('#dlg [data-a=edx]')
  # a real finger, which would scroll the page if the handle did not hold it
  B.click('[data-a="ord|goal"]');s=B.context.new_cdp_session(B);k0=keys(B,'goal');h=B.locator('#dlg .hd').nth(1).bounding_box();x,y=h['x']+20,h['y']+20;tp=lambda t,y:s.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]})
  s.send('Emulation.setTouchEmulationEnabled',{'enabled':True});tp('touchStart',y)
  for d in range(10,125,10):tp('touchMove',y+d);B.wait_for_timeout(16)
  tp('touchEnd',0);settle(B);k1=keys(B,'goal');ok('dragging with a finger works',k1!=k0 and k1.index(k0[1])>1 and [i for i in k1 if i!=k0[1]]==[i for i in k0 if i!=k0[1]]);s.send('Emulation.setTouchEmulationEnabled',{'enabled':False});B.click('#dlg [data-a=edx]')
  # two devices at once, then back to normal
  offB['v']=True;go(B,'overview');dB=day(B);B.click(f'[data-a="ord|day|{T}"]');B.click(f'#dlg [data-a="mv|day|{T}|{dB[0]}|1"]');B.wait_for_timeout(300);shot(B,'order-day-ph');B.click('#dlg [data-a=edx]');go(A,'overview');A.click(f'#daily .task[data-a="tog|{T}|{dB[2]}"]');settle(A);offB['v']=False
  for _ in range(5):
    sync(B);sync(A)
    if day()==day(B)==[dB[1],dB[0]]+dB[2:]:break
  ok('order made offline reaches the other device',day()==day(B)==[dB[1],dB[0]]+dB[2:]);ok('and the tick made meanwhile stays',DB['days/'+T]['data']['done'].get(dB[2])==1)
  A.click(f'[data-a="ord|day|{T}"]');A.click('#dlg [data-a="unord|day"]');settle(A);ok('sort by time brings back the old order',[i for i in day() if i in d0]==d0 and 'dord' not in core());A.click('#dlg [data-a=edx]')
  go(A,'goals');A.click('[data-a="ord|goal"]');A.click('#dlg [data-a="unord|goal"]');settle(A);ok('goals group by life area again','gord' not in core());A.click('#dlg [data-a=edx]')
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
