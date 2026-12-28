package com.demel.planner2027;

import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.SystemClock;

// Asks for the phone's own fingerprint, face or PIN when the app opens, or comes back after a minute away.
// On by default. It needs a screen lock on the phone, and removing that already takes the PIN.
final class AppLock {
    private static final long AWAY = 60_000;
    private static boolean open = false;
    private static long left = 0;

    private AppLock() {}

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("planner_lock", Context.MODE_PRIVATE);
    }

    static boolean possible(Context c) {
        return ((KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE)).isDeviceSecure();
    }

    static boolean on(Context c) {
        return prefs(c).getBoolean("on", true) && possible(c);
    }

    static void set(Context c, boolean on) {
        prefs(c).edit().putBoolean("on", on).commit();
    }

    static boolean locked(Context c) {
        return on(c) && !open;
    }

    static void unlock() {
        open = true;
        left = 0;
    }

    static void leave() {
        left = SystemClock.elapsedRealtime();
    }

    static void back() {
        if (left > 0 && SystemClock.elapsedRealtime() - left > AWAY) open = false;
    }

    // The phone's own check. Null when the phone has no screen lock.
    @SuppressWarnings("deprecation")
    static Intent question(Context c) {
        return ((KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE)).createConfirmDeviceCredentialIntent("2027 Planner", "Confirm it is you");
    }
}
