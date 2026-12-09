from __future__ import annotations

import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402


def parse_ssh_config(path: str | None = None) -> list[dict]:
    p = Path(path or (Path.home() / ".ssh" / "config"))
    if not p.is_file():
        return []
    hosts: list[dict] = []
    cur: dict | None = None
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = s.split(None, 1)
                if len(parts) < 2:
                    continue
                k, v = parts[0].lower(), parts[1].strip()
                if k == "host":
                    if v == "*" or "*" in v:
                        cur = None
                        continue
                    cur = {"alias": v, "hostname": v, "user": "", "port": 22}
                    hosts.append(cur)
                elif cur is not None:
                    if k == "hostname":
                        cur["hostname"] = v
                    elif k == "user":
                        cur["user"] = v
                    elif k == "port" and v.isdigit():
                        cur["port"] = int(v)
    except OSError:
        pass
    return hosts


def _probe_tcp(host: str, port: int) -> str:
    t0 = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=1.5):
            return f"Online ({max(1, int((time.monotonic() - t0) * 1000))}ms)"
    except Exception:
        return "Offline"


def open_quickssh_window(parent: Gtk.Window | None = None) -> Gtk.Window:
    win = Gtk.Window(title="Sihiza QuickSSH — Servidores")
    if parent:
        win.set_transient_for(parent)
    win.set_default_size(620, 380)
    win.set_border_width(12)

    vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    win.add(vb)

    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    btn_ref = Gtk.Button(label="↻ Probar conexión")
    btn_conn = Gtk.Button(label=">_ Conectar en Terminal")
    bar.pack_start(btn_ref, False, False, 0)
    bar.pack_start(btn_conn, False, False, 0)
    vb.pack_start(bar, False, False, 0)

    store = Gtk.ListStore(str, str, str, str)
    tree = Gtk.TreeView(model=store)
    for idx, title in enumerate(["Alias", "Host", "Usuario", "Estado"]):
        col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=idx)
        col.set_resizable(True)
        col.set_expand(idx == 1)
        tree.append_column(col)

    sw = Gtk.ScrolledWindow()
    sw.add(tree)
    vb.pack_start(sw, True, True, 0)

    status = Gtk.Label(label="", xalign=0)
    vb.pack_end(status, False, False, 0)

    def refresh(*_a):
        hosts = parse_ssh_config()
        status.set_text(f"Probando {len(hosts)} hosts de ~/.ssh/config...")

        def worker():
            rows = [(h["alias"], f"{h['hostname']}:{h['port']}", h["user"] or "-", _probe_tcp(h["hostname"], h["port"])) for h in hosts]

            def done():
                store.clear()
                for r in rows:
                    store.append(list(r))
                status.set_text(f"{len(rows)} servidores en ~/.ssh/config." if rows else "No se encontraron hosts en ~/.ssh/config.")
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def on_connect(_b):
        sel = tree.get_selection()
        model, it = sel.get_selected()
        if not it:
            return
        alias = model.get_value(it, 0)
        for term in ("cosmic-term", "gnome-terminal", "konsole", "xfce4-terminal", "x-terminal-emulator", "xterm"):
            if shutil.which(term):
                if term == "gnome-terminal":
                    subprocess.Popen([term, "--", "ssh", alias], start_new_session=True)
                else:
                    subprocess.Popen([term, "-e", "ssh", alias], start_new_session=True)
                status.set_text(f"Abriendo SSH a {alias} en {term}...")
                return
        status.set_text("No se detectó emulador de terminal.")

    btn_ref.connect("clicked", refresh)
    btn_conn.connect("clicked", on_connect)
    win.show_all()
    refresh()
    return win
