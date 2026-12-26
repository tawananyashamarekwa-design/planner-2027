package com.demel.planner2027;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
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
    public void takeTicks(PluginCall call) {
        JSObject out = new JSObject();
        out.put("json", WidgetData.takeTicks(getContext()));
        call.resolve(out);
    }
}
