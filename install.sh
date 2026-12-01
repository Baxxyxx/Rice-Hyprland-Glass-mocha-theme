#!/usr/bin/env bash
# baxxyxx's rice installer (Arch Linux + Hyprland).
# Usage: ./install.sh [--yes|--help]

set -Eeuo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
BACKUP_DIR="$HOME/.rice-backup-$(date +%Y%m%d-%H%M%S)"
ASSUME_YES=0
PICS_DIR=""

# Colors only when stdout is a terminal.
if [[ -t 1 ]]; then
    C_BLUE=$'\033[1;34m'; C_YELLOW=$'\033[1;33m'; C_RED=$'\033[1;31m'; C_GREEN=$'\033[1;32m'; C_OFF=$'\033[0m'
else
    C_BLUE=""; C_YELLOW=""; C_RED=""; C_GREEN=""; C_OFF=""
fi

info() { printf '%s==>%s %s\n' "$C_BLUE" "$C_OFF" "$*"; }
ok()   { printf '%s✓%s %s\n' "$C_GREEN" "$C_OFF" "$*"; }
warn() { printf '%s[!]%s %s\n' "$C_YELLOW" "$C_OFF" "$*" >&2; }
die()  { printf '%s[x]%s %s\n' "$C_RED" "$C_OFF" "$*" >&2; exit 1; }

usage() {
    cat <<'EOF'
baxxyxx's rice installer - Arch Linux + Hyprland

Usage:
  ./install.sh          ask which optional applications to install
  ./install.sh --yes    answer "yes" to every question
  ./install.sh --help   show this help

The script installs base and AUR packages, asks one by one about
cmus, cava, lutris, steam, discord, btop and obsidian, backs up your
current dotfiles, copies configs, themes, wallpapers and .zshrc,
and optionally installs the SDDM theme.
EOF
}

for arg in "$@"; do
    case "$arg" in
        -y|--yes) ASSUME_YES=1 ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unknown option: $arg (try --help)" ;;
    esac
done

# If the script runs through "curl | bash", read the prompts from the TTY.
if [[ ! -t 0 && -c /dev/tty ]]; then
    if { : </dev/tty; } 2>/dev/null; then
        exec </dev/tty
    fi
fi

ask() {
    local prompt="$1" reply=""
    if (( ASSUME_YES )); then
        return 0
    fi
    if [[ ! -t 0 ]]; then
        return 1
    fi
    read -r -p "$prompt [y/N]: " reply || true
    case "${reply,,}" in
        y|yes|s|si) return 0 ;;
        *) return 1 ;;
    esac
}

have() { command -v "$1" >/dev/null 2>&1; }

# ---------------------------------------------------------------------------
# Initial checks
# ---------------------------------------------------------------------------

(( EUID != 0 )) || die "Do not run this script as root: sudo is used when needed."

have pacman || die "This installer is for Arch Linux (pacman not found)."
have sudo || die "You need sudo installed and configured."

if [[ -r /etc/os-release ]]; then
    # shellcheck disable=SC1091
    . /etc/os-release
else
    die "Could not read /etc/os-release."
fi

if [[ "${ID:-}" != "arch" ]]; then
    die "This rice only installs on official Arch Linux. Detected: ${PRETTY_NAME:-unknown distribution}."
fi

for file in packages/base.txt packages/aur.txt .config/hypr/hyprland.lua; do
    [[ -r "$REPO_DIR/$file" ]] || die "Missing $file in the repository."
done

[[ ! -e "$REPO_DIR/.config/hypr/hyprland.conf" ]] || \
    die "The repo must use hyprland.lua only; remove .config/hypr/hyprland.conf."

info "Refreshing the sudo timestamp..."
sudo -v || die "Could not obtain sudo."

ensure_latest_arch() {
    info "Checking that Arch is up to date..."
    sudo pacman -Sy --noconfirm >/dev/null || die "Could not sync the repositories."
    if [[ -z "$(pacman -Qu 2>/dev/null || true)" ]]; then
        ok "Arch is up to date."
        return 0
    fi
    warn "There are pending updates on Arch."
    if ! ask "Run 'sudo pacman -Syu' now?"; then
        die "Update Arch with 'sudo pacman -Syu' and run the installer again."
    fi
    sudo pacman -Syu --noconfirm || die "System update failed."
    if [[ -n "$(pacman -Qu 2>/dev/null || true)" ]]; then
        die "There are still pending updates. Check pacman and try again."
    fi
    ok "Arch updated."
}

ensure_latest_arch

# ---------------------------------------------------------------------------
# Packages
# ---------------------------------------------------------------------------

