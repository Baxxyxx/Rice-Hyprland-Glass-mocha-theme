#!/usr/bin/env python3
"""Network menu for Waybar using nmcli."""
import os
import json
import signal
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, Gdk, GLib, GtkLayerShell, Pango

PIDFILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "waybar-network-menu.pid")
CACHE_FILE = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "waybar-network-menu.json")

WIFI_ICONS = ["\U000f05a9", "\U000f091f", "\U000f0922", "\U000f0925", "\U000f0928"]  # 0..4 bars (nf-md-wifi_strength)
LOCK_ICON = "\U000f0902"
CHECK_ICON = "\U000f012c"
ETH_ICON = "\U000f0200"
REFRESH_ICON = "\U000f0450"

CSS = b"""
window.network-menu {
  background-color: rgba(30, 30, 46, 0.40);
  color: #cdd6f4;
  border: 1px solid rgba(205, 214, 244, 0.12);
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  font-family: "JetBrainsMono Nerd Font";
}

.nm-header {
  padding: 7px 10px;
  font-weight: bold;
  font-size: 15px;
  color: #ffffff;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

.nm-header .subtitle {
  font-weight: normal;
  font-size: 11px;
  color: #89b4fa;
}

.nm-section-label {
  padding: 4px 10px 1px 10px;
  font-size: 11px;
  color: #89b4fa;
  font-weight: bold;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

row.nm-row {
  padding: 3px 10px;
  background-color: transparent;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

row.nm-row:hover {
  background-color: rgba(49, 50, 68, 0.55);
}

row.nm-row.active {
  background-color: rgba(49, 50, 68, 0.62);
}

.nm-ssid {
  color: #ffffff;
  font-size: 13px;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

.nm-sub {
  color: #bac2de;
  font-size: 10px;
  text-shadow: 1px 1px 2px #000;
}

.nm-icon {
  color: #89b4fa;
  font-size: 15px;
  text-shadow: 1px 1px 2px #000;
}

.nm-check {
  color: #a6e3a1;
  text-shadow: 1px 1px 2px #000;
}

button.nm-flat {
  padding: 2px 6px;
  min-height: 0;
  min-width: 0;
  background: transparent;
  border: none;
  box-shadow: none;
  color: #89b4fa;
  text-shadow: 1px 1px 2px #000;
}

button.nm-flat:hover {
  background-color: rgba(49, 50, 68, 0.55);
  border-radius: 8px;
}

separator.nm-sep {
  background-color: rgba(205, 214, 244, 0.12);
  margin: 2px 0px;
}

window.nm-dialog-window {
  background: transparent;
  border: none;
  box-shadow: none;
}

.nm-dialog {
  background-color: rgba(30, 30, 46, 0.40);
  color: #ffffff;
  border: 1px solid rgba(205, 214, 244, 0.12);
  border-radius: 12px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  font-family: "JetBrainsMono Nerd Font";
}

.nm-dialog label {
  color: #ffffff;
  text-shadow:
    1px 1px 2px #000,
    -1px -1px 0 #000,
    1px -1px 0 #000,
    -1px 1px 0 #000;
}

.nm-dialog entry {
  background-color: rgba(49, 50, 68, 0.55);
  color: #ffffff;
  caret-color: #89b4fa;
  border-radius: 8px;
  border: 1px solid rgba(205, 214, 244, 0.12);
}

.nm-dialog button.suggested,
.nm-dialog button.suggested:focus,
.nm-dialog button.suggested:hover,
.nm-dialog button.suggested:active {
  background-image: none;
  background-color: rgba(137, 180, 250, 0.18);
  color: #ffffff;
  border: 1px solid rgba(137, 180, 250, 0.45);
  border-radius: 8px;
  box-shadow: none;
  outline: none;
  text-shadow: 1px 1px 2px #000;
  font-weight: bold;
}

.nm-dialog button.suggested:hover {
  background-color: rgba(137, 180, 250, 0.30);
  border-color: rgba(137, 180, 250, 0.70);
}

.nm-dialog button.suggested:active {
  background-color: rgba(137, 180, 250, 0.40);
  border-color: rgba(137, 180, 250, 0.80);
}

.nm-dialog button.suggested:focus {
  box-shadow: inset 0 0 0 2px rgba(205, 214, 244, 0.35);
}

.nm-dialog button.flat-cancel {
  background: transparent;
  color: #cdd6f4;
  border-radius: 8px;
  text-shadow: 1px 1px 2px #000;
}

.nm-error {
  color: #f38ba8;
  font-size: 11px;
  text-shadow: 1px 1px 2px #000;
}

/* GTK's default list/viewport background is white; keep the panel surface visible. */
window.network-menu {
  background-image: none;
}
list,
listbox,
listbox row,
scrolledwindow,
viewport,
scrolledwindow viewport {
  background-color: transparent;
  background-image: none;
  box-shadow: none;
  border: none;
}
"""


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:
        return 1, "", str(e)


