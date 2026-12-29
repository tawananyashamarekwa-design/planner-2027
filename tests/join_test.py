# Making an account with an invite link. Run: python tests/join_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,off=dev(b,360,'dark');B,_=dev(b,1100,'light')
  shot=lambda g,n:len(sys.argv)>2 and g.screenshot(path=f'{sys.argv[2]}/{n}.png',full_page=True);msg=lambda:A.inner_text('#m [role=alert]')
  def fill(em='pat@friend.co',a='longenough-1234',c=None,code=None):
    A.fill('#je',em);A.fill('#jp',a);A.fill('#jq',c or a)
    if code is not None:A.fill('#jc',code)
    A.click('#jf .b');A.wait_for_timeout(900)
  A.goto(L);A.wait_for_selector('#lf');shot(A,'join-login');A.click('[data-a=join]');ok('sign-in page leads to sign-up',A.locator('#jf').count()==1 and A.input_value('#jc')=='');shot(A,'join-empty');ok('fits a small phone',A.evaluate('document.documentElement.scrollWidth')<=360)
  A.click('[data-a=login]');ok('and back',A.locator('#lf').count()==1);A.click('[data-a=join]')
  fill(code='wrongcode');ok('wrong code refused','does not work' in msg() and not DBF);ok('email and code are kept',A.input_value('#je')=='pat@friend.co' and A.input_value('#jc')=='wrongcode')
  n=len(SIGN);A.fill('#jp','short');A.fill('#jq','short');A.click('#jf .b');A.wait_for_timeout(300);ok('short password not sent',len(SIGN)==n);fill(c='longenough-9999');ok('different passwords not sent','different' in msg() and len(SIGN)==n)
  fill('me@x.co',code='goodcode1234');ok('known email is told to sign in','already has an account' in msg());CLOSED.append(1);fill();ok('closed sign-ups are explained','closed' in msg());CLOSED.clear()
  off['v']=True;fill();ok('no internet is explained','Could not create it' in msg());off['v']=False
  A.goto(L+'?x');A.goto(L+'#join=goodcode1234');A.wait_for_selector('#jf');ok('link opens sign-up with the code',A.input_value('#jc')=='goodcode1234');shot(A,'join-link')
  fill();ok('new account gets the start screen','Start your planner' in A.inner_text('#m'));ok('code leaves the address bar','join' not in A.url);ok('password and code sent once',SIGN[-1]['password']=='longenough-1234' and SIGN[-1]['data']=={'invite':'goodcode1234'})
  A.fill('#s-name','Pat');A.fill('#s-goal','Run');A.fill('#s-act','Run, 20 min');A.click('#sf .b');A.wait_for_selector('#daily');[A.wait_for_timeout(500) for _ in range(20) if len(DBF)<6];ok('their planner is saved to their account',len(DBF)==6 and not DB)
  A.goto(L+'?x');A.goto(L+'#join=goodcode1234');A.wait_for_timeout(1500);ok('the link does not sign anyone out',"Pat's 2027" in A.inner_text('#m'))
  B.goto(L+'#join=<img src=x>');B.wait_for_timeout(900);ok('a broken link shows sign-in',B.locator('#lf').count()==1 and B.locator('#m img').count()==0)
  B.evaluate("location.hash='join=goodcode1234'");B.wait_for_timeout(300);ok('link pasted into an open tab works',B.locator('#jf').count()==1 and B.input_value('#jc')=='goodcode1234')
  B.fill('#jc','https://example.test/x/#join=goodcode1234');B.fill('#je','pat@friend.co');B.fill('#jp','longenough-1234');B.fill('#jq','longenough-1234');B.click('#jf .b');B.wait_for_timeout(900);ok('pasting the whole link works too',SIGN[-1]['data']['invite']=='goodcode1234')
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
