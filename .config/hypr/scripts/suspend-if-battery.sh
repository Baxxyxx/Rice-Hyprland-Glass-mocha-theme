#!/bin/sh
# Suspend only when the laptop is running on battery.
ac=""
for candidate in /sys/class/power_supply/ACAD/online /sys/class/power_supply/AC/online; do
    if [ -r "$candidate" ]; then
        ac="$candidate"
        break
    fi
done

[ -n "$ac" ] || exit 0
[ "$(cat "$ac")" = "0" ] || exit 0

systemctl suspend
