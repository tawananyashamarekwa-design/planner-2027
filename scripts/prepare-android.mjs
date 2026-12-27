// Runs after "cap add android": name, icon, colours, version and signing.
import { readFileSync as rd, writeFileSync as wr, mkdirSync as mk, cpSync as cp } from 'node:fs';
const res = 'android/app/src/main/res/', edit = (f, list) => { let s = rd(f, 'utf8'); for (const [a, b] of list) { if (!s.includes(a)) throw new Error(`"${a}" not found in ${f}`); s = s.replace(a, b) } wr(f, s) };

edit('android/variables.gradle', [['minSdkVersion = 24', 'minSdkVersion = 26']]);
edit('android/app/src/main/AndroidManifest.xml', [['android:allowBackup="true"', 'android:allowBackup="false"'],
  // Widget, and permission to remind at the exact minute.
  ['</application>', `    <receiver android:name=".NextWidget" android:exported="false" android:label="Next task">
            <intent-filter><action android:name="android.appwidget.action.APPWIDGET_UPDATE" /></intent-filter>
            <meta-data android:name="android.appwidget.provider" android:resource="@xml/next_widget_info" />
        </receiver>
        <receiver android:name=".LimitCheck" android:exported="false">
            <intent-filter><action android:name="android.intent.action.BOOT_COMPLETED" /><action android:name="android.intent.action.MY_PACKAGE_REPLACED" /></intent-filter>
        </receiver>
    </application>`],
  ['</manifest>', `    <uses-permission android:name="android.permission.USE_EXACT_ALARM" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
    <!-- Screen time: the owner turns this on in Settings. The query lets the app show app names. -->
    <uses-permission android:name="android.permission.PACKAGE_USAGE_STATS" />
    <queries><intent><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent><intent><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.HOME" /></intent></queries>\n</manifest>`]]);
cp('native/java', 'android/app/src/main/java/com/demel/planner2027', { recursive: true });
cp('native/res', res, { recursive: true });

const run = process.env.GITHUB_RUN_NUMBER || '1';
edit('android/app/build.gradle', [
  ['versionCode 1', `versionCode ${run}`], ['versionName "1.0"', `versionName "1.${run}"`],
  ['    buildTypes {\n        release {', `    lint {
        checkReleaseBuilds = false
    }
    signingConfigs {
        release {
            storeFile file('planner.keystore')
            storePassword System.getenv('KEY_PASS')
            keyAlias 'planner'
            keyPassword System.getenv('KEY_PASS')
        }
    }
    buildTypes {
        release {
            signingConfig signingConfigs.release`]
]);

const v = inner => `<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
<group android:pivotX="54" android:pivotY="54" android:scaleX="0.8" android:scaleY="0.8">${inner}</group></vector>`;
const svg = rd('docs/icon.svg', 'utf8'), paths = [...svg.matchAll(/<path d="([^"]+)" fill="([^"]+)"/g)].map(m => `<path android:pathData="${m[1]}" android:fillColor="${m[2]}"/>`).join('\n');
wr(res + 'drawable/ic_planner.xml', v(paths));
const icon = `<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@color/planner_bg"/><foreground android:drawable="@drawable/ic_planner"/></adaptive-icon>`;
mk(res + 'mipmap-anydpi-v26', { recursive: true });
for (const n of ['ic_launcher', 'ic_launcher_round']) wr(`${res}mipmap-anydpi-v26/${n}.xml`, icon);
wr(res + 'values/planner.xml', '<resources><color name="planner_bg">#000000</color></resources>');

edit(res + 'values/styles.xml', [[
  '<item name="android:background">@drawable/splash</item>',
  '<item name="windowSplashScreenBackground">@color/planner_bg</item>\n        <item name="windowSplashScreenAnimatedIcon">@drawable/ic_planner</item>\n        <item name="postSplashScreenTheme">@style/AppTheme.NoActionBar</item>'
]]);
console.log('Android project ready, version 1.' + run);
