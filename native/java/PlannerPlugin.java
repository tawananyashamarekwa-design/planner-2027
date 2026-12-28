package com.demel.planner2027;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.provider.Settings;
import androidx.activity.result.ActivityResult;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

// Lets the app hand the task list to the widget, and collect ticks made on it.
@CapacitorPlugin(name = "Planner")
public class PlannerPlugin extends Plugin {
    @PluginMethod
    public void setWidget(PluginCall call) {
        WidgetData.setList(getContext(), call.getString("json", "{}"));
        NextWidget.refresh(getContext());
        call.resolve();
    }

    @PluginMethod
    public void usageAllowed(PluginCall call) {
        JSObject out = new JSObject();
        out.put("ok", ScreenTime.allowed(getContext()));
        call.resolve(out);
    }

    // Opens the phone's own switch. Only the owner can turn it on.
    @PluginMethod
    public void openUsage(PluginCall call) {
        Intent list = new Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS);
        try {
            getActivity().startActivity(new Intent(list).setData(Uri.parse("package:" + getContext().getPackageName())));
        } catch (ActivityNotFoundException | SecurityException e) {
            try {
                getActivity().startActivity(list);
            } catch (ActivityNotFoundException x) {
                call.reject("No usage settings on this phone");
                return;
            }
        }
        call.resolve();
    }

    @PluginMethod
    public void getUsage(PluginCall call) {
        if (!ScreenTime.allowed(getContext())) {
            call.reject("Usage access is off");
            return;
        }
        try {
            JSObject out = new JSObject();
            out.put("json", ScreenTime.read(getContext(), Math.max(1, Math.min(10, call.getInt("days", 8)))).toString());
            call.resolve(out);
        } catch (Exception e) {
            call.reject("Could not read screen time", e);
        }
    }

    // Daily limits per app. The phone watches them even when the planner is closed.
    @PluginMethod
    public void setLimits(PluginCall call) {
        LimitCheck.set(getContext(), call.getString("json", "[]"));
        call.resolve();
    }

    @PluginMethod
    public void lockState(PluginCall call) {
        JSObject out = new JSObject();
        out.put("on", AppLock.on(getContext()));
        out.put("can", AppLock.possible(getContext()));
        call.resolve(out);
    }

    // Turning the lock on or off takes the same check as opening the app.
    @PluginMethod
    public void setLock(PluginCall call) {
        Intent q = AppLock.question(getContext());
        if (q == null) call.reject("No screen lock on this phone");
        else startActivityForResult(call, q, "lockDone");
    }

    @ActivityCallback
    private void lockDone(PluginCall call, ActivityResult result) {
        if (call == null) return;
        if (result.getResultCode() != Activity.RESULT_OK) {
            call.reject("Not confirmed");
            return;
        }
        AppLock.unlock();
        AppLock.set(getContext(), Boolean.TRUE.equals(call.getBoolean("on", true)));
        getActivity().runOnUiThread(() -> ((MainActivity) getActivity()).guard());
        lockState(call);
    }

    @PluginMethod
    public void takeTicks(PluginCall call) {
        JSObject out = new JSObject();
        out.put("json", WidgetData.takeTicks(getContext()));
        call.resolve(out);
    }
}
