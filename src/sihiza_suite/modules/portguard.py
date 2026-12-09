from __future__ import annotations

import os
import re
import signal
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402


def list_listening_ports() -> list[tuple[str, str, str, str]]:
    """Return list of (port, proto, pid, process_name) for listening sockets."""
    rows: list[tuple[str, str, str, str]] = []
    try:
        r = subprocess.run(["ss", "-tulnp"], capture_output=True, text=True, timeout=3)
        for line in r.stdout.splitlines()[1:]:
            cols = line.split()
            if len(cols) < 5:
                continue
            proto = cols[0]
            local_addr = cols[4]
            port = local_addr.rsplit(":", 1)[-1]
            rest = " ".join(cols[5:])
            m_pid = re.search(r"pid=(\d+)", rest)
            m_proc = re.search(r'"([^"]+)"', rest)
            pid = m_pid.group(1) if m_pid else "-"
            proc = m_proc.group(1) if m_proc else "system"
            rows.append((port, f"{proto} ({local_addr})", pid, proc))
    except Exception:
        pass
    return sorted(rows, key=lambda x: int(x[0]) if x[0].isdigit() else 99999)


def open_portguard_window(parent: Gtk.Window | None = None) -> Gtk.Window:
    win = Gtk.Window(title="Sihiza PortGuard — Puertos Locales")
    if parent:
        win.set_transient_for(parent)
    win.set_default_size(640, 420)
    win.set_border_width(12)

    vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    win.add(vb)

    top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    flt = Gtk.Entry()
    flt.set_placeholder_text("Filtrar por puerto o proceso (ej. 3000, python, node)...")
    btn_ref = Gtk.Button(label="↻ Actualizar")
    btn_kill = Gtk.Button(label="✕ Liberar puerto (Kill PID)")
    top.pack_start(flt, True, True, 0)
    top.pack_start(btn_ref, False, False, 0)
    top.pack_start(btn_kill, False, False, 0)
    vb.pack_start(top, False, False, 0)

    store = Gtk.ListStore(str, str, str, str)
    tree = Gtk.TreeView(model=store)
    for idx, title in enumerate(["Puerto", "Dirección / Proto", "PID", "Proceso"]):
        col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=idx)
        col.set_resizable(True)
        col.set_expand(idx in (1, 3))
        tree.append_column(col)

    sw = Gtk.ScrolledWindow()
    sw.add(tree)
    vb.pack_start(sw, True, True, 0)

    status = Gtk.Label(label="", xalign=0)
    vb.pack_end(status, False, False, 0)

    all_rows: list[tuple[str, str, str, str]] = []

    def apply_filter(*_a):
        q = flt.get_text().strip().lower()
        store.clear()
        for r in all_rows:
            if not q or any(q in c.lower() for c in r):
                store.append(list(r))

    def refresh(*_a):
        status.set_text("Escaneando puertos...")

        def worker():
            data = list_listening_ports()

            def done():
                nonlocal all_rows
                all_rows = data
                apply_filter()
                status.set_text(f"{len(data)} puertos en escucha.")
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def on_kill(_b):
        sel = tree.get_selection()
        model, it = sel.get_selected()
        if not it:
            return
        port, _, pid_s, proc = [model.get_value(it, i) for i in range(4)]
        if not pid_s.isdigit():
            status.set_text("No se detectó PID para este puerto (requiere permisos de root o es socket del kernel).")
            return
        dlg = Gtk.MessageDialog(
            transient_for=win,
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"¿Terminar proceso {proc} (PID {pid_s}) en puerto {port}?",
        )
        resp = dlg.run()
        dlg.destroy()
        if resp == Gtk.ResponseType.OK:
            try:
                os.kill(int(pid_s), signal.SIGTERM)
                status.set_text(f"Señal SIGTERM enviada a PID {pid_s}.")
                GLib.timeout_add(400, lambda: (refresh(), False)[-1])
            except Exception as exc:
                status.set_text(f"Error: {exc}")

    flt.connect("changed", apply_filter)
    btn_ref.connect("clicked", refresh)
    btn_kill.connect("clicked", on_kill)
    win.show_all()
    refresh()
    return win
