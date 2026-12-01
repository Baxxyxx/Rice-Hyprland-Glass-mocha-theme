#!/usr/bin/env bash
# Tier 1 system-level changes - Arch + Hyprland (yanfeiteorias)
#
# Apply:    sudo bash ~/tier1-system.sh
# Rollback: sudo bash ~/tier1-system.sh rollback
#
# Changes:
#   1. vm.dirty_background_ratio=5, vm.dirty_ratio=10   (/etc/sysctl.d/99-latency.conf)
#   2. THP always -> madvise (runtime + /etc/tmpfiles.d/thp.conf)
#   3. GRUB_TIMEOUT 5 -> 1 (backup in /etc/default/grub.bak-tier1, regenerates grub.cfg)
#   4. Disable bluetooth.service (NOT masked; re-enable anytime)

set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Run me with sudo: sudo bash $0"; exit 1; }

SYSCTL_FILE=/etc/sysctl.d/99-latency.conf
THP_FILE=/etc/tmpfiles.d/thp.conf
GRUB_FILE=/etc/default/grub
GRUB_BAK=/etc/default/grub.bak-tier1

regen_grub() {
    if ! grub-mkconfig -o /boot/grub/grub.cfg >/tmp/grub-mkconfig-tier1.log 2>&1; then
        echo "!! grub-mkconfig failed; see /tmp/grub-mkconfig-tier1.log"
        exit 1
    fi
    tail -n 2 /tmp/grub-mkconfig-tier1.log
}

if [[ "${1:-apply}" == "rollback" ]]; then
    echo "== rollback =="
    rm -f "$SYSCTL_FILE" "$THP_FILE"
    sysctl --system >/dev/null
    echo always > /sys/kernel/mm/transparent_hugepage/enabled
    if [[ -f "$GRUB_BAK" ]]; then
        cp -a "$GRUB_BAK" "$GRUB_FILE"
    elif grep -q '^GRUB_TIMEOUT=1$' "$GRUB_FILE"; then
        sed -i 's/^GRUB_TIMEOUT=1$/GRUB_TIMEOUT=5/' "$GRUB_FILE"
    fi
    regen_grub
    systemctl enable --now bluetooth >/dev/null 2>&1 || true
    echo "== restored =="
    grep '^GRUB_TIMEOUT=' "$GRUB_FILE" || true
    cat /sys/kernel/mm/transparent_hugepage/enabled
    printf 'bluetooth: enabled=%s active=%s\n' \
        "$(systemctl is-enabled bluetooth 2>&1 || true)" \
        "$(systemctl is-active bluetooth 2>&1 || true)"
    exit 0
fi

echo "== 1/4 dirty-page ceilings =="
cat > "$SYSCTL_FILE" <<'EOF'
# Cap dirty page cache at ~10% RAM (was 20%) to shorten writeback stalls.
vm.dirty_background_ratio = 5
vm.dirty_ratio = 10
EOF
sysctl --system >/dev/null
sysctl vm.dirty_background_ratio vm.dirty_ratio

echo "== 2/4 THP: always -> madvise =="
echo madvise > /sys/kernel/mm/transparent_hugepage/enabled
cat > "$THP_FILE" <<'EOF'
w /sys/kernel/mm/transparent_hugepage/enabled - - - - madvise
EOF
cat /sys/kernel/mm/transparent_hugepage/enabled

echo "== 3/4 GRUB timeout 5 -> 1 =="
cp -a "$GRUB_FILE" "$GRUB_BAK"
if grep -q '^GRUB_TIMEOUT=5$' "$GRUB_FILE"; then
    sed -i 's/^GRUB_TIMEOUT=5$/GRUB_TIMEOUT=1/' "$GRUB_FILE"
    regen_grub
elif grep -q '^GRUB_TIMEOUT=1$' "$GRUB_FILE"; then
    echo "already 1; skipping regeneration"
else
    echo "GRUB_TIMEOUT is neither 5 nor 1; leaving it alone:"
    grep '^GRUB_TIMEOUT=' "$GRUB_FILE" || true
fi

echo "== 4/4 Bluetooth off (not masked) =="
systemctl disable --now bluetooth >/dev/null 2>&1 || true
printf 'bluetooth: enabled=%s active=%s\n' \
    "$(systemctl is-enabled bluetooth 2>&1 || true)" \
    "$(systemctl is-active bluetooth 2>&1 || true)"

echo
echo "== summary =="
printf 'dirty_background_ratio=%s dirty_ratio=%s\n' \
    "$(sysctl -n vm.dirty_background_ratio)" "$(sysctl -n vm.dirty_ratio)"
cat /sys/kernel/mm/transparent_hugepage/enabled
grep '^GRUB_TIMEOUT=' "$GRUB_FILE" || true
echo
echo "Re-enable Bluetooth later: sudo systemctl enable --now bluetooth"
echo "Rollback everything:       sudo bash $0 rollback"
