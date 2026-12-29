// Runs the built APK on a virtual phone (GitHub Actions): start, widget data, a widget tick and a real reminder.
import { execFileSync, spawnSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
const PKG = 'com.demel.planner2027', wait = ms => new Promise(r => setTimeout(r, ms));
const adb = (...a) => execFileSync('adb', a, { encoding: 'utf8', maxBuffer: 5e7 });
const sh = c => spawnSync('adb', ['shell', c], { encoding: 'utf8', maxBuffer: 5e7 }).stdout || '';
let bad = 0; const ok = (n, c, more = '') => { console.log(c ? 'PASS' : 'FAIL', n, c ? '' : more); if (!c) bad++ };

adb('install', '-r', process.argv[2]);
sh(`pm grant ${PKG} android.permission.POST_NOTIFICATIONS`);
adb('logcat', '-c');
sh(`am start -W -n ${PKG}/.MainActivity`);
let page, pid;
for (let i = 0; i < 40 && !page; i++) {
  await wait(1500); pid = sh(`pidof ${PKG}`).trim(); if (!pid) continue;
  try { adb('forward', 'tcp:9222', `localabstract:webview_devtools_remote_${pid}`); page = (await (await fetch('http://127.0.0.1:9222/json')).json()).find(p => p.type == 'page') } catch {}
}
ok('app starts', !!pid); ok('page is reachable', !!page);
if (page) {
  const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j });
  let id = 0; const js = expression => new Promise((r, j) => {
    const n = ++id, t = setTimeout(() => j(new Error('no answer: ' + expression.slice(0, 80))), 20000);
    ws.addEventListener('message', function f(e) { const m = JSON.parse(e.data); if (m.id != n) return; ws.removeEventListener('message', f); clearTimeout(t); m.result?.exceptionDetails ? j(new Error(JSON.stringify(m.result.exceptionDetails))) : r(m.result?.result?.value) });
    ws.send(JSON.stringify({ id: n, method: 'Runtime.evaluate', params: { expression, awaitPromise: true, returnByValue: true } }));
  });
  try {
    for (let i = 0; i < 20 && !(await js(`!!document.querySelector('#lf')`)); i++) await wait(1000);
    ok('sign-in page shows', await js(`!!document.querySelector('#lf')`));
    ok('add-ons are connected', (await js(`['App','LocalNotifications','Planner'].filter(p=>Capacitor.Plugins[p]).length`)) == 3);
    const day = sh('date +%Y-%m-%d').trim(), list = JSON.stringify({ days: { [day]: [{ i: 'a1', t: 'First', s: '09:00' }, { i: 'a2', t: 'Second', s: '' }] } });
    await js(`Capacitor.Plugins.Planner.setWidget({json:${JSON.stringify(list)}})`);
    ok('widget is offered', sh('dumpsys appwidget').includes('NextWidget'));
    sh(`am broadcast -n ${PKG}/.NextWidget -a ${PKG}.WIDGET_SKIP`);
    sh(`am broadcast -n ${PKG}/.NextWidget -a ${PKG}.WIDGET_DONE --es d ${day} --es i a1`); await wait(2000);
    const t = await js(`Capacitor.Plugins.Planner.takeTicks().then(r=>r.json)`); ok('widget tick reaches the app', t == JSON.stringify([{ d: day, i: 'a1' }]), t);
    ok('ticks are handed over once', (await js(`Capacitor.Plugins.Planner.takeTicks().then(r=>r.json)`)) == '[]');
    const P = 'Capacitor.Plugins.Planner'; sh(`appops set ${PKG} GET_USAGE_STATS ignore`);
    ok('screen time is off by default', (await js(`${P}.usageAllowed().then(r=>r.ok)`)) === false && (await js(`${P}.getUsage({days:8}).then(()=>'read',()=>'refused')`)) == 'refused');
    await js(`${P}.openUsage().then(()=>1)`); await wait(4000); const top = sh('dumpsys activity activities | grep -iE "ResumedActivity"'); ok('Usage access settings open', /settings/i.test(top), top);
    sh(`appops set ${PKG} GET_USAGE_STATS allow`); sh('am start -W -a android.settings.SETTINGS'); await wait(12000); sh(`am start -W -n ${PKG}/.MainActivity`); await wait(3000);
    const u = JSON.parse(await js(`${P}.getUsage({days:8}).then(r=>r.json)`)), us = u.days[day] || {}, sec = us['com.android.settings'] || 0;
    ok('screen time is measured', (await js(`${P}.usageAllowed().then(r=>r.ok)`)) === true && sec >= 10 && sec <= 60 && us[PKG] > 0, JSON.stringify(u)); console.log('settings', sec, 's, names', JSON.stringify(u.names));
    // A limit a few seconds above what was just used: quiet at first, then a notification while Settings is open.
    const lim = s => js(`${P}.setLimits({json:${JSON.stringify(JSON.stringify([{ n: 'Limit test', s, a: ['com.android.settings'] }]))}}).then(()=>1)`), seen = () => sh('dumpsys notification --noredact').includes('Limit test: limit reached');
    await lim(sec + 8); await wait(2000); ok('quiet below the limit', !seen());
    sh('am start -W -a android.settings.SETTINGS'); let hit = false; const t1 = Date.now(); while (Date.now() - t1 < 60000 && !hit) { await wait(2000); hit = seen() }
    ok('told when an app passes its limit', hit, sh('dumpsys alarm | grep -A3 LimitCheck').slice(0, 600)); console.log('limit notice after', Math.round((Date.now() - t1) / 1000), 's');
    sh(`am start -W -n ${PKG}/.MainActivity`); await wait(2000); await js(`${P}.setLimits({json:'[]'}).then(()=>1)`); ok('watching stops when limits are off', !/LIMIT_CHECK/.test(sh('dumpsys alarm').split('Alarm Stats')[0].split('\n').filter(l => /^\s*(RTC|ELAPSED)/.test(l)).join('\n')));
    ok('exact reminders allowed', (await js(`Capacitor.Plugins.LocalNotifications.checkExactNotificationSetting().then(r=>r.exact_alarm)`)) == 'granted');
    await js(`Capacitor.Plugins.LocalNotifications.schedule({notifications:[{id:77,title:'Phone test',body:'On time',channelId:'tasks',schedule:{at:new Date(Date.now()+15000).toISOString(),allowWhileIdle:true},extra:{k:'pm'},actionTypeId:'task'}]}).then(()=>1)`);
    ok('reminder is waiting', (await js(`Capacitor.Plugins.LocalNotifications.getPending().then(r=>r.notifications.length)`)) == 1);
    sh('input keyevent KEYCODE_HOME'); sh('input keyevent KEYCODE_SLEEP');
    let shown = ''; const t0 = Date.now(); while (Date.now() - t0 < 40000 && !shown.includes('Phone test')) { await wait(1000); shown = sh('dumpsys notification --noredact') }
    ok('reminder arrives with the screen off', shown.includes('Phone test')); console.log('arrived after', Math.round((Date.now() - t0) / 1000), 's');
    ok('it has Done and Snooze', shown.includes('"Done"') && shown.includes('"In 10 min"'), shown.split('\n').filter(l => /action/i.test(l)).slice(0, 8).join('\n'));
  } catch (e) { ok('no error during the test', false, e.message) }
  ws.close();
  // App lock: with a phone PIN set, a fresh start shows nothing until the PIN is typed.
  sh('input keyevent KEYCODE_WAKEUP'); sh('wm dismiss-keyguard'); await wait(1500); sh('locksettings set-pin 1234'); await wait(1000);
  const seen = () => { for (let i = 0; i < 5; i++) { sh('rm -f /sdcard/u.xml; uiautomator dump /sdcard/u.xml'); const x = sh('cat /sdcard/u.xml'); if (x.includes('<node')) return x } return '' }, top = () => sh('dumpsys activity activities | grep -iE "ResumedActivity"'), front = async re => { for (let i = 0; i < 20; i++) { if (re.test(top())) return true; await wait(1000) } return false }, planner = /planner2027\/\.MainActivity/, pin = async () => { await wait(2500); sh('input text 1234'); await wait(500); sh('input keyevent KEYCODE_ENTER') };
  sh(`am force-stop ${PKG}`); sh(`am start -n ${PKG}/.MainActivity`); await wait(4000);
  ok('asks for the phone PIN at start', await front(/ConfirmDevice|ConfirmLock|Credential|Biometric/i) || /BiometricPrompt|AuthBiometric|auth_container/i.test(sh('dumpsys window windows') + seen()), top());
  sh('input keyevent KEYCODE_BACK'); await wait(2500); if (!planner.test(top())) { sh('input keyevent KEYCODE_BACK'); await wait(2000) }
  let u = seen(); ok('stays locked without the PIN', planner.test(top()) && /Your planner is locked/.test(u) && !/text="(Sign in|Email|2027 Planner)"/.test(u), top() + u.slice(0, 1500));
  const b = u.match(/text="Unlock"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/i); if (b) sh(`input tap ${(+b[1] + +b[3]) / 2} ${(+b[2] + +b[4]) / 2}`);
  await pin(); await wait(3000); u = seen(); ok('opens with the PIN', !!b && planner.test(top()) && !!u && !/Your planner is locked/.test(u), top() + u.slice(0, 1500));
  sh('input keyevent KEYCODE_HOME'); await wait(3000); sh(`am start -n ${PKG}/.MainActivity`); await wait(3000); u = seen(); ok('a quick return does not ask again', planner.test(top()) && !!u && !/Your planner is locked/.test(u), top());
  // Five times, as Android does not always bring an app back the same way.
  let again = true, slow = 0;
  for (let n = 1; n <= 5; n++) {
    sh('input keyevent KEYCODE_HOME'); await wait(64000); sh(`am start -n ${PKG}/.MainActivity`);
    let asked = false; const t2 = Date.now(); while (!asked && Date.now() - t2 < 15000) { await wait(1000); asked = /BiometricPrompt|AuthBiometric|ConfirmDevice|ConfirmLock/i.test(top() + sh('dumpsys window windows')) }
    slow = Math.max(slow, Math.round((Date.now() - t2) / 1000)); if (!asked) { again = false; console.log('round', n, 'did not ask'); break }
    if (n < 5) { await pin(); await wait(3000); u = seen(); if (/Your planner is locked/.test(u)) { again = false; console.log('round', n, 'did not open with the PIN'); break } }
  }
  console.log(sh('logcat -d -s PlannerLock:I')); ok('asks again after a minute away, five times', again, top()); console.log('asked after', slow, 's');
  // Close the PIN question first: while it is up, only the question can be read from the screen.
  u = seen(); for (let i = 0; i < 6 && !u.includes(`package="${PKG}"`); i++) { sh('input keyevent KEYCODE_BACK'); await wait(2500); u = seen() }
  ok('and shows nothing until then', planner.test(top()) && /Your planner is locked/.test(u) && !/text="(Sign in|Email|2027 Planner)"/.test(u), top() + u.slice(0, 1500));
  sh('input keyevent KEYCODE_BACK'); sh('locksettings clear --old 1234');
}
const log = adb('logcat', '-d'); writeFileSync('phone-log.txt', log);
// Android's own screen reader (uiautomator, used by seen()) can crash by itself. Leave out that process only.
const lines = log.split('\n'), pidOf = l => l.trim().split(/\s+/)[2], tool = new Set(lines.filter(l => /FATAL EXCEPTION: UiAutomation\s*$/.test(l)).map(pidOf));
const crash = lines.filter(l => (/FATAL EXCEPTION|AndroidRuntime.*(Error|Exception)/.test(l) && !tool.has(pidOf(l))) || (l.includes(PKG) && /ANR in |>>> .* <<</.test(l))); ok('no crash', !crash.length, crash.slice(0, 10).join('\n'));
process.exit(bad ? 1 : 0);
