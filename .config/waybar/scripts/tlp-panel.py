#!/usr/bin/env python3
"""TLP profile panel for Waybar."""

import os
import re
import signal
import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

PIDFILE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "tlp-panel.pid"

PROFILES = [
    ("performance", "Performance"),
    ("balanced", "Balanced"),
    ("power-saver", "Power Saver"),
]

PANEL_CSS = b"""
window.tlp-panel,
window.tlp-panel .background {
  background-color: rgba(30, 30, 46, 0.40);
  color: #cdd6f4;
  border: 1px solid rgba(205, 214, 244, 0.12);
  border-radius: 12px;
  font-family: "JetBrainsMono Nerd Font";
}

.tlp-title {
  padding: 8px 12px 4px 12px;
  color: #ffffff;
  font-size: 13px;
  font-weight: bold;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

.tlp-row {
  margin: 2px 8px;
  padding: 7px 10px;
  background-color: rgba(49, 50, 68, 0.55);
  color: #cdd6f4;
  border: 1px solid rgba(205, 214, 244, 0.12);
  border-radius: 8px;
}

.tlp-row:hover {
  background-color: rgba(137, 180, 250, 0.22);
  color: #ffffff;
}

.tlp-row.active {
  background-color: rgba(137, 180, 250, 0.30);
  border-color: rgba(137, 180, 250, 0.55);
  color: #ffffff;
}

.tlp-row label {
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

.tlp-error {
  margin: 3px 10px 6px 10px;
  color: #f38ba8;
  font-size: 10px;
  text-shadow: 1px 1px 2px #000;
}
"""


def cursor_x() -> int:
    try:
        result = subprocess.run(
            ["hyprctl", "cursorpos"],
            capture_output=True,
            text=True,
            timeout=1,
        )
        return int(result.stdout.strip().split(",", 1)[0])
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def current_profile() -> str | None:
    try:
        output = subprocess.run(
            ["tlp-stat", "-s"],
            capture_output=True,
            text=True,
            timeout=4,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None

    match = re.search(r"TLP profile\s*=\s*([^\s/]+)", output)
    if not match:
        return None

    profile = match.group(1).lower()
    if profile in ("performance", "prf"):
        return "performance"
    if profile in ("balanced", "bal"):
        return "balanced"
    if profile in ("power-saver", "powersave", "sav"):
        return "power-saver"
    return None


def already_running() -> int | None:
    try:
        pid = int(PIDFILE.read_text().strip())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


class TlpMenu(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_title("TLP")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(320, -1)
        self.set_size_request(320, -1)
        self.set_app_paintable(True)
        visual = self.get_screen().get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        self.get_style_context().add_class("tlp-panel")
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "tlp-panel")
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 2)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)

        screen_width = self.get_screen().get_width()
        left = cursor_x() - 160
        left = max(8, min(left, screen_width - 328))
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, left)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(outer)

        title = Gtk.Label(label="Power Profile", xalign=0)
        title.get_style_context().add_class("tlp-title")
        outer.pack_start(title, False, False, 0)

        active = current_profile()
        self.buttons = {}
        for profile, label_text in PROFILES:
            button = Gtk.Button(label=label_text)
            button.set_relief(Gtk.ReliefStyle.NONE)
            button.set_alignment(0.0, 0.5)
            button.get_style_context().add_class("tlp-row")
            if profile == active:
                button.get_style_context().add_class("active")
            button.connect("clicked", self._on_profile_clicked, profile)
            outer.pack_start(button, False, False, 0)
            self.buttons[profile] = button

        self.error = Gtk.Label(xalign=0)
        self.error.get_style_context().add_class("tlp-error")
        outer.pack_start(self.error, False, False, 0)

        self.connect("key-press-event", self._on_key)
        self.connect("destroy", lambda _w: Gtk.main_quit())
        self.show_all()

    def _on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()

    def _on_profile_clicked(self, _button, profile):
        self.error.set_text("")
        self.set_sensitive(False)

        def worker():
            result = subprocess.run(
                ["pkexec", "tlp", profile],
                capture_output=True,
                text=True,
            )
            GLib.idle_add(self._on_profile_result, profile, result)

        threading.Thread(target=worker, daemon=True).start()

    def _on_profile_result(self, profile, result):
        if result.returncode == 0:
            self.destroy()
        else:
            detail = (result.stderr or result.stdout).strip().splitlines()
            self.error.set_text(detail[-1] if detail else "Could not change profile")
            self.set_sensitive(True)
        return False


def main() -> int:
    running = already_running()
    if running:
        try:
            os.kill(running, signal.SIGTERM)
        except ProcessLookupError:
            pass
        return 0

    PIDFILE.write_text(str(os.getpid()))

    def cleanup(*_args):
        try:
            PIDFILE.unlink()
        except FileNotFoundError:
            pass
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    GLib.set_prgname("tlp-panel")
    Gdk.set_program_class("tlp-panel")

    screen = Gdk.Screen.get_default()
    provider = Gtk.CssProvider()
    provider.load_from_data(PANEL_CSS)
    Gtk.StyleContext.add_provider_for_screen(
        screen,
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_USER,
    )

    window = TlpMenu()
    window.connect("destroy", cleanup)
    Gtk.main()

    try:
        PIDFILE.unlink()
    except FileNotFoundError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
