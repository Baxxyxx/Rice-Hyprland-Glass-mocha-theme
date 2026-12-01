#!/usr/bin/env bash
# Wallpaper picker for Hyprland + Rofi + awww.
set -euo pipefail
shopt -s nullglob

dir="${XDG_PICTURES_DIR:-$HOME/Imágenes}/Wallpapers"
theme="$HOME/.config/rofi/themes/wallpaper-preview.rasi"

if [ ! -d "$dir" ]; then
    command -v notify-send >/dev/null 2>&1 && \
        notify-send -a "Wallpaper" "Missing $dir"
    exit 1
fi

pgrep -x awww-daemon >/dev/null || { awww-daemon & sleep 0.5; }

# Size of the first monitor; jq avoids depending on field order.
W=""
H=""
if command -v jq >/dev/null 2>&1; then
    read -r W H < <(hyprctl monitors -j 2>/dev/null | jq -r '.[0] | "\(.width) \(.height)"' 2>/dev/null || true)
fi
W="${W:-1920}"
H="${H:-1080}"

pos_x=$(shuf -i 0-$((W - 1)) -n 1)
pos_y=$(shuf -i 0-$((H - 1)) -n 1)

choice="$(for f in "$dir"/*.{jpg,jpeg,png,webp,gif}; do
    printf '%s\0icon\x1f%s\n' "$(basename "$f")" "$f"
done | rofi -no-config -dmenu -i -show-icons -theme "$theme" -p "Wallpaper")" || exit 0

[ -n "$choice" ] || exit 0

awww img "$dir/$choice" \
    --transition-type grow \
    --transition-pos "${pos_x},${pos_y}" \
    --transition-duration 1.2 \
    --transition-fps 60
