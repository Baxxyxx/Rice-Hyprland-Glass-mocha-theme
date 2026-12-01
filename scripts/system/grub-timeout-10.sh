#!/usr/bin/env bash
# Sets GRUB_TIMEOUT=10 (visible menu with countdown) and regenerates grub.cfg.
#
# Usage:    sudo bash ~/grub-timeout-10.sh
# Rollback: use the command printed at the end (restores the dated backup).

set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Run with sudo: sudo bash $0"; exit 1; }

GRUB_FILE=/etc/default/grub
BAK="/etc/default/grub.bak-timeout10-$(date +%Y%m%d-%H%M%S)"
LOG=/tmp/grub-mkconfig-timeout10.log

cp -a "$GRUB_FILE" "$BAK"
echo "backup:  $BAK"
echo "before:  $(grep -E '^GRUB_TIMEOUT' "$GRUB_FILE" | tr '\n' ' ')"

# GRUB_TIMEOUT=10 (adds the line when missing)
if grep -qE '^[[:space:]]*GRUB_TIMEOUT=' "$GRUB_FILE"; then
    sed -i -E 's|^[[:space:]]*GRUB_TIMEOUT=.*$|GRUB_TIMEOUT=10|' "$GRUB_FILE"
else
    printf '\nGRUB_TIMEOUT=10\n' >> "$GRUB_FILE"
fi

# Visible menu: with GRUB_TIMEOUT_STYLE=hidden the countdown is not shown.
if grep -qE '^[[:space:]]*GRUB_TIMEOUT_STYLE=' "$GRUB_FILE"; then
    sed -i -E 's|^[[:space:]]*GRUB_TIMEOUT_STYLE=.*$|GRUB_TIMEOUT_STYLE=menu|' "$GRUB_FILE"
else
    printf 'GRUB_TIMEOUT_STYLE=menu\n' >> "$GRUB_FILE"
fi

echo "after:   $(grep -E '^GRUB_TIMEOUT' "$GRUB_FILE" | tr '\n' ' ')"

# Regenerate; on failure, restore the backup automatically.
if ! grub-mkconfig -o /boot/grub/grub.cfg >"$LOG" 2>&1; then
    echo "ERROR: grub-mkconfig failed; restoring $BAK"
    cp -a "$BAK" "$GRUB_FILE"
    grub-mkconfig -o /boot/grub/grub.cfg >>"$LOG" 2>&1 || true
    tail -n 15 "$LOG"
    exit 1
fi

echo "grub.cfg: $(grep -m1 -E '^set timeout=' /boot/grub/grub.cfg || echo 'set timeout not found')"
echo "OK: GRUB_TIMEOUT=10 written. It applies on the next boot (no need to reboot now)."
echo
echo "Rollback: sudo cp -a $BAK $GRUB_FILE && sudo grub-mkconfig -o /boot/grub/grub.cfg"
