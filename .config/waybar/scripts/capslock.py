#!/usr/bin/env python3
"""Caps Lock indicator for Waybar."""
import glob
import json
import subprocess
import time


def caps_state() -> bool:
    # Prefer the LED: no /dev/input permissions and no subprocess per poll.
    for path in glob.glob("/sys/class/leds/*::capslock/brightness"):
        try:
            with open(path, "r", encoding="ascii") as fh:
                return fh.read().strip() == "1"
        except OSError:
            continue

    # Fallback: Hyprland IPC.
    try:
        out = subprocess.check_output(
            ["hyprctl", "devices", "-j"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=1,
        )
        data = json.loads(out)
        for keyboard in data.get("keyboards", []):
            if keyboard.get("main"):
                return bool(keyboard.get("capsLock"))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return False


def main() -> None:
    last = None
    while True:
        state = caps_state()
        if state != last:
            payload = {
                "text": "A" if state else "a",
                "class": "locked" if state else "unlocked",
                "tooltip": "Caps Lock on" if state else "Caps Lock off",
            }
            print(json.dumps(payload), flush=True)
            last = state
        time.sleep(1.0)


if __name__ == "__main__":
    main()
