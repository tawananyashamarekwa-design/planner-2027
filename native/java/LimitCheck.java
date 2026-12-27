package com.demel.planner2027;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import java.util.Calendar;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

// Tells the owner once a day when an app passes its limit. It looks again at the earliest moment a limit could be
// reached, and never wakes a sleeping phone. The list is [{n: name, s: seconds a day, a: [app ids]}].
public class LimitCheck extends BroadcastReceiver {
    private static final String CHECK = "com.demel.planner2027.LIMIT_CHECK";
    private static final long SOON = 15, RETRY = 15 * 60;

    @Override
    public void onReceive(Context c, Intent in) {
        PendingResult done = goAsync();
        Context app = c.getApplicationContext();
        new Thread(() -> {
            try {
                check(app);
            } finally {
                done.finish();
            }
        }).start();
    }

    static void set(Context c, String json) {
        prefs(c).edit().putString("list", json).commit();
        check(c.getApplicationContext());
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("planner_limits", Context.MODE_PRIVATE);
    }

    private static synchronized void check(Context c) {
        try {
            JSONArray list = new JSONArray(prefs(c).getString("list", "[]"));
            if (list.length() == 0) {
                plan(c, 0);
                return;
            }
            if (!ScreenTime.allowed(c)) {
                plan(c, RETRY);
                return;
            }
            String day = WidgetData.today();
            JSONObject told = new JSONObject(prefs(c).getString("told", "{}"));
            if (!day.equals(told.optString("day"))) told = new JSONObject().put("day", day);
            JSONObject used = ScreenTime.read(c, 1).getJSONObject("days").optJSONObject(day);
            long next = Long.MAX_VALUE;
            for (int i = 0; i < list.length(); i++) {
                JSONObject x = list.getJSONObject(i);
                JSONArray apps = x.getJSONArray("a");
                long limit = x.getLong("s"), sum = 0;
                for (int k = 0; used != null && k < apps.length(); k++) sum += used.optLong(apps.getString(k));
                // A limit raised later the same day counts as a new one.
                String key = apps + ":" + limit;
                if (told.has(key)) continue;
                if (sum >= limit) {
                    told.put(key, true);
                    tell(c, key.hashCode(), x.getString("n"), limit);
                } else {
                    next = Math.min(next, limit - sum);
                }
            }
            prefs(c).edit().putString("told", told.toString()).commit();
            plan(c, Math.min(Math.max(next, SOON), untilTomorrow()));
        } catch (JSONException | RuntimeException e) {
            plan(c, RETRY);
        }
    }

    private static long untilTomorrow() {
        Calendar d = Calendar.getInstance();
        d.add(Calendar.DAY_OF_MONTH, 1);
        d.set(Calendar.HOUR_OF_DAY, 0);
        d.set(Calendar.MINUTE, 0);
        d.set(Calendar.SECOND, 5);
        return Math.max(SOON, (d.getTimeInMillis() - System.currentTimeMillis()) / 1000);
    }

    // Zero seconds means stop watching.
    private static void plan(Context c, long seconds) {
        AlarmManager m = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        PendingIntent p = PendingIntent.getBroadcast(c, 4, new Intent(c, LimitCheck.class).setAction(CHECK), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        m.cancel(p);
        if (seconds <= 0) return;
        long at = System.currentTimeMillis() + seconds * 1000;
        if (Build.VERSION.SDK_INT < 31 || m.canScheduleExactAlarms()) m.setExact(AlarmManager.RTC, at, p);
        else m.set(AlarmManager.RTC, at, p);
    }

    private static void tell(Context c, int id, String name, long limit) {
        NotificationManager m = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        m.createNotificationChannel(new NotificationChannel("limits", "App limits", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent open = PendingIntent.getActivity(c, 5, new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        long min = Math.max(1, limit / 60);
        m.notify(id, new Notification.Builder(c, "limits")
            .setSmallIcon(R.drawable.ic_stat_planner)
            .setContentTitle(name + ": limit reached")
            .setContentText("That was your " + min + " min for today. Good moment to put it down.")
            .setContentIntent(open)
            .setAutoCancel(true)
            .build());
    }
}
