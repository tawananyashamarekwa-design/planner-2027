package com.demel.planner2027;

import android.app.KeyguardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.SystemClock;
import android.util.Log;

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
        Log.i("PlannerLock", "left");
    }

    // True when the time away was long enough to lock.
    static boolean back(String from) {
        if (left == 0) return false;
        long away = SystemClock.elapsedRealtime() - left;
        left = 0;
        Log.i("PlannerLock", from + " after " + away / 1000 + " s");
        if (away <= AWAY) return false;
        open = false;
        return true;
    }

    // The phone's own check. Null when the phone has no screen lock.
    @SuppressWarnings("deprecation")
    static Intent question(Context c) {
        return ((KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE)).createConfirmDeviceCredentialIntent("2027 Planner", "Confirm it is you");
    }
}