def parse_terse(line):
    """Split an nmcli -t line on unescaped colons."""
    fields = []
    cur = []
    i = 0
    while i < len(line):
        c = line[i]
        if c == "\\" and i + 1 < len(line):
            cur.append(line[i + 1])
            i += 2
            continue
        if c == ":":
            fields.append("".join(cur))
            cur = []
            i += 1
            continue
        cur.append(c)
        i += 1
    fields.append("".join(cur))
    return fields


def wifi_icon_for_signal(signal):
    try:
        s = int(signal)
    except (TypeError, ValueError):
        s = 0
    idx = min(4, s // 25)
    return WIFI_ICONS[idx]


class NetworkData:
    def __init__(self):
        self.wifi_enabled = False
        self.wifi_devices = []  # list of device names
        self.eth_devices = []  # list of (device, state, connection)
        self.networks = []  # list of dicts: ssid, signal, security, in_use, known, con_name
        self.error = None

    @staticmethod
    def fetch():
        d = NetworkData()
        rc, out, _ = run(["nmcli", "-t", "-f", "WIFI", "general", "status"])
        d.wifi_enabled = out.strip() == "enabled"

        rc, out, _ = run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"])
        for line in out.strip().splitlines():
            if not line:
                continue
            f = parse_terse(line)
            if len(f) < 4:
                continue
            dev, typ, state, con = f[0], f[1], f[2], f[3]
            if typ == "wifi":
                d.wifi_devices.append(dev)
            elif typ == "ethernet":
                d.eth_devices.append((dev, state, con))

        # known wifi connection profiles: name -> ssid
        known_ssids = {}
        rc, out, _ = run(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"])
        for line in out.strip().splitlines():
            if not line:
                continue
            f = parse_terse(line)
            if len(f) < 2:
                continue
            name, typ = f[0], f[1]
            if typ == "802-11-wireless":
                rc2, out2, _ = run(["nmcli", "-g", "802-11-wireless.ssid", "connection", "show", name])
                ssid = out2.strip()
                if ssid:
                    known_ssids[ssid] = name

        if d.wifi_devices and d.wifi_enabled:
            dev = d.wifi_devices[0]
            rc, out, _ = run(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY,BSSID",
                               "device", "wifi", "list", "ifname", dev])
            seen = set()
            for line in out.strip().splitlines():
                if not line:
                    continue
                f = parse_terse(line)
                if len(f) < 5:
                    continue
                in_use, ssid, signal, security, bssid = f[0], f[1], f[2], f[3], f[4]
                if not ssid or ssid in seen:
                    continue
                seen.add(ssid)
                d.networks.append({
                    "ssid": ssid,
                    "signal": signal,
                    "security": security,
                    "in_use": in_use.strip() == "*",
                    "known": ssid in known_ssids,
                    "con_name": known_ssids.get(ssid),
                    "device": dev,
                })
            d.networks.sort(key=lambda n: (not n["in_use"], -int(n["signal"] or 0)))
        return d


def save_cache(data):
    try:
        os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
        with open(CACHE_FILE, "w") as f:
            json.dump({
                "wifi_enabled": data.wifi_enabled,
                "wifi_devices": data.wifi_devices,
                "eth_devices": data.eth_devices,
                "networks": data.networks,
                "error": data.error,
            }, f)
    except OSError:
        pass


def load_cache():
    try:
        with open(CACHE_FILE) as f:
            raw = json.load(f)
        data = NetworkData()
        data.wifi_enabled = bool(raw.get("wifi_enabled", False))
        data.wifi_devices = raw.get("wifi_devices", [])
        data.eth_devices = raw.get("eth_devices", [])
        data.networks = raw.get("networks", [])
        data.error = raw.get("error")
        return data
    except (OSError, ValueError, TypeError):
        return None


def pointer_x():
    try:
        result = subprocess.run(
            ["hyprctl", "cursorpos"],
            capture_output=True,
            text=True,
            timeout=1,
        )
        return int(result.stdout.strip().split(",", 1)[0])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


class CredentialsDialog(Gtk.Window):
    """Password-only, or identity+password (802.1X) dialog."""

    def __init__(self, title, subtitle, need_identity, on_submit, error=None, layer_left=8, layer_top=70):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_title("Network Credentials")
        self.get_style_context().add_class("nm-dialog-window")
        self.on_submit = on_submit
        self._closing = False

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "waybar-network-credentials")
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, layer_top)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, layer_left)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_border_width(16)
        outer.get_style_context().add_class("nm-dialog")

        self.revealer = Gtk.Revealer()
        self.revealer.set_transition_type(Gtk.RevealerTransitionType.SLIDE_RIGHT)
        self.revealer.set_transition_duration(220)
        self.revealer.add(outer)
        self.add(self.revealer)

        lbl = Gtk.Label(label=title, xalign=0)
        lbl.get_style_context().add_class("nm-header")
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        lbl.set_max_width_chars(40)
        outer.pack_start(lbl, False, False, 0)

        sub = Gtk.Label(label=subtitle, xalign=0)
        sub.get_style_context().add_class("subtitle")
        sub.set_line_wrap(True)
        sub.set_max_width_chars(42)
        outer.pack_start(sub, False, False, 0)

        self.identity_entry = None
        if need_identity:
            self.identity_entry = Gtk.Entry()
            self.identity_entry.set_placeholder_text("Username")
            outer.pack_start(self.identity_entry, False, False, 4)

        self.password_entry = Gtk.Entry()
        self.password_entry.set_placeholder_text("Password")
        self.password_entry.set_visibility(False)
        self.password_entry.set_activates_default(True)
        outer.pack_start(self.password_entry, False, False, 0)

        show_chk = Gtk.CheckButton(label="Show password")
        show_chk.connect("toggled", lambda b: self.password_entry.set_visibility(b.get_active()))
        outer.pack_start(show_chk, False, False, 0)

        self.error_label = Gtk.Label(xalign=0)
        self.error_label.get_style_context().add_class("nm-error")
        self.error_label.set_line_wrap(True)
        self.error_label.set_max_width_chars(42)
        if error:
            self.error_label.set_text(error)
        outer.pack_start(self.error_label, False, False, 0)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.get_style_context().add_class("flat-cancel")
        cancel_btn.connect("clicked", lambda b: self.close())
        connect_btn = Gtk.Button(label="Connect")
        connect_btn.get_style_context().add_class("suggested")
        connect_btn.set_can_default(True)
        connect_btn.connect("clicked", self._submit)
        self.set_default(connect_btn)
        btn_box.pack_start(cancel_btn, False, False, 0)
        btn_box.pack_start(connect_btn, False, False, 0)
        outer.pack_start(btn_box, False, False, 4)

        self.connect("key-press-event", self._on_key)
        self.show_all()
        GLib.timeout_add(16, self._start_reveal)

    def _start_reveal(self):
        self.revealer.set_reveal_child(True)
        self.password_entry.grab_focus()
        return False

    def close(self):
        if self._closing:
            return
        self._closing = True
        self.revealer.set_reveal_child(False)
        GLib.timeout_add(self.revealer.get_transition_duration() + 20, self.destroy)

    def _on_key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.close()

    def _submit(self, _btn):
        identity = self.identity_entry.get_text() if self.identity_entry else None
        password = self.password_entry.get_text()
        self.set_sensitive(False)
        self.on_submit(identity, password, self)


