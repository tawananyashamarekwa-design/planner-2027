# 2027 Planner

A personal planner: one web app in `docs/`, shipped as an Android APK (Capacitor) and as a PC page (GitHub Pages). Data lives in Supabase and syncs between phone and PC. The owner likes short, summarised answers.

## Files
- `docs/index.html`: page and styles, with the page rules (Content-Security-Policy). `docs/app.js`: the whole UI, plain JS. No build step or framework. Five tabs in `V` (Today is `overview`, then `goals`, `planner`, `progress`, `reflect`), plus another day (`today`) and the Just one thing screen (`focus`). `OLD` sends old addresses to the right tab. Also goal drawings in `W`, click actions in `A`.
- `docs/store.js`: saves on the device first, then syncs. Three-way merge, with a `version` number per row to catch clashes.
- `docs/config.js`: Supabase URL and publishable key.
- `supabase/setup.sql`: the `docs` table, row-level security and realtime. Safe to run again.
- `scripts/prepare-android.mjs`: icon, colours, signing and version, applied after `npx cap add android`.
- `.github/workflows/build-apk.yml`: builds the signed APK and adds it to Releases on each push to `main`.
- `native/`: Android code for the home screen widget and the `Planner` plugin that feeds it. `prepare-android.mjs` copies it in.
- `tests/phone_test.mjs` and `scripts/start-phone.sh`: GitHub runs the built APK on a virtual phone. A release only happens if this passes.
- `tests/harness.py`: a local copy of the app and a fake Supabase, shared by the tests, which run the app as two devices.
- `tests/sync_test.py`: sync, merging, plan editing and the main page. `tests/focus_test.py`: must-dos, Just one thing and drifts. `tests/habit_test.py`: cues, never miss twice and identity lines. `tests/time_test.py`: times for tasks, reminders, widget data, fair score, look back and daily copies. `tests/screen_test.py`: screen time. `tests/art_test.py`: payout card, artwork and goal pictures. `tests/lock_test.py`: second login step and PC lock. `tests/edit_test.py`: Edit day, Edit week and closing windows with a tap outside. `tests/goal_test.py`: Edit goal. `tests/drums_test.py`: drums goal and the Delete button.
- `README.md`: the owner's setup steps.

## Data
Rows are `path` + `data` per user: `plan/core`, `plan/goals`, `plan/cycles`, `plan/actions`, `plan/miles`, `plan/income`, `days/YYYY-MM-DD`, `reviews/w-YYYY-MM-DD`, `reviews/c-N`.
Actions drive everything: a tick in `days/*.done[actionId]` feeds Today, Progress, weekly scores and the mountains on the main page (one per cycle, a band per week). Days are 0 = Monday to 6 = Sunday.
A day also holds `must` (up to three action ids picked as must-dos), `drift` (`id`, time `t`, optional reason `why` and minutes `m`), `low`, `extra` and `top`. An action can have a usual time `at` and minutes `len`; a day's `at` holds changes for that day only, and an `extra` to-do can have `id`, `at` and `len`. Reminder times are in `plan/core` as `rem`; whether they are on is per device. A day's `off` leaves out a planned action (the value remembers its tick: `1`, `'d'` or `'l'`) and `on` takes one in, so Edit day and Edit week never change the plan. An action with `only` (a Monday) belongs to that week; its `cycles` stay empty so older app versions ignore it. Use `due`, `acts` and `need` for what is planned, never `a.days` alone. A goal can have a finish date `by`. Edit goal also edits its actions and milestones, and saves only the rows that changed. An action can have a `cue` ("After I ...") and a goal can have `who` ("I am someone who ..."). A `done` value of `'l'` means the small version. The running timer (`timer`) and opened details on Progress (`open`) stay in each device's localStorage and do not sync.

Own order: `plan/core` holds `dord` (action ids) and `gord` (goal ids), set in the Change order window (`A.ord`, `setOrd`). `byT` puts tasks in that order, then by time; `byAt` is time only. New items go last. The first three goals become `tops`. A day's `extra` is reordered in place. `tests/order_test.py` tests it.

## More than one person
- One app, one account each. `first` and `starter` in `app.js` make a planner for a new account. Never put anyone's goals in the starter.
- The money log, payout card and cycle amounts only show for a plan with the `money` goal (`mny`).
- `python tests/try_friend.py` opens a practice copy at http://localhost:8127 with a fake server: any email and password work, and everything is forgotten when it stops.
- `tests/friend_test.py`: a friend's start, and two accounts on one device. `tests/rls_test.mjs`: runs `setup.sql` in a real Postgres (`npm i --no-save @electric-sql/pglite`) and checks that people cannot reach each other's rows.
- Sign-up: `join` in `app.js`, opened by a link ending `#join=CODE`. `supabase/invites.sql` makes the code and a trigger on `auth.users` that refuses any new account without it, including ones added by hand in the dashboard. Never commit a code. Needs "Allow new users to sign up" on and "Confirm email" off (Supabase only emails project members), so a forgotten password cannot be reset by email. `tests/join_test.py` tests the page.
- The project owner can read every row in the Supabase dashboard. Tell people that before inviting them.

