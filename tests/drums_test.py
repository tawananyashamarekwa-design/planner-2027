# Switching the instrument goal between piano scales and drum rudiments. Run: python tests/drums_test.py PLAN [SCREENSHOT_FOLDER]
from harness import *
with sync_playwright() as p:
  b=p.chromium.launch();A,_=dev(b,1100,'dark');B,_=dev(b,375,'dark');settle=lambda g:g.wait_for_timeout(1300)
  shot=lambda g,s,n:len(sys.argv)>2 and g.locator(s).first.screenshot(path=f'{sys.argv[2]}/{n}.png')
  A.goto(L);A.wait_for_selector('#lf');signin(A);A.set_input_files('#pf',PLAN);A.wait_for_timeout(1500)
  G=lambda:[g for g in DB['plan/goals']['data']['items'] if g['type'] in('keys','drums')][0];i=G()['id'];go(A,'goals')
  op=lambda g:g.click(f'[data-a="vis|{i}"]');cl=lambda g:g.click('#dlg [data-a=x]');op(A);A.click(f'[data-a="step|{i}|0"]');settle(A);was=[x['done'] for x in G()['items']];ok('a scale is ticked',any(was))
  def swap(k,t):A.click(f'[data-a="edg|{i}"]');A.select_option('#f-kit',k);A.fill('#f-t',t);A.click('#df .b');settle(A)
  swap('drums','Learn 12 drum rudiments');g=G();ok('goal keeps its id',g['id']==i and g['type']=='drums');ok('12 rudiments, none done',len(g['items'])==12 and not any(x['done'] for x in g['items']));ok('shown with sticking','RLRR LRLL' in A.inner_text('.rud'))
  A.click(f'[data-a="step|{i}|3"]');settle(A);A.click(f'[data-a="step|{i}|1"]');settle(A);A.click(f'[data-a="step|{i}|1"]');settle(A);ok('ticks do not affect each other',[k for k,x in enumerate(G()['items']) if x['done']]==[3]);ok('count and next','1 of 12' in A.inner_text('#dlg') and 'Next: Single stroke roll' in A.inner_text('#dlg'));shot(A,'#dlg','drums');cl(A)
  B.goto(L);B.wait_for_selector('#lf');signin(B);settle(B);go(B,'goals')
  op(B)
  ok('phone shows it',B.locator('.rud [aria-pressed=true]').count()==1);ok('fits phone',B.evaluate('document.documentElement.scrollWidth')<=375);shot(B,'#dlg','drums-ph')
  go(A,'vision');settle(A);ok('goal picture is drums',A.locator(f'.vt[data-a="vis|{i}"] svg').count()==1);shot(A,f'[data-a="vis|{i}"]','drums-art');op(A)
  swap('keys','Scales');ok('piano progress comes back',[x['done'] for x in G()['items']]==was);swap('drums','Drums');ok('drum progress comes back',[k for k,x in enumerate(G()['items']) if x['done']]==[3])
  cl(A);A.click('[data-a=addg]');A.fill('#f-t','New drums');A.select_option('#f-kit','drums');A.click('#df .b');settle(A);g=DB['plan/goals']['data']['items'][-1];ok('can add a new drums goal',g['type']=='drums' and g['t']=='New drums' and len(g['items'])==12 and 'target' not in g)
  A.click('[data-a=addg]');A.fill('#f-t','Runs');A.fill('#f-target','7');A.click('#df .b');settle(A);g=DB['plan/goals']['data']['items'][-1];ok('counted goals still work',g['type']=='num' and g['target']==7 and g['cur']==0)
  op(A);A.click(f'[data-a="edg|{i}"]');ok('delete button says Delete',A.inner_text('#dlg [data-a=del]')=='Delete');cl(A);cl(A);bad=[]
  for v in ['overview','goals','planner','progress','reflect']:
    go(A,v);A.wait_for_timeout(150);bad+=[v] if '${' in A.inner_text('body') else []
  ok('no code shows on any page',not bad)
  print('errors',errs);b.close()
sys.exit(1 if BAD or errs else 0)
