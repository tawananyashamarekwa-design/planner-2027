# Second login step and PC lock. Run: python tests/lock_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,ao=dev(b,1100,'light');B,bo=dev(b,375,'dark');settle=lambda g,t=1300:g.wait_for_timeout(t);DAY='days/2027-01-12'
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png')
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);settle(A,1500);B.goto(L);B.wait_for_selector('#lf');signin(B);ok('no code needed while it is off',TITLE in B.inner_text('#m'))
  A.click('#ac');A.click('[data-a=mfa]');settle(A,300);ok('explains itself','authenticator app' in A.inner_text('#dlg'));A.click('[data-a=mfaon]');settle(A,500)
  ok('shows a picture to scan',A.locator('#dlg img').evaluate('e=>e.complete&&e.naturalWidth>0') and 'FAKESECRET' in A.inner_text('#dlg'));shot(A,'mfa-on')
  A.fill('#mc','000000');A.click('#mn .b');settle(A,400);ok('wrong code does not turn it on','did not work' in A.inner_text('#mm') and MFA[0]['status']=='unverified')
  A.fill('#mc','123 456');A.click('#mn .b');settle(A);ok('right code turns it on',MFA[0]['status']=='verified' and 'is on' in A.inner_text('#toast'))
  go(A,'overview');A.locator('#daily .task').first.click();settle(A);ok('this device keeps syncing',len(DB[DAY]['data']['done'])==1)
  sync(B);ok('a device that only looks is asked too',B.locator('#cf').count()==1);MFA[0]['status']='x';B.click('[data-a=uncode]');settle(B,300);signin(B);MFA[0]['status']='verified'
  # the other device was open with only a password: nothing may be lost or overwritten
  before=json.dumps(DB,sort_keys=True);go(B,'overview');B.locator('#daily .task').nth(1).click();settle(B,2500);ok('other device is asked for the code',B.locator('#cf').count()==1);ok('it changed nothing on the server',json.dumps(DB,sort_keys=True)==before);shot(B,'mfa-code')
  B.reload();settle(B,1800);ok('still asked after a restart',B.locator('#cf').count()==1)
  B.fill('#cd','111111');B.click('#cf .b');settle(B,500);ok('wrong code refused',B.locator('#cf').count()==1 and 'did not work' in B.inner_text('#m'))
  B.fill('#cd','123456');B.click('#cf .b');settle(B,2500);sync(B);ok('right code opens the planner',TITLE in B.inner_text('#m'));ok('waiting tick is kept and merged',len(DB[DAY]['data']['done'])==2)
  B.reload();settle(B,1800);ok('not asked again on this device',B.locator('#cf').count()==0 and TITLE in B.inner_text('#m'))
  B.click('#ac');B.click('[data-a=out]');settle(B,600);signin(B);settle(B,400);ok('new sign-in needs password and code',B.locator('#cf').count()==1 and 'Load your plan' not in B.inner_text('#m'));B.click('[data-a=uncode]');settle(B,400);ok('can go back',B.locator('#lf').count()==1)
  A.click('#ac');A.click('[data-a=mfa]');settle(A,300);A.fill('#mc','999999');A.click('#mo .g');settle(A,400);ok('turning off needs a code',len(MFA)==1);A.fill('#mc','123456');A.click('#mo .g');settle(A);ok('can be turned off',MFA==[] and 'is off' in A.inner_text('#toast'))
  signin(B);settle(B);ok('then a password is enough',TITLE in B.inner_text('#m'))
  # PC lock
  A.click('#ac');A.click('[data-a=pc]');A.click('[data-a="pcset|30"]');ok('time can be chosen',A.locator('[data-a="pcset|30"]').get_attribute('aria-pressed')=='true');A.click('#dlg [data-a=x]')
  look=lambda g:g.evaluate("document.dispatchEvent(new Event('visibilitychange'))");at=lambda t:A.clock.set_system_time('2027-01-12T'+t)
  at('10:20:00');look(A);ok('open while in use',A.locator('#daily').count()==1);at('10:55:00');look(A);settle(A,300);ok('locks after a while away',A.locator('#pl').count()==1 and A.locator('#daily,#tabs a,.task').count()==0 and TITLE not in A.inner_text('body'));shot(A,'pc-lock')
  go(A,'goals');ok('other pages stay locked',A.locator('#pl').count()==1 and A.locator('.vt').count()==0);sync(A);ok('syncing does not open it',A.locator('#pl').count()==1)
  A.reload();settle(A,1500);ok('restart does not open it',A.locator('#pl').count()==1 and TITLE not in A.inner_text('body'))
  A.fill('#pp','bad');A.click('#pl .b');settle(A,600);ok('wrong password refused','Wrong password' in A.inner_text('#m'));ao['v']=True;A.fill('#pp','good');A.click('#pl .b');settle(A,1500);ok('offline says why','needs internet' in A.inner_text('#m'));ao['v']=False
  A.fill('#pp','good');A.click('#pl .b');settle(A,2500);go(A,'overview');ok('password opens it',A.locator('#daily .task').count()>0 and A.locator('#pl').count()==0)
  A.click('#daily [data-a="go|focus"]');A.locator('[data-a^=start]').first.click();A.evaluate("()=>{const t=JSON.parse(localStorage.timer);t.end=Date.now()+9e6;localStorage.timer=JSON.stringify(t)}");A.reload();settle(A,1500);at('11:50:00');look(A);settle(A,300);ok('a running timer keeps it open',A.locator('#pl').count()==0)
  A.evaluate("()=>{localStorage.pclock='0'}");at('18:00:00');look(A);settle(A,300);ok('off means off',A.locator('#pl').count()==0)
  for g in(A,B):ok('fits',g.evaluate('document.documentElement.scrollWidth<=innerWidth'))
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
