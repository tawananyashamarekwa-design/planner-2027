package com.demel.planner2027;

import android.content.Context;
import android.content.SharedPreferences;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

// The widget's own small store. Ticks wait here until the app opens and syncs them.
final class WidgetData {
    private WidgetData() {}

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences("planner_widget", Context.MODE_PRIVATE);
    }

    static String today() {
        return new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date());
    }

    static synchronized void setList(Context c, String json) {
        prefs(c).edit().putString("list", json).commit();
    }

    static synchronized boolean hasList(Context c) {
        return prefs(c).getString("list", "{}").contains("\"" + today() + "\"");
    }

    static synchronized String takeTicks(Context c) {
        String t = prefs(c).getString("ticks", "[]");
        prefs(c).edit().remove("ticks").commit();
        return t;
    }

    static synchronized void tick(Context c, String day, String id) {
        try {
            JSONArray a = new JSONArray(prefs(c).getString("ticks", "[]"));
            a.put(new JSONObject().put("d", day).put("i", id));
            prefs(c).edit().putString("ticks", a.toString()).commit();
        } catch (JSONException e) {
            prefs(c).edit().remove("ticks").commit();
        }
    }

    static synchronized void skip(Context c) {
        String day = today();
        int n = day.equals(prefs(c).getString("skipDay", "")) ? prefs(c).getInt("skip", 0) : 0;
        prefs(c).edit().putString("skipDay", day).putInt("skip", n + 1).commit();
    }

    // Today's open tasks, starting with the one to show.
    static synchronized List<JSONObject> open(Context c) {
        List<JSONObject> out = new ArrayList<>();
        String day = today();
        try {
            Set<String> done = new HashSet<>();
            JSONArray t = new JSONArray(prefs(c).getString("ticks", "[]"));
            for (int i = 0; i < t.length(); i++) {
                if (day.equals(t.getJSONObject(i).getString("d"))) done.add(t.getJSONObject(i).getString("i"));
            }
            JSONObject days = new JSONObject(prefs(c).getString("list", "{}")).optJSONObject("days");
            JSONArray l = days == null ? null : days.optJSONArray(day);
            if (l == null) return out;
            for (int i = 0; i < l.length(); i++) {
                if (!done.contains(l.getJSONObject(i).getString("i"))) out.add(l.getJSONObject(i));
            }
        } catch (JSONException e) {
            return new ArrayList<>();
        }
        int n = day.equals(prefs(c).getString("skipDay", "")) ? prefs(c).getInt("skip", 0) : 0;
        for (int i = 0; out.size() > 1 && i < n % out.size(); i++) out.add(out.remove(0));
        return out;
    }
}