class NetworkMenu(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(320, -1)
        self.get_style_context().add_class("network-menu")
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_namespace(self, "waybar-network-menu")

        screen = Gdk.Screen.get_default()
        screen_width = screen.get_width() if screen else 1366
        menu_width = 320
        cursor = pointer_x()
        if cursor is None:
            left = screen_width - menu_width - 10
        else:
            left = cursor - menu_width // 2
        left = max(8, min(left, screen_width - menu_width - 8))

        self.menu_left = left
        self.menu_top = 42
        self.menu_width = menu_width

        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.TOP, True)
        GtkLayerShell.set_anchor(self, GtkLayerShell.Edge.LEFT, True)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.TOP, 42)
        GtkLayerShell.set_margin(self, GtkLayerShell.Edge.LEFT, left)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)

        self.connect("key-press-event", self._on_key)
        self.connect("destroy", lambda w: Gtk.main_quit())

        self.outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(self.outer)
        self._build_header()

        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.outer.pack_start(self.body, False, False, 0)

        self.data = None
        self.pending_dialog = None
        self._show_loading()
        self.refresh(rescan=False)
        GLib.timeout_add(1000, lambda: self.refresh(rescan=True) or False)
        GLib.timeout_add_seconds(4, self._periodic_refresh)

    def _on_key(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()

    def _build_header(self):
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        header.get_style_context().add_class("nm-header")
        title = Gtk.Label(label="Network", xalign=0)
        header.pack_start(title, True, True, 0)

        refresh_btn = Gtk.Button(label=REFRESH_ICON)
        refresh_btn.get_style_context().add_class("nm-flat")
        refresh_btn.set_tooltip_text("Refresh")
        refresh_btn.connect("clicked", lambda b: self.refresh(rescan=True))
        header.pack_start(refresh_btn, False, False, 0)

        close_btn = Gtk.Button(label="✕")
        close_btn.get_style_context().add_class("nm-flat")
        close_btn.connect("clicked", lambda b: self.destroy())
        header.pack_start(close_btn, False, False, 0)

        self.outer.pack_start(header, False, False, 0)
        sep = Gtk.Separator()
        sep.get_style_context().add_class("nm-sep")
        self.outer.pack_start(sep, False, False, 0)

    def _periodic_refresh(self):
        if self.pending_dialog is None:
            self.refresh(rescan=False)
        return True

    def _prepare_for_dialog(self):
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.TOP)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.NONE)

    def _restore_after_dialog(self):
        self.pending_dialog = None
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.ON_DEMAND)

    def _credentials_geometry(self):
        dialog_width = 410
        screen = Gdk.Screen.get_default()
        screen_width = screen.get_width() if screen else 1366
        # Always place the password prompt to the right of the network menu.
        left = self.menu_left + self.menu_width + 12
        left = max(8, min(left, screen_width - dialog_width - 8))
        return left, 70

    def _show_loading(self):
        loading = Gtk.Label(label="Scanning networks...", xalign=0)
        loading.get_style_context().add_class("nm-sub")
        loading.set_margin_start(14)
        loading.set_margin_bottom(8)
        self.body.pack_start(loading, False, False, 0)

    def refresh(self, rescan=False):
        if rescan:
            threading.Thread(target=lambda: run(["nmcli", "device", "wifi", "rescan"]), daemon=True).start()
            GLib.timeout_add(1200, lambda: self.refresh(rescan=False) or False)
            return

        if self.data is None:
            cached = load_cache()
            if cached is not None:
                GLib.idle_add(self._apply_data, cached)

        def worker():
            data = NetworkData.fetch()
            GLib.idle_add(self._apply_data, data)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_data(self, data):
        self.data = data
        save_cache(data)
        for child in self.body.get_children():
            self.body.remove(child)

        self._build_wifi_section(data)
        self._build_ethernet_section(data)

        self.body.show_all()
        return False

    def _build_wifi_section(self, data):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_border_width(7)
        icon = Gtk.Label(label="\U000f05a9")
        icon.get_style_context().add_class("nm-icon")
        row.pack_start(icon, False, False, 0)
        lbl = Gtk.Label(label="Wi-Fi", xalign=0)
        row.pack_start(lbl, True, True, 0)
        switch = Gtk.Switch()
        switch.set_active(data.wifi_enabled)
        switch.connect("notify::active", self._on_wifi_toggle)
        row.pack_start(switch, False, False, 0)
        self.body.pack_start(row, False, False, 0)

        if not data.wifi_enabled:
            return
        if not data.wifi_devices:
            info = Gtk.Label(label="No Wi-Fi device found", xalign=0)
            info.get_style_context().add_class("nm-sub")
            info.set_margin_start(14)
            info.set_margin_bottom(8)
            self.body.pack_start(info, False, False, 0)
            return

        sep = Gtk.Separator()
        sep.get_style_context().add_class("nm-sep")
        self.body.pack_start(sep, False, False, 0)

        lbl = Gtk.Label(label="AVAILABLE NETWORKS", xalign=0)
        lbl.get_style_context().add_class("nm-section-label")
        self.body.pack_start(lbl, False, False, 0)

        listbox = Gtk.ListBox()
        listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_max_content_height(230)
        scroller.set_propagate_natural_height(True)
        scroller.add(listbox)
        self.body.pack_start(scroller, False, False, 0)

        if not data.networks:
            info = Gtk.Label(label="No networks in range", xalign=0)
            info.get_style_context().add_class("nm-sub")
            info.set_margin_start(14)
            info.set_margin_bottom(8)
            self.body.pack_start(info, False, False, 0)

        for net in data.networks:
            listbox.add(self._make_wifi_row(net))

    def _make_wifi_row(self, net):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.get_style_context().add_class("nm-row")
        if net["in_use"]:
            box.get_style_context().add_class("active")

        icon = Gtk.Label(label=wifi_icon_for_signal(net["signal"]))
        icon.get_style_context().add_class("nm-icon")
        box.pack_start(icon, False, False, 0)

        text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        ssid_lbl = Gtk.Label(label=net["ssid"], xalign=0)
        ssid_lbl.get_style_context().add_class("nm-ssid")
        ssid_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        text_box.pack_start(ssid_lbl, False, False, 0)

        sub_parts = [f"{net['signal']}%"]
        if net["known"]:
            sub_parts.append("known network")
        if net["security"]:
            sub_parts.append(net["security"])
        else:
            sub_parts.append("open")
        sub_lbl = Gtk.Label(label="  ·  ".join(sub_parts), xalign=0)
        sub_lbl.get_style_context().add_class("nm-sub")
        text_box.pack_start(sub_lbl, False, False, 0)
        box.pack_start(text_box, True, True, 0)

        if net["security"]:
            lock = Gtk.Label(label=LOCK_ICON)
            lock.get_style_context().add_class("nm-sub")
            box.pack_start(lock, False, False, 0)
        if net["in_use"]:
            check = Gtk.Label(label=CHECK_ICON)
            check.get_style_context().add_class("nm-check")
            box.pack_start(check, False, False, 0)

        evbox = Gtk.EventBox()
        evbox.add(box)
        evbox.connect("button-press-event", lambda w, e, n=net: self._on_wifi_row_clicked(n))
        wrapper = Gtk.ListBoxRow()
        wrapper.get_style_context().add_class("nm-row")
        if net["in_use"]:
            wrapper.get_style_context().add_class("active")
        wrapper.add(evbox)
        return wrapper

    def _build_ethernet_section(self, data):
        sep = Gtk.Separator()
        sep.get_style_context().add_class("nm-sep")
        self.body.pack_start(sep, False, False, 0)
        lbl = Gtk.Label(label="ETHERNET", xalign=0)
        lbl.get_style_context().add_class("nm-section-label")
        self.body.pack_start(lbl, False, False, 0)

        if not data.eth_devices:
            info = Gtk.Label(label="No ethernet device found", xalign=0)
            info.get_style_context().add_class("nm-sub")
            info.set_margin_start(14)
            info.set_margin_bottom(10)
            self.body.pack_start(info, False, False, 0)
            return

        for dev, state, con in data.eth_devices:
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            box.set_border_width(5)
            box.set_margin_start(6)
            box.set_margin_end(6)
            icon = Gtk.Label(label=ETH_ICON)
            icon.get_style_context().add_class("nm-icon")
            box.pack_start(icon, False, False, 0)

            text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            name_lbl = Gtk.Label(label=dev, xalign=0)
            name_lbl.get_style_context().add_class("nm-ssid")
            text_box.pack_start(name_lbl, False, False, 0)
            connected = state.startswith("connected") or state == "100 (connected)"
            status = con if connected and con else ("disconnected" if not connected else "connected")
            sub_lbl = Gtk.Label(label=status, xalign=0)
            sub_lbl.get_style_context().add_class("nm-sub")
            text_box.pack_start(sub_lbl, False, False, 0)
            box.pack_start(text_box, True, True, 0)

            if connected:
                check = Gtk.Label(label=CHECK_ICON)
                check.get_style_context().add_class("nm-check")
                box.pack_start(check, False, False, 0)
            else:
                btn = Gtk.Button(label="Connect")
                btn.get_style_context().add_class("nm-flat")
                btn.connect("clicked", lambda b, d=dev: self._connect_ethernet(d))
                box.pack_start(btn, False, False, 0)

            self.body.pack_start(box, False, False, 0)

    # ---- actions -----------------------------------------------------

    def _on_wifi_toggle(self, switch, _pspec):
        want_on = switch.get_active()
        if self.data and self.data.wifi_enabled == want_on:
            return
        threading.Thread(target=lambda: run(["nmcli", "radio", "wifi", "on" if want_on else "off"]),
                          daemon=True).start()
        GLib.timeout_add(800, lambda: self.refresh(rescan=want_on) or False)

    def _on_wifi_row_clicked(self, net):
        if net["in_use"]:
            return
        if net["known"]:
            self._run_bg(["nmcli", "connection", "up", net["con_name"]],
                         on_fail=lambda err: self._handle_wifi_failure(net, err))
            return
        if not net["security"]:
            self._run_bg(["nmcli", "device", "wifi", "connect", net["ssid"], "ifname", net["device"]],
                         on_fail=lambda err: self._notify_error(f"Failed to connect to {net['ssid']}", err))
            return
        self._prompt_wifi_credentials(net)

    def _handle_wifi_failure(self, net, err):
        if "Secrets were required" in err or "no secrets" in err.lower() or "802-1x" in err.lower():
            self._prompt_wifi_credentials(net, error="Invalid credentials, please try again.")
        else:
            self._notify_error(f"Failed to connect to {net['ssid']}", err)

    def _prompt_wifi_credentials(self, net, error=None):
        if self.pending_dialog is not None:
            return
        is_enterprise = "802.1X" in net["security"]
        self._prepare_for_dialog()
        layer_left, layer_top = self._credentials_geometry()
        dlg = CredentialsDialog(
            title=net["ssid"],
            subtitle="This network requires a username and password (802.1X)." if is_enterprise
            else "Enter the password to connect to this Wi-Fi network.",
            need_identity=is_enterprise,
            on_submit=lambda identity, password, d: self._submit_wifi_credentials(net, identity, password, d),
            error=error,
            layer_left=layer_left,
            layer_top=layer_top,
        )
        self.pending_dialog = dlg
        dlg.connect("destroy", lambda w: self._restore_after_dialog())

    def _submit_wifi_credentials(self, net, identity, password, dlg):
        def worker():
            if identity:
                cmd = [
                    "nmcli", "connection", "add", "type", "wifi",
                    "con-name", net["ssid"], "ifname", net["device"], "ssid", net["ssid"],
                    "--",
                    "wifi-sec.key-mgmt", "wpa-eap",
                    "802-1x.eap", "peap",
                    "802-1x.phase2-auth", "mschapv2",
                    "802-1x.identity", identity,
                    "802-1x.password", password,
                ]
                rc, out, err = run(cmd)
                if rc == 0:
                    rc, out, err = run(["nmcli", "connection", "up", net["ssid"]])
            else:
                rc, out, err = run(["nmcli", "device", "wifi", "connect", net["ssid"],
                                     "password", password, "ifname", net["device"]])
            GLib.idle_add(self._credentials_result, dlg, net, identity, password, rc, err)

        threading.Thread(target=worker, daemon=True).start()

    def _credentials_result(self, dlg, net, identity, password, rc, err):
        if rc == 0:
            dlg.close()
            self.refresh()
        else:
            dlg.set_sensitive(True)
            dlg.error_label.set_text(err.strip().splitlines()[-1] if err.strip() else "Connection failed.")
        return False

    def _connect_ethernet(self, dev):
        self._run_bg(["nmcli", "device", "connect", dev],
                     on_fail=lambda err: self._handle_ethernet_failure(dev, err))

    def _handle_ethernet_failure(self, dev, err):
        if "Secrets were required" in err or "802-1x" in err.lower() or "no secrets" in err.lower():
            self._prompt_ethernet_credentials(dev, error="Invalid credentials, please try again.")
        else:
            self._notify_error(f"Failed to connect {dev}", err)

    def _prompt_ethernet_credentials(self, dev, error=None):
        if self.pending_dialog is not None:
            return
        rc, out, _ = run(["nmcli", "-g", "GENERAL.CONNECTION", "device", "show", dev])
        con_name = out.strip() or dev
        self._prepare_for_dialog()
        layer_left, layer_top = self._credentials_geometry()
        dlg = CredentialsDialog(
            title=dev,
            subtitle="This wired connection requires a username and password (802.1X).",
            need_identity=True,
            on_submit=lambda identity, password, d: self._submit_ethernet_credentials(dev, con_name, identity, password, d),
            error=error,
            layer_left=layer_left,
            layer_top=layer_top,
        )
        self.pending_dialog = dlg
        dlg.connect("destroy", lambda w: self._restore_after_dialog())

    def _submit_ethernet_credentials(self, dev, con_name, identity, password, dlg):
        def worker():
            rc, out, err = run([
                "nmcli", "connection", "modify", con_name,
                "802-1x.eap", "peap",
                "802-1x.phase2-auth", "mschapv2",
                "802-1x.identity", identity,
                "802-1x.password", password,
            ])
            if rc == 0:
                rc, out, err = run(["nmcli", "connection", "up", con_name])
            GLib.idle_add(self._credentials_result, dlg, {"ssid": dev}, identity, password, rc, err)

        threading.Thread(target=worker, daemon=True).start()

    def _run_bg(self, cmd, on_fail=None):
        def worker():
            rc, out, err = run(cmd)
            if rc == 0:
                GLib.idle_add(lambda: self.refresh() or False)
            elif on_fail:
                GLib.idle_add(lambda: on_fail(err) or False)

        threading.Thread(target=worker, daemon=True).start()

    def _notify_error(self, title, detail):
        detail = detail.strip().splitlines()[-1] if detail and detail.strip() else ""
        threading.Thread(target=lambda: run(["notify-send", "-a", "Network", title, detail]), daemon=True).start()


def already_running():
    if not os.path.exists(PIDFILE):
        return False
    try:
        with open(PIDFILE) as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        return pid
    except (ValueError, ProcessLookupError, PermissionError):
        return False


def main():
    if "--warm-cache" in sys.argv:
        save_cache(NetworkData.fetch())
        return

    running_pid = already_running()
    if running_pid:
        try:
            os.kill(running_pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        return

    with open(PIDFILE, "w") as f:
        f.write(str(os.getpid()))

    def cleanup(*_a):
        try:
            os.remove(PIDFILE)
        except FileNotFoundError:
            pass
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    screen = Gdk.Screen.get_default()
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    win = NetworkMenu()
    win.show_all()
    win.connect("destroy", cleanup)
    Gtk.main()
    try:
        os.remove(PIDFILE)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    main()
