package com.demel.planner2027;

import android.app.AppOpsManager;
import android.app.usage.UsageEvents;
import android.app.usage.UsageStatsManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Process;
import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import org.json.JSONException;
import org.json.JSONObject;

// Seconds each app was in front, per day. Only app names and times are read, never what happens inside an app.
final class ScreenTime {
    private static final int RESUMED = 1, PAUSED = 2, SCREEN_OFF = 16, LOCKED = 17, STOPPED = 23, SHUTDOWN = 26;

    private final PackageManager pm;
    private final Map<String, Map<String, Long>> days = new HashMap<>();

    private ScreenTime(PackageManager pm) {
        this.pm = pm;
    }

    static boolean allowed(Context c) {
        AppOpsManager m = (AppOpsManager) c.getSystemService(Context.APP_OPS_SERVICE);
        int r = m.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), c.getPackageName());
        if (r == AppOpsManager.MODE_DEFAULT) {
            return c.checkCallingOrSelfPermission(android.Manifest.permission.PACKAGE_USAGE_STATS) == PackageManager.PERMISSION_GRANTED;
        }
        return r == AppOpsManager.MODE_ALLOWED;
    }

    static JSONObject read(Context c, int count) throws JSONException {
        ScreenTime t = new ScreenTime(c.getPackageManager());
        Calendar day = Calendar.getInstance();
        day.set(Calendar.HOUR_OF_DAY, 0);
        day.set(Calendar.MINUTE, 0);
        day.set(Calendar.SECOND, 0);
        day.set(Calendar.MILLISECOND, 0);
        day.add(Calendar.DAY_OF_MONTH, 1 - count);
        long start = day.getTimeInMillis(), now = System.currentTimeMillis(), first = now, since = 0;
        String app = null, screen = null;
        // Look a little earlier, so an app that was open over midnight is counted.
        UsageEvents events = ((UsageStatsManager) c.getSystemService(Context.USAGE_STATS_SERVICE)).queryEvents(start - 6 * 3600000L, now);
        UsageEvents.Event e = new UsageEvents.Event();
        while (events != null && events.hasNextEvent()) {
            events.getNextEvent(e);
            long at = e.getTimeStamp();
            first = Math.min(first, at);
            int type = e.getEventType();
            boolean mine = e.getPackageName() != null && e.getPackageName().equals(app) && (e.getClassName() == null || e.getClassName().equals(screen));
            if (type == RESUMED) {
                t.count(app, Math.max(since, start), at);
                app = e.getPackageName();
                screen = e.getClassName();
                since = at;
            } else if (type == SCREEN_OFF || type == LOCKED || type == SHUTDOWN || ((type == PAUSED || type == STOPPED) && mine)) {
                t.count(app, Math.max(since, start), at);
                app = null;
            }
        }
        t.count(app, Math.max(since, start), now);
        return t.result(first);
    }

    private static String key(long at) {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date(at));
    }

    // Adds a stretch of use, split at midnight.
    private void count(String app, long from, long to) {
        while (app != null && from < to) {
            Calendar next = Calendar.getInstance();
            next.setTimeInMillis(from);
            next.set(Calendar.HOUR_OF_DAY, 0);
            next.set(Calendar.MINUTE, 0);
            next.set(Calendar.SECOND, 0);
            next.set(Calendar.MILLISECOND, 0);
            next.add(Calendar.DAY_OF_MONTH, 1);
            long end = Math.min(to, next.getTimeInMillis());
            Map<String, Long> d = days.computeIfAbsent(key(from), k -> new HashMap<>());
            d.merge(app, end - from, Long::sum);
            from = end;
        }
    }

    private JSONObject result(long first) throws JSONException {
        Set<String> skip = new HashSet<>();
        for (ResolveInfo r : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME), 0)) {
            // Settings can register a stand-in home screen, and that is not a launcher.
            if (!"com.android.settings".equals(r.activityInfo.packageName)) skip.add(r.activityInfo.packageName);
        }
        JSONObject out = new JSONObject(), names = new JSONObject();
        for (Map.Entry<String, Map<String, Long>> d : days.entrySet()) {
            JSONObject apps = new JSONObject();
            for (Map.Entry<String, Long> a : d.getValue().entrySet()) {
                String p = a.getKey();
                if (skip.contains(p) || a.getValue() < 1000) continue;
                if (!names.has(p)) {
                    if (pm.getLaunchIntentForPackage(p) == null) {
                        skip.add(p);
                        continue;
                    }
                    names.put(p, name(p));
                }
                apps.put(p, a.getValue() / 1000);
            }
            out.put(d.getKey(), apps);
        }
        return new JSONObject().put("days", out).put("names", names).put("first", first);
    }

    private String name(String p) {
        try {
            return pm.getApplicationLabel(pm.getApplicationInfo(p, 0)).toString();
        } catch (PackageManager.NameNotFoundException e) {
            return p;
        }
    }
}
