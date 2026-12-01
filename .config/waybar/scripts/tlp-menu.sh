#!/bin/sh

if ! command -v tlp >/dev/null 2>&1; then
    notify-send -a "TLP" "TLP is not installed"
    exit 1
fi

exec env GTK_THEME=Waybar-TLP \
    GDK_WAYLAND_DISABLE=ext_background_effect_manager_v1 \
    python3 "$HOME/.config/waybar/scripts/tlp-panel.py"
