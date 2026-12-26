package com.demel.planner2027;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.view.View;
import android.widget.RemoteViews;
import java.util.List;
import org.json.JSONObject;

// Home screen widget: the next task, with Done and Skip.
public class NextWidget extends AppWidgetProvider {
    static final String DONE = "com.demel.planner2027.WIDGET_DONE";
    static final String SKIP = "com.demel.planner2027.WIDGET_SKIP";

    @Override
    public void onReceive(Context c, Intent in) {
        super.onReceive(c, in);
        if (DONE.equals(in.getAction()) && in.getStringExtra("i") != null) {
            WidgetData.tick(c, in.getStringExtra("d"), in.getStringExtra("i"));
            refresh(c);
        } else if (SKIP.equals(in.getAction())) {
            WidgetData.skip(c);
            refresh(c);
        }
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        refresh(c);
    }

    static void refresh(Context c) {
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.next_widget);
        List<JSONObject> l = WidgetData.open(c);
        boolean any = !l.isEmpty();
        int buttons = any ? View.VISIBLE : View.GONE;
        v.setViewVisibility(R.id.w_done, buttons);
        v.setViewVisibility(R.id.w_skip, l.size() > 1 ? View.VISIBLE : View.GONE);
        if (any) {
            JSONObject x = l.get(0);
            String sub = x.optString("s");
            v.setTextViewText(R.id.w_title, x.optString("t"));
            v.setTextViewText(R.id.w_sub, (sub.isEmpty() ? "" : sub + "  ") + "(" + l.size() + " left)");
            Intent done = new Intent(c, NextWidget.class).setAction(DONE).putExtra("d", WidgetData.today()).putExtra("i", x.optString("i"));
            // The address makes each task's button its own, so an old tap can never tick a new task.
            done.setData(Uri.parse("planner://done/" + WidgetData.today() + "/" + Uri.encode(x.optString("i"))));
            v.setOnClickPendingIntent(R.id.w_done, PendingIntent.getBroadcast(c, 1, done, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            Intent skip = new Intent(c, NextWidget.class).setAction(SKIP);
            v.setOnClickPendingIntent(R.id.w_skip, PendingIntent.getBroadcast(c, 2, skip, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        } else {
            boolean ready = WidgetData.hasList(c);
            v.setTextViewText(R.id.w_title, ready ? "All done today" : "2027 Planner");
            v.setTextViewText(R.id.w_sub, ready ? "That is a good day." : "Open the app to load your tasks.");
        }
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        v.setOnClickPendingIntent(R.id.w_text, PendingIntent.getActivity(c, 3, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        AppWidgetManager.getInstance(c).updateAppWidget(new ComponentName(c, NextWidget.class), v);
    }
}
