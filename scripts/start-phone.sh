#!/usr/bin/env bash
# Starts a virtual Android phone on a GitHub runner.
set -euo pipefail
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules
sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm
BIN="$ANDROID_HOME/cmdline-tools/latest/bin"; IMG="system-images;android-34;google_apis;x86_64"
(yes || true) | "$BIN/sdkmanager" --install emulator platform-tools "$IMG" > /dev/null
echo no | "$BIN/avdmanager" create avd -n phone -k "$IMG" --force
nohup "$ANDROID_HOME/emulator/emulator" -avd phone -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect > emulator.log 2>&1 &
timeout 420 adb wait-for-device shell 'while [ "$(getprop sys.boot_completed)" != 1 ]; do sleep 2; done'
adb root && sleep 3 && adb wait-for-device
adb shell input keyevent 82