mapfile -t BASE_PKGS < <(grep -vE '^[[:space:]]*(#|$)' "$REPO_DIR/packages/base.txt")
mapfile -t AUR_PKGS  < <(grep -vE '^[[:space:]]*(#|$)' "$REPO_DIR/packages/aur.txt")

install_pkgs() {
    local -a pkgs=("$@")
    (( ${#pkgs[@]} )) || return 0
    info "Installing packages: ${pkgs[*]}"
    sudo pacman -S --needed --noconfirm "${pkgs[@]}"
}

install_yay() {
    local build_dir="$HOME/.cache/rice-yay-bin"
    info "Installing yay-bin from the AUR..."
    install_pkgs base-devel git
    rm -rf "$build_dir"
    mkdir -p "$(dirname "$build_dir")"
    git clone --depth=1 https://aur.archlinux.org/yay-bin.git "$build_dir"
    ( cd "$build_dir" && makepkg -si --noconfirm )
}

ensure_latest_hyprland() {
    local installed latest
    installed="$(pacman -Q hyprland 2>/dev/null | awk '{print $2}')"
    [[ -n "$installed" ]] || die "Could not detect the installed Hyprland version."

    latest="$(pacman -Si hyprland 2>/dev/null | awk '/^Version/{print $3; exit}')"
    [[ -n "$latest" ]] || die "Could not query the Hyprland version in the repositories."

    if (( $(vercmp "$installed" "0.57.0") < 0 )); then
        die "Hyprland $installed is too old for the Lua config. Version 0.57.0 or newer is required."
    fi
    if (( $(vercmp "$installed" "$latest") < 0 )); then
        die "Hyprland $installed is not the latest Arch version ($latest). Update the system and try again."
    fi
    ok "Hyprland $installed (repositories: $latest)"
}

validate_hyprland_config() {
    info "Validating .config/hypr/hyprland.lua..."
    local output
    if ! output="$(XDG_CONFIG_HOME="$REPO_DIR/.config" Hyprland --verify-config 2>&1)"; then
        printf '%s\n' "$output"
        die "Hyprland could not validate the Lua config."
    fi
    if ! grep -q 'config ok' <<< "$output"; then
        printf '%s\n' "$output"
        die "Hyprland did not confirm the Lua config."
    fi
    if ! grep -q 'hyprland.lua' <<< "$output"; then
        printf '%s\n' "$output"
        die "Hyprland is not using hyprland.lua."
    fi
    ok "hyprland.lua is valid."
}

# Optional application prompts (one by one, as requested).
declare -a OPT_PKGS=() OPT_LABELS=()
select_optional() {
    local label="$1" desc="$2"; shift 2
    local -a pkgs=("$@")
    if ask "Install $label? ($desc)"; then
        OPT_PKGS+=("${pkgs[@]}")
        OPT_LABELS+=("$label")
    fi
}

info "Optional applications"
select_optional "cmus"     "terminal music player" cmus
select_optional "cava"     "terminal audio visualizer" cava
select_optional "lutris"   "game launcher" lutris

if ask "Install steam? (requires the [multilib] repository)"; then
    if grep -qE '^[[:space:]]*\[multilib\]' /etc/pacman.conf; then
        OPT_PKGS+=(steam steam-devices)
        OPT_LABELS+=("steam")
    else
        warn "Steam skipped: [multilib] is not enabled in /etc/pacman.conf."
        warn "Uncomment [multilib] and Include = /etc/pacman.d/mirrorlist, run 'sudo pacman -Sy' and launch the script again."
    fi
fi

select_optional "discord"  "chat client" discord
select_optional "btop"     "system monitor" btop
select_optional "obsidian" "markdown notes" obsidian

if ((${#OPT_LABELS[@]})); then
    info "Selected optional apps: ${OPT_LABELS[*]}"
else
    info "No optional applications selected."
fi

# Base + AUR
if ! install_pkgs "${BASE_PKGS[@]}"; then
    die "Base package installation failed. Check the pacman errors."
fi

ensure_latest_hyprland
validate_hyprland_config

AUR_HELPER=""
for helper in yay paru; do
    if have "$helper"; then AUR_HELPER="$helper"; break; fi
done

if ((${#AUR_PKGS[@]})); then
    if [[ -z "$AUR_HELPER" ]]; then
        warn "Neither yay nor paru is installed."
        if ask "Build and install yay-bin so the AUR can be used?"; then
            if install_yay; then AUR_HELPER="yay"; fi
        fi
    fi
    if [[ -n "$AUR_HELPER" ]]; then
        info "Installing AUR packages with $AUR_HELPER: ${AUR_PKGS[*]}"
        "$AUR_HELPER" -S --needed --noconfirm "${AUR_PKGS[@]}" || warn "Some AUR package could not be installed."
    else
        warn "Skipping AUR packages: ${AUR_PKGS[*]}"
        warn "Without them, wlogout, oh-my-posh and pokemon-colorscripts will not work."
    fi
fi

if ((${#OPT_PKGS[@]})); then
    info "Installing optional applications..."
    for pkg in "${OPT_PKGS[@]}"; do
        install_pkgs "$pkg" || warn "Could not install $pkg."
    done
fi

# ---------------------------------------------------------------------------
# Dotfiles
# ---------------------------------------------------------------------------

backup_path() {
    local path="$1"
    [[ -e "$path" || -L "$path" ]] || return 0
    [[ "$path" == "$HOME/"* ]] || { warn "Not backing up outside \$HOME: $path"; return 0; }
    local rel="${path#"$HOME"/}"
    local dest="$BACKUP_DIR/$rel"
    mkdir -p "$(dirname "$dest")"
    cp -a "$path" "$dest"
    info "Backup: $path -> $dest"
}

install_tree() {
    local src="$1" dest="$2"
    [[ -d "$src" ]] || { warn "Missing $src"; return 1; }
    backup_path "$dest"
    mkdir -p "$dest"
    cp -a "$src/." "$dest/"
}

install_file() {
    local src="$1" dest="$2"
    [[ -f "$src" ]] || { warn "Missing $src"; return 1; }
    backup_path "$dest"
    mkdir -p "$(dirname "$dest")"
    cp -a "$src" "$dest"
}

info "Installing dotfiles in $CONFIG_DIR ..."

for dir in hypr waybar rofi swaync wlogout ghostty btop cava yazi fastfetch qt6ct oh-my-posh gtk-3.0 gtk-4.0; do
    install_tree "$REPO_DIR/.config/$dir" "$CONFIG_DIR/$dir"
done

install_tree "$REPO_DIR/.config/systemd" "$CONFIG_DIR/systemd"
install_file "$REPO_DIR/.config/mimeapps.list" "$CONFIG_DIR/mimeapps.list"

# Hyprland 0.57 loads hyprland.lua. An old hyprland.conf would take priority,
# so it is removed (it is already saved in the backup).
if [[ -f "$CONFIG_DIR/hypr/hyprland.conf" ]]; then
    info "Removing the old hyprland.conf so hyprland.lua is used"
    rm -f "$CONFIG_DIR/hypr/hyprland.conf"
fi

# Replace the hardcoded /home/baxxyxx path with the real HOME.
declare -a HARDCODED_FILES=()
mapfile -d '' HARDCODED_FILES < <(
    grep -rlIZ '/home/baxxyxx' "$CONFIG_DIR/hypr" "$CONFIG_DIR/waybar" "$CONFIG_DIR/rofi" \
        "$CONFIG_DIR/swaync" "$CONFIG_DIR/qt6ct" 2>/dev/null || true
)
if ((${#HARDCODED_FILES[@]})); then
    home_escaped="${HOME//|/\\|}"
    for file in "${HARDCODED_FILES[@]}"; do
        sed -i "s|/home/baxxyxx|$home_escaped|g" "$file"
    done
    info "Replaced /home/baxxyxx paths with $HOME."
fi

# ---------------------------------------------------------------------------
# Themes, wallpapers and zsh
# ---------------------------------------------------------------------------

info "Installing GTK themes..."
mkdir -p "$DATA_DIR/themes"
backup_path "$DATA_DIR/themes"
for theme_dir in "$REPO_DIR"/themes/*/; do
    [[ "$(basename "$theme_dir")" == "sddm" ]] && continue
    cp -a "$theme_dir" "$DATA_DIR/themes/"
done

info "Downloading wallpapers from ViegPhunt/Wallpaper-Collection..."
if have xdg-user-dir; then
    PICS_DIR="$(xdg-user-dir PICTURES 2>/dev/null || true)"
fi
if [[ -z "$PICS_DIR" || "$PICS_DIR" == "$HOME" ]]; then
    if [[ -d "$HOME/Imágenes" ]]; then
        PICS_DIR="$HOME/Imágenes"
    else
        PICS_DIR="$HOME/Pictures"
    fi
fi
mkdir -p "$PICS_DIR/Wallpapers"
backup_path "$PICS_DIR/Wallpapers"

WALLPAPER_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/rice-wallpapers"
if [[ -d "$WALLPAPER_CACHE/.git" ]]; then
    if ! git -C "$WALLPAPER_CACHE" fetch --depth=1 origin main >/dev/null 2>&1 || \
       ! git -C "$WALLPAPER_CACHE" reset --hard origin/main >/dev/null 2>&1; then
        warn "Could not update the wallpaper cache; using the local copy."
    fi
else
    rm -rf "$WALLPAPER_CACHE"
    if ! git clone --depth=1 https://github.com/ViegPhunt/Wallpaper-Collection.git "$WALLPAPER_CACHE" >/dev/null 2>&1; then
        warn "Could not download the wallpaper collection."
    fi
fi

if [[ -d "$WALLPAPER_CACHE/Wallpapers" ]]; then
    if ! find "$WALLPAPER_CACHE/Wallpapers" -type f \
        \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' -o -iname '*.gif' \) \
        -exec cp -f -t "$PICS_DIR/Wallpapers" {} +; then
        warn "Could not copy every wallpaper."
    else
        ok "Wallpapers downloaded."
    fi
else
    warn "The wallpaper collection is not available."
fi
if [[ -e "$HOME/wallpapers" && ! -L "$HOME/wallpapers" ]]; then
    backup_path "$HOME/wallpapers"
    rm -rf "$HOME/wallpapers"
fi
ln -sfn "$PICS_DIR/Wallpapers" "$HOME/wallpapers"

info "Installing ~/.zshrc ..."
install_file "$REPO_DIR/.config/zsh/.zshrc" "$HOME/.zshrc"

if [[ "${SHELL:-}" != */zsh ]]; then
    if ask "Change your default shell to zsh?"; then
        chsh -s "$(command -v zsh)" "$USER" || warn "Could not change the shell; do it manually with 'chsh -s $(command -v zsh)'."
    fi
fi

# ---------------------------------------------------------------------------
# User services
# ---------------------------------------------------------------------------

if have systemctl; then
    info "Enabling user services (waybar, swaync, hypridle)..."
    systemctl --user daemon-reload >/dev/null 2>&1 || true
    for unit in waybar.service swaync.service hypridle.service; do
        if systemctl --user enable "$unit" >/dev/null 2>&1; then
            ok "$unit enabled"
        else
            warn "Could not enable $unit (the graphical session may be missing)."
        fi
    done
fi

if have gsettings && [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
    gsettings set org.gnome.desktop.interface gtk-theme "Glass-Mocha" >/dev/null 2>&1 || true
    gsettings set org.gnome.desktop.interface icon-theme "Papirus-Dark" >/dev/null 2>&1 || true
    gsettings set org.gnome.desktop.interface cursor-theme "breeze_cursors" >/dev/null 2>&1 || true
fi

# ---------------------------------------------------------------------------
# SDDM (optional, touches the system)
# ---------------------------------------------------------------------------

if ask "Install the sddm-macos-red-black SDDM theme? (login screen)"; then
    SDDM_SRC="$REPO_DIR/themes/sddm/sddm-macos-red-black"
    if [[ -d "$SDDM_SRC" ]]; then
        install_pkgs sddm || warn "Could not install sddm; the theme will be copied anyway."
        sudo mkdir -p /usr/share/sddm/themes
        SDDM_DEST="/usr/share/sddm/themes/sddm-macos-red-black"
        if [[ -e "$SDDM_DEST" ]]; then
            sudo cp -a "$SDDM_DEST" "$SDDM_DEST.bak-rice-$(date +%Y%m%d-%H%M%S)"
        fi
        sudo cp -a "$SDDM_SRC" /usr/share/sddm/themes/
        sudo mkdir -p /etc/sddm.conf.d
        if [[ -f /etc/sddm.conf.d/10-rice-theme.conf ]]; then
            sudo cp -a /etc/sddm.conf.d/10-rice-theme.conf \
                "/etc/sddm.conf.d/10-rice-theme.conf.bak-rice-$(date +%Y%m%d-%H%M%S)"
        fi
        printf '[Theme]\nCurrent=sddm-macos-red-black\n' | \
            sudo tee /etc/sddm.conf.d/10-rice-theme.conf >/dev/null
        ok "SDDM theme installed (it will apply on the next reboot)."
    else
        warn "The SDDM theme was not found in the repository."
    fi
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

cat <<EOF

${C_GREEN}Rice installed.${C_OFF}

  Configs:     $CONFIG_DIR
  Themes:      $DATA_DIR/themes
  Wallpapers:  $PICS_DIR/Wallpapers
  Backup:      $BACKUP_DIR

Log out and pick the Hyprland (UWSm) session in the display manager.

Main shortcuts:
  SUPER + Space      terminal (ghostty)
  SUPER + R          launcher (rofi)
  SUPER + E          yazi
  SUPER + W          wallpaper picker
  SUPER + L          lock screen
  SUPER + X          power menu (wlogout)
  Print              full screenshot
  SUPER + Shift + S  region screenshot

If something fails, your previous dotfiles are in:
  $BACKUP_DIR
EOF
