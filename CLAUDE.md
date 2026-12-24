# 2027 Planner

A personal planner: one web app in `docs/`, shipped as an Android APK (Capacitor) and as a PC page (GitHub Pages). Data lives in Supabase and syncs between phone and PC. The owner likes short, summarised answers.

## Files
- `docs/index.html`: the whole UI, plain HTML, CSS and JS. No build step or framework. Seven tabs in `V`, goal drawings in `W`, click actions in `A`.
- `docs/store.js`: saves on the device first, then syncs. Three-way merge, with a `version` number per row to catch clashes.
- `docs/config.js`: Supabase URL and publishable key.
- `supabase/setup.sql`: the `docs` table, row-level security and realtime. Safe to run again.
- `scripts/prepare-android.mjs`: icon, colours, signing and version, applied after `npx cap add android`.
- `.github/workflows/build-apk.yml`: builds the signed APK and adds it to Releases on each push to `main`.
- `tests/sync_test.py`: runs the app as two devices against a fake Supabase.
- `README.md`: the owner's setup steps.

## Data
Rows are `path` + `data` per user: `plan/core`, `plan/goals`, `plan/cycles`, `plan/actions`, `plan/miles`, `plan/income`, `days/YYYY-MM-DD`, `reviews/w-YYYY-MM-DD`, `reviews/c-N`.
Actions drive everything: a tick in `days/*.done[actionId]` feeds Today, Habits, weekly scores and the skyline. Days are 0 = Monday to 6 = Sunday.

## Rules
- The repository is public. Never commit `my-2027-plan.json`, `signing-key.txt`, any `*.keystore`, a password, or a Supabase secret or service_role key. Keep personal goals and amounts out of code, commits and this file.
- Keep action, goal and day ids stable, or saved ticks break.
- Keep row-level security on. Every row belongs to one user.
- `android/` is generated and not committed. Change `prepare-android.mjs` instead.
- Capacitor is pinned to version 8. Do not upgrade it without a successful APK build.
- Escape saved values with `E()` before putting them in HTML.
- Ask the owner before pushing, changing repository settings or deleting data.

## Status
- Done: UI, sign-in, plan import, offline queue, merging, SQL rules. Sync tests pass, and the rules were checked on a real Postgres database.
- Not yet verified: the GitHub APK build, the app on a real phone, a real Supabase project, and realtime updates (it also refreshes every 60 seconds).

## Next steps
1. Check `docs/config.js`. If it is empty, walk the owner through the Supabase part of `README.md`.
2. Set up the public repository, the `KEYSTORE_B64` secret and GitHub Pages (`main`, `/docs`).
3. Push, watch the "Build APK" run, and fix any errors.
4. Have the owner install the APK, sign in on both devices and check that one tick syncs.

## Test
`pip install playwright && playwright install chromium`, then
`python tests/sync_test.py PATH_TO_PLAN_FILE`
