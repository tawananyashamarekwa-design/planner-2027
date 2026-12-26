package com.demel.planner2027;

import android.os.Bundle;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(PlannerPlugin.class);
        super.onCreate(savedInstanceState);
    }
}
