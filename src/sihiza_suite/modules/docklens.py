from __future__ import annotations

import shutil
import subprocess
import threading

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402


def list_containers() -> tuple[bool, list[tuple[str, str, str, str]]]:
    """Return (docker_ok, [(id, name, image, status), ...])."""
    if not shutil.which("docker"):
        return False, []
    try:
        r = subprocess.run(
            ["docker", "ps", "-a", "--format", "{{.ID}}|{{.Names}}|{{.Image}}|{{.Status}}"],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if r.returncode != 0:
            return False, []
        rows = []
        for line in r.stdout.splitlines():
            parts = line.split("|", 3)
            if len(parts) == 4:
                rows.append((parts[0], parts[1], parts[2], parts[3]))
        return True, rows
    except Exception:
        return False, []


def open_docklens_window(parent: Gtk.Window | None = None) -> Gtk.Window:
    win = Gtk.Window(title="Sihiza DockLens — Contenedores Docker")
    if parent:
        win.set_transient_for(parent)
    win.set_default_size(680, 440)
    win.set_border_width(12)

    vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    win.add(vb)

    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    btn_ref = Gtk.Button(label="↻ Actualizar")
    btn_start = Gtk.Button(label="▶ Iniciar")
    btn_stop = Gtk.Button(label="⏹ Detener")
    btn_restart = Gtk.Button(label="⟳ Reiniciar")
    btn_logs = Gtk.Button(label="📄 Logs")
    for b in (btn_ref, btn_start, btn_stop, btn_restart, btn_logs):
        bar.pack_start(b, False, False, 0)
    vb.pack_start(bar, False, False, 0)

    store = Gtk.ListStore(str, str, str, str)
    tree = Gtk.TreeView(model=store)
    for idx, title in enumerate(["ID", "Nombre", "Imagen", "Estado"]):
        col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=idx)
        col.set_resizable(True)
        col.set_expand(idx in (1, 3))
        tree.append_column(col)

    sw = Gtk.ScrolledWindow()
    sw.add(tree)
    vb.pack_start(sw, True, True, 0)

    status = Gtk.Label(label="", xalign=0)
    vb.pack_end(status, False, False, 0)

    def get_sel_name() -> str | None:
        sel = tree.get_selection()
        model, it = sel.get_selected()
        return model.get_value(it, 1) if it else None

    def refresh(*_a):
        status.set_text("Consultando Docker...")

        def worker():
            ok, rows = list_containers()

            def done():
                store.clear()
                for r in rows:
                    store.append(list(r))
                status.set_text(f"{len(rows)} contenedores." if ok else "Docker no disponible o sin permisos.")
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def run_action(action: str):
        name = get_sel_name()
        if not name:
            return
        status.set_text(f"Ejecutando docker {action} {name}...")

        def worker():
            r = subprocess.run(["docker", action, name], capture_output=True, text=True, timeout=15)
            msg = f"{action} {name}: OK" if r.returncode == 0 else (r.stderr or "Error").strip()[:100]
            GLib.idle_add(lambda: (status.set_text(msg), refresh(), False)[-1])

        threading.Thread(target=worker, daemon=True).start()

    def show_logs(_b):
        name = get_sel_name()
        if not name:
            return
        r = subprocess.run(["docker", "logs", "--tail", "80", name], capture_output=True, text=True, timeout=5)
        txt = (r.stdout or "") + (r.stderr or "")
        dlg = Gtk.Dialog(title=f"Logs — {name}", transient_for=win, flags=Gtk.DialogFlags.MODAL)
        dlg.add_button("Cerrar", Gtk.ResponseType.CLOSE)
        dlg.set_default_size(640, 420)
        tv = Gtk.TextView(editable=False, monospace=True)
        tv.get_buffer().set_text(txt or "(Sin logs)")
        sc = Gtk.ScrolledWindow()
        sc.add(tv)
        dlg.get_content_area().pack_start(sc, True, True, 0)
        dlg.show_all()
        dlg.run()
        dlg.destroy()

    btn_ref.connect("clicked", refresh)
    btn_start.connect("clicked", lambda _b: run_action("start"))
    btn_stop.connect("clicked", lambda _b: run_action("stop"))
    btn_restart.connect("clicked", lambda _b: run_action("restart"))
    btn_logs.connect("clicked", show_logs)
    win.show_all()
    refresh()
    return win
