#!/usr/bin/env bash
set -euo pipefail

if ! command -v cliphist >/dev/null 2>&1; then
    if command -v notify-send >/dev/null 2>&1; then
        notify-send -a "Hyprland" "Clipboard" "cliphist is not installed.\nRun: sudo pacman -S cliphist"
    fi
    exit 1
fi

selection="$(
    cliphist list |
        rofi -dmenu -i -display-columns 2 -p "Clipboard" \
            -theme "$HOME/.config/rofi/themes/launcher.rasi"
)" || exit 0

[ -n "$selection" ] || exit 0
printf '%s' "$selection" | cliphist decode | wl-copy
