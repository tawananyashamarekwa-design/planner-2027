// Saves on the device first, then syncs to Supabase. Edits made on two devices are merged.
(() => {
const copy = o => o === undefined ? undefined : JSON.parse(JSON.stringify(o));
const same = (a, b) => canon(a) === canon(b);
const canon = v => JSON.stringify(v, (k, x) => x && typeof x == 'object' && !Array.isArray(x) ? Object.fromEntries(Object.entries(x).sort(([a], [b]) => a < b ? -1 : 1)) : x);
const isObj = v => v && typeof v == 'object' && !Array.isArray(v);

// Three-way merge: keeps what changed on either side. If both changed the same value, this device wins.
function merge(base, mine, theirs) {
  if (same(mine, theirs) || same(mine, base)) return copy(theirs);
  if (same(theirs, base)) return copy(mine);
  if (isObj(mine) && isObj(theirs)) {
    const b = isObj(base) ? base : {}, out = {};
    for (const k of new Set([...Object.keys(theirs), ...Object.keys(mine)])) {
      const v = merge(b[k], mine[k], theirs[k]);
      if (v !== undefined) out[k] = v;
    }
    return out;
  }
  if (Array.isArray(mine) && Array.isArray(theirs)) {
    const all = [...mine, ...theirs, ...(Array.isArray(base) ? base : [])];
    if (all.length && all.every(x => isObj(x) && x.id != null)) {
      const by = l => new Map((Array.isArray(l) ? l : []).map(x => [x.id, x])), b = by(base), m = by(mine), t = by(theirs), out = [];
      for (const id of new Set([...m.keys(), ...t.keys()])) {
        const v = merge(b.get(id), m.get(id), t.get(id));
        if (v !== undefined) out.push(v);
      }
      return out;
    }
    if (Array.isArray(base) && all.every(isObj) && base.length == mine.length && base.length == theirs.length)
      return mine.map((x, i) => merge(base[i], x, theirs[i]));
  }
  return copy(mine);
}

function createStore(sb, uid, tell) {
  const onStatus = (k, x) => { if (!closed) tell(k, x) };
  const K = 'planner:' + uid + ':', read = k => { try { return JSON.parse(localStorage.getItem(K + k)) || {} } catch { return {} } };
  const server = read('server'), pend = read('pend'); // server: path -> {d,v}; pend: path -> {d,b,v}
  const subs = {}; let timer, pushing = false, closed = false, channel, poll, delay = 2000;
  const keep = () => { try { localStorage.setItem(K + 'server', JSON.stringify(server)); localStorage.setItem(K + 'pend', JSON.stringify(pend)); return true } catch { return false } };
  const local = p => pend[p] ? pend[p].d : server[p]?.d;
  const emit = () => { for (const c in subs) {
    const docs = [...new Set([...Object.keys(server), ...Object.keys(pend)])].filter(p => p.startsWith(c + '/')).map(p => ({ id: p.slice(c.length + 1), data: () => copy(local(p)) }));
    subs[c]({ docs, metadata: { fromCache: false } });
  } };
  const take = r => { if (!server[r.path] || r.version >= server[r.path].v) server[r.path] = { d: r.data, v: r.version } };
  const fail = e => { if (e) throw e };

  // Vision board photos (plan/pic-*) are large, so the page fetches those itself, only when they are looked at.
  async function pull() {
    const size = 1000; let before = canon(server);
    for (let from = 0; ; from += size) {
      const { data, error } = await sb.from('docs').select('path,data,version').not('path', 'like', 'plan/pic-%').order('path').range(from, from + size - 1);
      fail(error); if (closed) return;
      if (!from && !data.length && Object.keys(server).length) await checkCode(); // Everything gone at once: more likely a missing code than an empty account.
      data.forEach(take);
      if (data.length < size) break;
    }
    if (canon(server) != before) { rebase(); keep(); emit() }
  }
  // Bring waiting edits up to date with what the server now has.
  function rebase() { for (const p in pend) { const s = server[p], w = pend[p]; if (s && s.v != w.v) { w.d = merge(w.b, w.d, s.d); w.b = copy(s.d); w.v = s.v } } }

  async function checkCode() {
    const { data, error } = await sb.auth.getUser(); fail(error);
    if (data.user.factors?.some(f => f.status == 'verified') && (await sb.auth.mfa.getAuthenticatorAssuranceLevel()).data?.currentLevel != 'aal2') { onStatus('code', data.user); throw { code: 'aal' } }
  }
  async function pushOne(p) {
    const w = pend[p], sent = copy(w.d), row = { path: p, data: sent, version: w.v + 1 };
    let ok;
    if (w.v) { const { data, error } = await sb.from('docs').update({ data: sent, version: w.v + 1 }).eq('path', p).eq('version', w.v).select('version'); fail(error); ok = data.length == 1 }
    else { const { error } = await sb.from('docs').insert({ ...row, user_id: uid }); if (error && error.code != '23505') throw error; ok = !error }
    if (!ok) { // Another device saved first: fetch, merge, and go round again.
      const { data, error } = await sb.from('docs').select('path,data,version').eq('path', p).maybeSingle(); fail(error);
      if (data) { take(data) } else {
        // An account with a second login step shows no rows until the code is given. That is not a deleted row.
        await checkCode();
        delete server[p]; w.v = 0; w.b = undefined }
      rebase(); keep(); emit(); return;
    }
    server[p] = { d: sent, v: row.version };
    if (same(pend[p].d, sent)) delete pend[p]; else { pend[p].b = copy(sent); pend[p].v = row.version }
    keep();
  }
  async function push() {
    if (pushing || closed) return; pushing = true;
    try { let n = 0; while (Object.keys(pend).length && !closed && n++ < 200) await pushOne(Object.keys(pend)[0]); delay = 2000; onStatus('') }
    catch (e) { if (e?.code == '42501') await checkCode().catch(() => {}); onStatus(e?.status == 401 || e?.code == 'PGRST301' || e?.code == '42501' ? 'auth' : 'offline'); if (!closed) again(delay = Math.min(delay * 2, 60000)) }
    pushing = false;
  }
  const again = ms => { clearTimeout(timer); timer = setTimeout(push, ms) };
  async function sync() { if (closed) return; try { await pull(); onStatus(''); await push() } catch { onStatus('offline') } }
  const lost = () => onStatus('offline');
  const wake = () => { if (!document.hidden) sync(); else push() };

  return {
    collection: c => ({ onSnapshot: cb => { subs[c] = cb } }),
    set(p, d) {
      const s = server[p];
      if (pend[p]) pend[p].d = copy(d); else { if (s && same(s.d, d)) return; pend[p] = { d: copy(d), b: copy(s?.d), v: s?.v || 0 } }
      if (!keep()) onStatus('full'); again(700);
    },
    async start() { // Newest data first; fall back to this device's copy when offline.
      let online = navigator.onLine !== false; const had = Object.keys(server).length > 0;
      if (had) emit(); // Show this device's copy at once, then refresh it.
      if (!online) onStatus('offline');
      await Promise.race([pull(), new Promise((_, r) => setTimeout(() => r(new Error('slow')), 8000))]).catch(() => { online = false });
      if (closed) return false;
      emit(); onStatus(online ? '' : 'offline'); if (online) push();
      addEventListener('visibilitychange', wake); addEventListener('online', sync); addEventListener('offline', lost);
      poll = setInterval(() => { if (!document.hidden) sync() }, 60000);
      let t; channel = sb.channel('docs-' + uid).on('postgres_changes', { event: '*', schema: 'public', table: 'docs', filter: 'user_id=eq.' + uid }, m => { if (!m.new?.path?.startsWith('plan/pic-') && m.new?.version > (server[m.new.path]?.v || 0)) { clearTimeout(t); t = setTimeout(sync, 250) } }).subscribe();
      return online || Object.keys(server).length > 0;
    },
    waiting: () => Object.keys(pend).length, push, sync,
    all: () => Object.fromEntries([...new Set([...Object.keys(server), ...Object.keys(pend)])].map(p => [p, copy(local(p))])),
    stop(forget) { closed = true; clearTimeout(timer); clearInterval(poll); removeEventListener('visibilitychange', wake); removeEventListener('online', sync); removeEventListener('offline', lost); if (channel) sb.removeChannel(channel); if (forget) { localStorage.removeItem(K + 'server'); localStorage.removeItem(K + 'pend') } }
  };
}
window.PlannerStore = { createStore, merge };
})();
