# Payout goal card, braces and trading artwork. Run: python tests/art_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,_=dev(b,375,'dark');settle=lambda g:g.wait_for_timeout(1300)
  shot=lambda g,s,n:len(sys.argv)>2 and g.locator(s).first.screenshot(path=f'{sys.argv[2]}/{n}.png')
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500)
  go(A,'goals');c=lambda g:g.inner_text('.pay');T=[g for g in DB['plan/goals']['data']['items'] if g['id']=='money'][0]['target']
  ok('name comes from the title',TITLE.split("'s")[0] in c(A));ok('amount starts as the money goal',f'${T:,.0f}' in c(A));ok('says it is a goal','My payout goal' in c(A) and 'Goal 2027' in c(A))
  A.click('[data-a=pay]');A.fill('#f-name','Test <b>Person</b> Longsurname');A.fill('#f-amt','4321');A.click('#df .b');settle(A)
  ok('saved with the plan',DB['plan/core']['data']['pay']=={'name':'Test <b>Person</b> Longsurname','amt':4321});ok('shown safely','Test <b>Person</b> Longsurname' in c(A) and '$4,321' in c(A));shot(A,'.pay','pay')
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);go(B,'goals');ok('phone shows it','$4,321' in c(B));shot(B,'.pay','pay-ph');ok('fits phone',B.evaluate('document.documentElement.scrollWidth')<=375)
  g=[x for x in DB['plan/goals']['data']['items'] if x['type']=='teeth'][0];DB['plan/income']['data']['items'].append({'id':'t1','d':'2027-01-10','amt':g['target']*.4,'to':'braces','n':''});DB['plan/income']['version']+=1
  sync(A);go(A,'goals');A.click(f'[data-a="vis|{g["id"]}"]');n='#dlg '+'svg[aria-label="4 of 10 brackets paid for"]';ok('brackets light up as they are paid',A.locator(n).count()==1);shot(A,'#dlg','teeth');A.click('#dlg [data-a=x]')
  sync(B);go(B,'goals');ok('goals fit phone',B.evaluate('document.documentElement.scrollWidth')<=375)
  # vision board: every goal has a picture, photos are private rows, reach the other device, and leave plan data alone
  import base64;PNG={'name':'a.png','mimeType':'image/png','buffer':base64.b64decode(A.evaluate("(()=>{const c=document.createElement('canvas');c.width=2400;c.height=1600;const x=c.getContext('2d');x.fillStyle='#2a6';x.fillRect(0,0,2400,1600);return c.toDataURL().split(',')[1]})()"))}
  def photo(g,sel):
    with g.expect_file_chooser() as f:g.click(sel)
    f.value.set_files(PNG);g.wait_for_timeout(1800)
  go(A,'vision');settle(A);n=len(DB['plan/goals']['data']['items']);ok('a tile for every goal',A.locator('.vt').count()==n and A.locator('.vt .vp svg, .vt .pay svg').count()==n);shot(A,'main','vision')
  A.click('.vt[data-a="vis|elo"]');ok('tap shows the goal','chess' in A.inner_text('#dlg'));photo(A,'[data-a="vpic|elo"]');r=DB.get('plan/pic-elo');ok('photo saved, made smaller',r and r['data']['img'].startswith('data:image/jpeg') and len(r['data']['img'])<260000);ok('photo shown',A.locator('.vt[data-a="vis|elo"] img').evaluate('e=>e.naturalWidth')==1000)
  A.click('[data-a=addv]');A.fill('#f-cap','My <i>car</i>');photo(A,'#df .b');ok('own picture with words','My <i>car</i>' in A.inner_text('.vis >> nth=1'))
  go(B,'overview');go(B,'vision');settle(B);ok('phone gets both',B.locator('.vt img').count()==2);ok('not mixed into plan data',B.evaluate("Object.keys(localStorage).every(k=>!localStorage[k].includes('data:image'))"));shot(B,'main','vision-ph');ok('payout card is not cut off',B.locator('.vt .pay').evaluate('e=>e.scrollHeight<=e.clientHeight+1'));ok('vision fits phone',B.evaluate('document.documentElement.scrollWidth')<=375)
  B.click('.vt[data-a="vis|elo"]');B.click('[data-a="vrm|elo"]');settle(B);ok('removing brings the drawing back','plan/pic-elo' not in DB and B.locator('[data-a="vis|elo"] svg').count()==1);go(A,'today');go(A,'vision');settle(A);ok('PC follows',A.locator('.vt img').count()==1)
  B.click('#ac');B.click('[data-a=out]');settle(B);ok('sign out clears photos on the device',B.evaluate("new Promise(r=>{const q=indexedDB.open('planner-pics',1);q.onsuccess=()=>{const g=q.result.transaction('p').objectStore('p').count();g.onsuccess=()=>r(g.result)}})")==0 and len([k for k in DB if 'pic-' in k])==1)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
