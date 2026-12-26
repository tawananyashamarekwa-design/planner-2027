#!/usr/bin/env bash
# Starts a virtual Android phone on a GitHub runner.
set -euo pipefail
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules
sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm
sudo chmod 666 /dev/kvm
# avdmanager and the emulator look in different folders on GitHub unless told.
export ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"
df -h "$HOME" | tail -1
BIN="$ANDROID_HOME/cmdline-tools/latest/bin"; IMG="system-images;android-34;google_apis;x86_64"
(yes || true) | "$BIN/sdkmanager" --install emulator platform-tools "$IMG" > /dev/null
echo no | "$BIN/avdmanager" create avd -n phone -k "$IMG" --force
nohup "$ANDROID_HOME/emulator/emulator" -avd phone -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect > emulator.log 2>&1 &
EMU=$!
for i in $(seq 140); do
  if ! kill -0 $EMU 2> /dev/null; then echo "The virtual phone stopped:"; cat emulator.log; exit 1; fi
  [ "$(timeout 10 adb shell getprop sys.boot_completed 2> /dev/null | tr -d '\r')" = 1 ] && break
  [ "$i" = 140 ] && { echo "The virtual phone did not start in time:"; cat emulator.log; exit 1; }
  sleep 3
done
echo "Virtual phone ready"
adb root && sleep 3 && adb wait-for-device
adb shell input keyevent 82
