# HYPRLAND GLASS MOCHA

This is my Arch Linux desktop with Hyprland. It uses the Glass Mocha theme:
floating bar, SwayNC notifications, Rofi as the launcher, Ghostty as the
terminal and awww to change wallpapers.

I keep it in a repo so I can reinstall it on another machine without copying
files one by one. The installer copies the configs, backs up the ones you
already have and asks before installing extra apps.

## What it includes

| Part | Program | Config |
|---|---|---|
| Compositor | Hyprland 0.57+ (Lua) | `.config/hypr/` |
| Bar | Waybar | `.config/waybar/` |
| Launcher | Rofi | `.config/rofi/` |
| Notifications | SwayNC | `.config/swaync/` |
| Power menu | Wlogout | `.config/wlogout/` |
| Terminal | Ghostty | `.config/ghostty/` |
| Files | Yazi | `.config/yazi/` |
| System | btop | `.config/btop/` |
| Audio | cava | `.config/cava/` |
| Quick info | fastfetch | `.config/fastfetch/` |
| GTK theme | Glass-Mocha + Papirus-Dark | `themes/` |
| Qt theme | Qt6CT + Glass Mocha | `.config/qt6ct/` |
| Login screen | SDDM `sddm-macos-red-black` | `themes/sddm/` |
| Shell | Zsh + oh-my-posh | `.config/zsh/.zshrc` |

## Before you start

- Official, up-to-date Arch Linux. The installer rejects derivatives and checks that there are no pending updates.
- Hyprland 0.57 or newer, with the config in `.config/hypr/hyprland.lua`.
- `sudo` configured and an internet connection.
- The first install downloads the wallpaper collection, about 100 MB.
- Steam needs the `[multilib]` repository in `/etc/pacman.conf`.
- The SDDM theme is optional; the installer asks about it at the end.

If you do not have `yay` or `paru`, the installer offers to build `yay-bin`.

## Installation

```bash
git clone https://github.com/Baxxyxx/Rice-Hyprland-Glass-mocha-theme.git ~/Rice
cd ~/Rice
chmod +x install.sh
./install.sh
```

You can also run it without questions:

```bash
./install.sh --yes
```

During the install it asks one by one whether you want `cmus`, `cava`,
`lutris`, `steam`, `discord`, `btop` and `obsidian`.

## What the installer does

1. Checks that this is official Arch Linux and that the system is up to date.
2. If there are pending updates, asks whether to run `sudo pacman -Syu`.
3. Installs the packages in `packages/base.txt` and `packages/aur.txt`.
4. Checks that Hyprland is the latest version in the repos and validates `hyprland.lua` with `Hyprland --verify-config`.
5. Asks about the optional apps and installs the ones you pick.
6. Saves your current dotfiles in `~/.rice-backup-DATE/`.
7. Copies `.config/` to `~/.config/`.
8. Installs the GTK themes in `~/.local/share/themes/`.
9. Downloads the wallpapers from `ViegPhunt/Wallpaper-Collection` and copies them to `~/Pictures/Wallpapers` (or `~/Imágenes/Wallpapers` if that folder exists). It also creates the `~/wallpapers` symlink.
10. Installs `~/.zshrc` and offers to change the default shell to Zsh.
11. Enables `waybar`, `swaync` and `hypridle` as user services.
12. If you say yes, installs the SDDM theme.

The scripts `scripts/system/tier1-system.sh` and `scripts/system/grub-timeout-10.sh`
do not run on their own. They are system tweaks, so run them by hand with
`sudo` if you want them.

## After installing

Log out and pick the Hyprland (UWSm) session in the display manager.

### Shortcuts

| Shortcut | Action |
|---|---|
| `SUPER + Space` | Open Ghostty |
| `SUPER + R` | Rofi launcher |
| `SUPER + E` | Yazi in Ghostty |
| `SUPER + W` | Wallpaper picker |
| `SUPER + L` | Lock screen |
| `SUPER + X` | Power menu (wlogout) |
| `SUPER + N` | Notification center |
| `SUPER + Shift + N` | Toggle Do Not Disturb |
| `SUPER + V` | Floating window |
| `SUPER + F` | Fullscreen |
| `SUPER + Q` | Close window |
| `Print` | Full screenshot |
| `SUPER + Shift + S` | Region screenshot to clipboard |
| `SUPER + Print` | Save region screenshot |

## Structure

```text
Rice/
├── .config/            # app configs, one folder per app
│   ├── hypr/
│   ├── waybar/
│   ├── rofi/
│   ├── swaync/
│   ├── wlogout/
│   ├── ghostty/
│   ├── btop/
│   ├── cava/
│   ├── yazi/
│   ├── fastfetch/
│   ├── qt6ct/
│   ├── oh-my-posh/
│   ├── gtk-3.0/
│   ├── gtk-4.0/
│   ├── systemd/
│   ├── zsh/
│   └── mimeapps.list
├── themes/             # GTK themes, Waybar-TLP and SDDM
├── packages/           # package lists
├── scripts/system/     # optional system tweaks
├── install.sh
└── README.md
```

## Details

- **Hyprland in Lua**: the config lives in `.config/hypr/hyprland.lua` and is validated with `Hyprland --verify-config`. The installer removes an old `hyprland.conf` so it does not take priority. `hypridle` and `hyprlock` still use their own `.conf` files because they are separate programs.
- **Paths**: `.config/hypr/hypridle.conf` and `.config/qt6ct/qt6ct.conf` are adjusted to your `$HOME` during install.
- **TLP**: the Waybar battery module opens the TLP panel if it is installed. TLP is not installed by default to avoid clashing with `power-profiles-daemon`. If you want it: `sudo pacman -S tlp tlpui`.
- **Custom themes**: Ghostty, oh-my-posh, btop, Yazi and Qt6CT use Glass Mocha names and files.
- **Wallpapers**: downloaded from [ViegPhunt/Wallpaper-Collection](https://github.com/ViegPhunt/Wallpaper-Collection) and cached in `~/.cache/rice-wallpapers`.
- **Private data**: the repo does not include tokens or personal environment files.

## Credits

- [ViegPhunt/Arch-Hyprland](https://github.com/ViegPhunt/Arch-Hyprland) and [ViegPhunt/Dotfiles](https://github.com/ViegPhunt/Dotfiles), for inspiration on parts of this rice.
- [ViegPhunt/Wallpaper-Collection](https://github.com/ViegPhunt/Wallpaper-Collection) for the wallpaper collection.
- [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) for the icons.
- SDDM theme [sddm-macos-red-black](https://github.com/S0LYER/sddm-macos-red-black).
- Hyprland, Waybar, Rofi, SwayNC, Wlogout, Ghostty, Yazi and the rest of the free software projects.
