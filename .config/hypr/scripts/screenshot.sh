#!/usr/bin/env bash
set -euo pipefail

mode="${1:-region-clip}"

# XDG_PICTURES_DIR is not always exported; xdg-user-dir knows the real
# path (on this system: ~/Imágenes).
pics="${XDG_PICTURES_DIR:-}"
if [ -z "$pics" ]; then
    pics="$(xdg-user-dir PICTURES 2>/dev/null || true)"
fi
[ -n "$pics" ] && [ "$pics" != "$HOME" ] || pics="$HOME/Imágenes"
dir="$pics/Screenshots"
mkdir -p "$dir"

notify() {
    command -v notify-send >/dev/null 2>&1 && notify-send -a "Hyprland" "Screenshot" "$1" || true
}

timestamp="$(date +%F-%H%M%S)"

case "$mode" in
    region)
        geometry="$(slurp)" || exit 0
        out="$dir/screenshot-$timestamp.png"
        grim -g "$geometry" "$out"
        wl-copy --type image/png < "$out" || true
        notify "Saved and copied: $out"
        ;;
    full)
        out="$dir/screenshot-$timestamp.png"
        grim "$out"
        wl-copy --type image/png < "$out" || true
        notify "Saved and copied: $out"
        ;;
    region-clip)
        geometry="$(slurp)" || exit 0
        grim -g "$geometry" - | wl-copy --type image/png
        notify "Region copied to clipboard"
        ;;
    full-clip)
        grim - | wl-copy --type image/png
        notify "Screen copied to clipboard"
        ;;
    *)
        echo "Usage: $0 [region|full|region-clip|full-clip]" >&2
        exit 2
        ;;
esac
