// Runs setup.sql in a real Postgres and checks that people cannot reach each other's rows.
// Run: npm i --no-save @electric-sql/pglite && node tests/rls_test.mjs [PATH_TO_PGLITE]
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const { PGlite } = await import(process.argv[2] ? pathToFileURL(process.argv[2]).href : '@electric-sql/pglite');
const db = new PGlite(), A = '00000000-0000-0000-0000-00000000000a', B = '00000000-0000-0000-0000-00000000000b';
let bad = 0; const ok = (n, c, x = '') => { console.log(c ? 'PASS' : 'FAIL', n, c ? '' : x); if (!c) bad++ };
// The parts of Supabase that setup.sql relies on.
await db.exec(`create role anon; create role authenticated; create schema auth; grant usage on schema auth, public to anon, authenticated;
create role supabase_auth_admin; grant usage on schema auth to supabase_auth_admin; create table auth.users (id uuid primary key, raw_user_meta_data jsonb); grant select, insert, update on auth.users to supabase_auth_admin; create table auth.mfa_factors (user_id uuid, status text);
create function auth.jwt() returns jsonb language sql stable as $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
create function auth.uid() returns uuid language sql stable as $$ select (auth.jwt() ->> 'sub')::uuid $$;
insert into auth.users values ('${A}'), ('${B}'); create publication supabase_realtime;`);
const sql = readFileSync(new URL('../supabase/setup.sql', import.meta.url), 'utf8'); await db.exec(sql); await db.exec(sql); ok('setup runs, and again', true);
const as = (id, q, aal = 'aal1', role = 'authenticated') => db.transaction(async t => { await t.query(`select set_config('request.jwt.claims', $1, true)`, [JSON.stringify(id ? { sub: id, aal, role } : {})]); await t.exec(`set local role ${role}`); return t.query(q) });
const no = async f => { try { const r = await f(); return (r.affectedRows || 0) == 0 && !r.rows.length } catch { return true } };
const put = (p, u = '') => `insert into docs (${u ? 'user_id,' : ''}path, data) values (${u ? `'${u}',` : ''}'${p}', '{"a":1}')`;
await as(A, put('plan/goals')); await as(B, put('plan/goals')); await as(B, put('days/2027-01-05'));
ok('each person reads only their own', (await as(A, 'select * from docs')).rows.length == 1 && (await as(B, 'select * from docs')).rows.length == 2);
ok('asking for someone by id gives nothing', await no(() => as(A, `select * from docs where user_id = '${B}'`)));
ok('cannot change theirs', await no(() => as(A, `update docs set data = '{}' where user_id = '${B}'`)));
ok('cannot delete theirs', await no(() => as(A, `delete from docs where user_id = '${B}'`)));
ok('cannot add rows to them', await no(() => as(A, put('plan/core', B))));
ok('cannot hand over a row', await no(() => as(A, `update docs set user_id = '${B}', path = 'plan/x'`)));
ok('signed out reads nothing', await no(() => as(null, 'select * from docs', '', 'anon')));
ok('signed out adds nothing', await no(() => as(null, put('plan/core', A), '', 'anon')));
ok('nothing was changed', (await db.query('select * from docs')).rows.length == 3 && (await db.query(`select * from docs where data = '{"a":1}'`)).rows.length == 3);
await db.exec(`insert into auth.mfa_factors values ('${A}', 'verified')`);
ok('second step: password alone reads nothing', await no(() => as(A, 'select * from docs')));
ok('second step: with the code it opens', (await as(A, 'select * from docs', 'aal2')).rows.length == 1);
ok('others are not affected by it', (await as(B, 'select * from docs')).rows.length == 2);
// Sign-up with an invite code.
const inv = readFileSync(new URL('../supabase/invites.sql', import.meta.url), 'utf8'), code = async () => (await db.query('select code from private.invites')).rows[0].code;
await db.exec(inv); const one = await code(); await db.exec(inv); const two = await code();
let n = 10; const join = async meta => { try { await db.transaction(async t => { await t.exec('set local role supabase_auth_admin'); await t.query(`insert into auth.users values ('00000000-0000-0000-0000-0000000000${n++}', $1)`, [meta === null ? null : JSON.stringify(meta)]) }); return true } catch { return false } };
ok('each run makes a new code', one != two && /^[0-9a-f]{12}$/.test(two));
ok('no account without a code', !await join(null) && !await join({}) && !await join({ invite: null }) && !await join({ invite: '' }));
ok('no account with a wrong or old code', !await join({ invite: 'wrong' }) && !await join({ invite: one }));
ok('the right code works', await join({ invite: two, name: 'x' }));
ok('the code is not kept on the account', JSON.stringify((await db.query('select raw_user_meta_data m from auth.users where raw_user_meta_data is not null')).rows) == '[{"m":{"name":"x"}}]');
ok('people cannot read the code', await no(() => as(B, 'select * from private.invites')) && await no(() => as(null, 'select * from private.invites', '', 'anon')));
await db.exec('update private.invites set uses_left = 1'); ok('it stops when used up', await join({ invite: two }) && !await join({ invite: two }));
ok('existing people still see their rows', (await as(B, 'select * from docs')).rows.length == 2);
process.exit(bad ? 1 : 0);
