package com.demel.planner2027;

import android.content.Intent;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    private static final int ASK = 7027;
    private View cover;
    private boolean asking = false;
    private boolean declined = false;
    private boolean front = false;
    private long askedAt = 0;
    private int retries = 0;

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(PlannerPlugin.class);
        super.onCreate(savedInstanceState);
        cover = cover();
        addContentView(cover, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        guard();
    }

    @Override
    public void onStart() {
        super.onStart();
        AppLock.back("start");
        declined = false;
        guard();
    }

    @Override
    public void onResume() {
        super.onResume();
        front = true;
        // Android can bring the app back without onStart, so the time away is checked here too.
        if (AppLock.back("resume")) declined = false;
        guard();
        if (AppLock.locked(this) && !asking && !declined) ask();
    }

    // Not onStop: Android may report that many seconds late.
    @Override
    public void onPause() {
        super.onPause();
        front = false;
        AppLock.leave();
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        if (code != ASK) {
            super.onActivityResult(code, result, data);
            return;
        }
        asking = false;
        long shown = SystemClock.elapsedRealtime() - askedAt;
        Log.i("PlannerLock", (result == RESULT_OK ? "opened" : "not opened") + " after " + shown + " ms");
        if (result == RESULT_OK) {
            AppLock.unlock();
            retries = 0;
        } else {
            declined = true;
            // Android sometimes closes the question by itself at once. No person is that fast, so ask again, twice at most.
            if (shown >= 1200) retries = 0;
            else if (retries < 2) {
                retries++;
                cover.postDelayed(() -> { if (front && !asking && AppLock.locked(this)) ask(); }, 700);
            }
        }
        guard();
    }

    // Covers the planner while it is locked, and keeps it out of the recent apps picture while the lock is on.
    void guard() {
        boolean locked = AppLock.locked(this), on = AppLock.on(this);
        cover.setVisibility(locked ? View.VISIBLE : View.GONE);
        if (getBridge() != null) getBridge().getWebView().setVisibility(locked ? View.INVISIBLE : View.VISIBLE);
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(!on);
        else if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
    }

    @SuppressWarnings("deprecation")
    private void ask() {
        Intent q = AppLock.question(this);
        if (q == null) {
            guard();
            return;
        }
        asking = true;
        askedAt = SystemClock.elapsedRealtime();
        Log.i("PlannerLock", "asking");
        startActivityForResult(q, ASK);
    }

    private View cover() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(Color.BLACK);
        box.setClickable(true);
        TextView text = new TextView(this);
        text.setText("Your planner is locked");
        text.setTextColor(Color.WHITE);
        text.setTextSize(20);
        text.setGravity(Gravity.CENTER);
        text.setPadding(0, 0, 0, 48);
        Button open = new Button(this);
        open.setText("Unlock");
        open.setOnClickListener(v -> ask());
        box.addView(text);
        box.addView(open, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        return box;
    }
}