## Security
- Page rules: only scripts from files in `docs/`, only the Supabase address in `config.js`. Never add inline `<script>` or `onclick=`. If the address changes, change it in the rules too; the build and tests check that they match.
- `native/java/AppLock.java`: asks for the phone's own fingerprint, face or PIN at start and after a minute away. On by default, only if the phone has a screen lock. `MainActivity` covers the page until then.
- Second login step (TOTP, off until the owner sets it up in Account): `enter`/`askCode` in `app.js` ask once per device, and the restrictive "second step" policy in `setup.sql` enforces it. Without the code the server shows no rows, so `checkCode` in `store.js` stops syncing instead of treating them as deleted. Lost phone: remove the factor in Supabase.
- PC lock: asks for the password after 30 minutes away (per device, `pclock`). It hides the planner from people at the PC; the data in the browser is not encrypted.
- Workflow actions are pinned to exact commits. Update one only after reading its release notes, and keep the version comment.
- Signing: secrets `KEYSTORE_B64` and `KEY_PASS`, kept by the owner outside the repo. Never change the key itself, or updates will not install.

## Rules
- The repository is public. Never commit `my-2027-plan.json`, `signing-key.txt`, any `*.keystore`, a password, or a Supabase secret or service_role key. Keep personal goals and amounts out of code, commits and this file.
- Keep action, goal and day ids stable, or saved ticks break.
- Keep row-level security on. Every row belongs to one user.
- `android/` is generated and not committed. Change `prepare-android.mjs` instead.
- Capacitor is pinned to version 8. Do not upgrade it without a successful APK build.
- Escape saved values with `E()` before putting them in HTML.
- Ask the owner before pushing, changing repository settings or deleting data.

## Status
- Live since 24 December 2026. PC page: https://tawananyashamarekwa-design.github.io/planner-2027/ APK: the repository's Releases page.
- Done: Supabase project (row-level security on, new sign-ups off), `docs/config.js`, `KEYSTORE_B64` secret, GitHub Pages (`main`, `/docs`), first signed APK (1.1), plan loaded.
- Checked by the owner on a real phone and PC: a tick syncs PC to phone, phone to PC, and after being offline. All test files pass.
- Not checked separately: whether updates arrive by realtime or by the 60-second refresh, and installing a newer APK over an older one.

## Reminders, widget and copies
- The phone plans ten days of notifications each time the app is open, so a tick on the PC only cancels the phone's reminder once the phone app opens.
- A widget tick waits on the phone and syncs when the app opens.
- PC reminders only show while the page is open.
- Daily copies are in the browser's IndexedDB on each device, newest 30, and are deleted on sign out.

## Screen time
- `native/java/ScreenTime.java` reads Android usage events once the owner turns on Usage access. Totals can differ a little from the phone's own page.
- `native/java/LimitCheck.java` watches the limits while the app is closed and sends one notification per app per day. The page hands it the list with `setLimits`; an empty list stops it. It never wakes a sleeping phone.
- Only the daily total and picked apps are saved, in a day's `scr` (`t` minutes, `a` minutes per app). Picked apps (each with its own `max` in minutes) and the shared limit are in `plan/core` as `scr`. The full app list must never be synced.
- Android keeps details for a few days, so past days never shrink and partly forgotten days are skipped.

## Layout
- Two layouts. Simple is the default for everyone: three pages (Today, Goals, Review), Plan opened from Goals, one Edit button, plain words. Full is the older five pages, turned on with "Show everything" (Account, What my pages show).
- `plan/core.view` holds the choice and syncs: `full`, or single extras `scr`, `drift`, `en`, `areas`. `full()`, `ext(k)` and `wd(plain, old)` read it. Hiding a part never deletes its data. Both layouts must keep working.
- Simple pages: `dayS1`, `review`, `addg1`, `acct1`, `A.edit`. `progD` holds parts shared by Progress and Review. Simple words: "top 3" for must-dos, "I got distracted" for drifts, week numbers for cycles.
- `tests/simple_test.py` tests the simple layout. The harness turns the full layout on for the older tests.
- The owner has ADHD and wants it minimal. The main page is only: cycles, today, this week. Put anything new behind a tap (More, a goal, or a folded line on Progress), not on the main page.
- Every window is the one `#dlg`. A tap outside closes it; unsaved typing needs a second tap.
- In the full layout every task has a time button. In the simple one, only tasks that have a time; others are set under Edit. There is no schedule page.

## Goal pictures
- Drawings are code. The owner's photos are rows `plan/pic-<goal id>` or `plan/pic-my-<id>` with `img` (a small JPEG) and `cap`. `store.js` skips them, `getPics` fetches them when Goals opens, and they are not in daily copies. Never add personal photos, names or logos to the repo.
- The payout card is a goal, with the name and amount in `plan/core` as `pay`. Keep it from looking like a real firm's certificate.

## Making a change
1. Edit, then run the test below.
2. Check that no private file, secret key or personal plan data is included.
3. Ask the owner, then push to `main`. That updates the PC page and builds a new APK in Releases, which the owner installs over the old one.
4. Android changes: push to the `test` branch first. It builds and runs the phone test without releasing or touching the PC page.
5. For a change that does not affect the app, such as this file, put `[skip ci]` in the commit message so no APK is built.

Later: the workflow's `actions/*` v4 steps give deprecation warnings and need newer versions at some point.

## Test
`pip install playwright && playwright install chromium`, then
`python tests/NAME_test.py PATH_TO_PLAN_FILE` for each of `sync`, `focus`, `habit`, `time`, `screen`, `art`, `drums`, `lock`, `edit`, `goal`, `order`, `join`, `simple` and `friend`. They can run at the same time.
