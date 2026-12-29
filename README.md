# 2027 Planner setup

Do this once, on your PC. You need a free Supabase account and a free GitHub account.
Keep `my-2027-plan.json` and the `signing-` files OUT of this folder. They are private.

## 1. Supabase
1. Create a new project.
2. Open **SQL Editor**, paste everything from `supabase/setup.sql`, and press **Run**.
3. Go to **Authentication > Users > Add user > Create new user**. Enter your email and a strong password, and keep **Auto Confirm User** ticked.
4. In the Authentication sign-in settings, turn off **Allow new users to sign up**.
5. Press **Connect** at the top and copy the **Project URL** and the **publishable key** (starts with `sb_publishable_`).
6. Open `docs/config.js` in Notepad, paste both between the quotes, and save. Never use the secret key.

## 2. GitHub
1. Create a new **public** repository called `planner-2027`. Your plan, amounts and ticks are not in the code. Only a few labels are, such as "Braces" and "School fees".
2. In the repository: **Settings > Secrets and variables > Actions > New repository secret**. Name: `KEYSTORE_B64`. Value: everything inside `signing-key-2.txt`. Then add `KEY_PASS` with everything inside `signing-password.txt`.
3. Go back to **Code > uploading an existing file**. Drag in everything INSIDE this folder, including `.github`, then commit to `main`.
4. Open the **Actions** tab. "Build APK" should be running. A green tick means it worked.

If Actions shows nothing, `.github` was not uploaded. Use **Add file > Create new file**, name it `.github/workflows/build-apk.yml`, and paste in that file's text.

## 3. PC version
**Settings > Pages > Deploy from a branch**, choose `main` and `/docs`, then save.
Your address will be `https://YOUR-GITHUB-NAME.github.io/planner-2027/`.
Open it, sign in, tap "I already have a plan or backup file" and load `my-2027-plan.json`. You only do this once.

## 4. Phone
Open the repository on your phone, tap **Releases**, and tap `planner-2027.apk`.
Allow your browser to install apps when Android asks, then open the app and sign in.

## Later
- Changing a file on GitHub builds a new APK. Install it over the old one. The PC version updates itself.
- Keep `signing-key-2.txt` and `signing-password.txt` safe. Without them, new versions will not install over the old one.
- A free Supabase project can pause after about a week without use. Restore it from the Supabase dashboard.
- For a backup, tap the person icon > **Copy a backup**, and save the text as a `.json` file.
