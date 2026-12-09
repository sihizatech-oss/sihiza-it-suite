from __future__ import annotations

import os
import shutil
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

TARGET_DIRS = {"node_modules", ".venv", "venv", "target", "__pycache__", ".pytest_cache"}


def _dir_size_mb(path: Path) -> float:
    total = 0
    for root, _dirs, files in os.walk(path, followlinks=False):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total / (1024.0 * 1024.0)


def scan_dev_caches(base_dir: str, max_depth: int = 4) -> list[tuple[bool, str, str, float]]:
    """Scan base_dir for heavy dev cache/build folders without descending inside matches."""
    results: list[tuple[bool, str, str, float]] = []
    base = Path(base_dir).expanduser()
    if not base.is_dir():
        return results
    base_depth = len(base.parts)
    for root, dirs, _files in os.walk(base, followlinks=False):
        rp = Path(root)
        depth = len(rp.parts) - base_depth
        if depth >= max_depth:
            dirs[:] = []
            continue
        matched = [d for d in dirs if d in TARGET_DIRS]
        for d in matched:
            full = rp / d
            mb = _dir_size_mb(full)
            if mb >= 1.0:
                results.append((False, d, str(full), mb))
        dirs[:] = [d for d in dirs if d not in TARGET_DIRS and not d.startswith(".")]
    return sorted(results, key=lambda x: x[3], reverse=True)


def open_diskpulse_window(parent: Gtk.Window | None = None) -> Gtk.Window:
    win = Gtk.Window(title="Sihiza DiskPulse — Limpiador Dev")
    if parent:
        win.set_transient_for(parent)
    win.set_default_size(700, 440)
    win.set_border_width(12)

    vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    win.add(vb)

    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    e_path = Gtk.Entry(text=str(Path.home()))
    btn_scan = Gtk.Button(label="🔍 Escanear")
    btn_clean = Gtk.Button(label="🗑 Borrar seleccionados")
    bar.pack_start(e_path, True, True, 0)
    bar.pack_start(btn_scan, False, False, 0)
    bar.pack_start(btn_clean, False, False, 0)
    vb.pack_start(bar, False, False, 0)

    store = Gtk.ListStore(bool, str, str, str, float)
    tree = Gtk.TreeView(model=store)
    r_tog = Gtk.CellRendererToggle()
    r_tog.connect("toggled", lambda _r, p: store.set_value(store.get_iter(p), 0, not store.get_value(store.get_iter(p), 0)))
    tree.append_column(Gtk.TreeViewColumn("Sel", r_tog, active=0))
    for idx, title in enumerate(["Tipo", "Ruta", "Tamaño"]):
        col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=idx + 1)
        col.set_resizable(True)
        col.set_expand(idx == 1)
        tree.append_column(col)

    sw = Gtk.ScrolledWindow()
    sw.add(tree)
    vb.pack_start(sw, True, True, 0)

    status = Gtk.Label(label="Elige una carpeta de proyectos y pulsa Escanear.", xalign=0)
    vb.pack_end(status, False, False, 0)

    def on_scan(_b):
        p = e_path.get_text().strip()
        status.set_text("Escaneando carpetas pesadas...")

        def worker():
            items = scan_dev_caches(p)

            def done():
                store.clear()
                tot = 0.0
                for chk, kind, path_s, mb in items:
                    tot += mb
                    lbl = f"{mb / 1024:.2f} GB" if mb >= 1024 else f"{mb:.1f} MB"
                    store.append([chk, kind, path_s, lbl, mb])
                status.set_text(f"Encontradas {len(items)} carpetas ({tot / 1024:.2f} GB recuperables).")
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def on_clean(_b):
        targets = [(r[2], r[4]) for r in store if r[0]]
        if not targets:
            return
        tot_mb = sum(m for _, m in targets)
        dlg = Gtk.MessageDialog(
            transient_for=win,
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"¿Borrar {len(targets)} carpetas ({tot_mb:.1f} MB)? Esta acción es permanente.",
        )
        resp = dlg.run()
        dlg.destroy()
        if resp == Gtk.ResponseType.OK:
            for p_s, _ in targets:
                shutil.rmtree(p_s, ignore_errors=True)
            on_scan(None)

    btn_scan.connect("clicked", on_scan)
    btn_clean.connect("clicked", on_clean)
    win.show_all()
    return win
