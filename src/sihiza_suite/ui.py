from __future__ import annotations

import os
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from . import __app_name__, __version__
from .installer import (
    inspect_tool_state,
    install_or_update_tool,
    open_tool,
    start_tool,
    stop_tool,
    uninstall_tool,
)
from .os_detect import SystemProfile, detect_system_profile
from .registry import DEFAULT_REGISTRY_URL, SuiteTool, load_registry

CSS = """
window, .suite-root {
    background-color: #061326;
    color: #F8FAFC;
}
.suite-header {
    background: linear-gradient(135deg, #07172E, #0B2C5D);
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 14px;
    padding: 14px 18px;
}
.suite-title {
    font-size: 20px;
    font-weight: 800;
    color: #F8FAFC;
}
.suite-subtitle {
    font-size: 12px;
    color: #BAE6FD;
}
.tool-card {
    background-color: rgba(11, 44, 93, 0.45);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 12px;
    padding: 14px;
}
.tool-name {
    font-size: 15px;
    font-weight: 700;
    color: #F8FAFC;
}
.tool-tag {
    font-size: 12px;
    color: #7DD3FC;
}
.tool-desc {
    font-size: 12px;
    color: #CBD5E1;
}
.badge-active {
    color: #3FB950;
    font-weight: 700;
    font-size: 11px;
}
.badge-stopped {
    color: #E2A83B;
    font-weight: 700;
    font-size: 11px;
}
.badge-avail {
    color: #38BDF8;
    font-weight: 700;
    font-size: 11px;
}
.badge-soon {
    color: #94A3B8;
    font-size: 11px;
}
button.primary-btn {
    background: #1B75BC;
    color: #FFFFFF;
    border-radius: 8px;
    border: 1px solid #38BDF8;
    padding: 6px 12px;
    font-weight: 700;
}
button.primary-btn:hover {
    background: #2998E2;
}
button.ghost-btn {
    background: rgba(15, 23, 42, 0.7);
    color: #E2E8F0;
    border-radius: 8px;
    border: 1px solid rgba(148, 163, 184, 0.35);
    padding: 6px 10px;
}
"""


class SuiteWindow(Gtk.Window):
    def __init__(self) -> None:
        super().__init__(title=f"{__app_name__} v{__version__}")
        self.set_default_size(820, 620)
        self.set_border_width(14)
        self.get_style_context().add_class("suite-root")

        icon_path = Path(__file__).resolve().parent.parent.parent / "assets" / "sihiza-suite.svg"
        if icon_path.is_file():
            try:
                self.set_icon_from_file(str(icon_path))
            except Exception:
                pass

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.profile: SystemProfile = detect_system_profile()
        self.tools: list[SuiteTool] = load_registry(None)
        self._busy_ids: set[str] = set()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(root)

        # Header
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        hdr.get_style_context().add_class("suite-header")
        hdr_txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        t_lbl = Gtk.Label(label=f"{__app_name__}  v{__version__}", xalign=0)
        t_lbl.get_style_context().add_class("suite-title")
        self.os_lbl = Gtk.Label(label=f"SO detectado: {self.profile.summary_line}", xalign=0)
        self.os_lbl.get_style_context().add_class("suite-subtitle")
        hdr_txt.pack_start(t_lbl, False, False, 0)
        hdr_txt.pack_start(self.os_lbl, False, False, 0)
        hdr.pack_start(hdr_txt, True, True, 0)

        btn_sync = Gtk.Button(label="↻ Sincronizar catálogo")
        btn_sync.get_style_context().add_class("ghost-btn")
        btn_sync.connect("clicked", self._on_sync_registry)
        hdr.pack_end(btn_sync, False, False, 0)
        root.pack_start(hdr, False, False, 0)

        # Tools list
        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.cards_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sc.add(self.cards_box)
        root.pack_start(sc, True, True, 0)

        # Footer status
        self.status_lbl = Gtk.Label(label="Listo — selecciona una herramienta para instalar o administrar.", xalign=0)
        self.status_lbl.get_style_context().add_class("suite-subtitle")
        root.pack_end(self.status_lbl, False, False, 0)

        self._render_cards()
        self.connect("destroy", Gtk.main_quit)
        self.show_all()

    def _on_sync_registry(self, _b) -> None:
        self.status_lbl.set_text("Consultando catálogo en GitHub...")

        def worker():
            tools = load_registry(DEFAULT_REGISTRY_URL)
            GLib.idle_add(self._apply_registry, tools)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_registry(self, tools: list[SuiteTool]) -> bool:
        self.tools = tools
        self._render_cards()
        self.status_lbl.set_text(f"Catálogo actualizado ({len(tools)} herramientas).")
        return False

    def _render_cards(self) -> None:
        for ch in list(self.cards_box.get_children()):
            self.cards_box.remove(ch)

        for tool in self.tools:
            st = inspect_tool_state(tool)
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            card.get_style_context().add_class("tool-card")

            top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)

            title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            nlbl = Gtk.Label(label=f"{tool.name}  v{tool.version}", xalign=0)
            nlbl.get_style_context().add_class("tool-name")
            title_row.pack_start(nlbl, False, False, 0)

            if tool.status == "coming_soon":
                slbl = Gtk.Label(label="• Próximamente")
                slbl.get_style_context().add_class("badge-soon")
            elif st.running:
                slbl = Gtk.Label(label="● Activo")
                slbl.get_style_context().add_class("badge-active")
            elif st.installed:
                slbl = Gtk.Label(label="● Instalado (detenido)")
                slbl.get_style_context().add_class("badge-stopped")
            else:
                slbl = Gtk.Label(label="○ Disponible")
                slbl.get_style_context().add_class("badge-avail")
            title_row.pack_start(slbl, False, False, 0)
            info.pack_start(title_row, False, False, 0)

            tlbl = Gtk.Label(label=f"{tool.category} · {tool.tagline}", xalign=0)
            tlbl.get_style_context().add_class("tool-tag")
            info.pack_start(tlbl, False, False, 0)

            dlbl = Gtk.Label(label=tool.description, xalign=0)
            dlbl.set_line_wrap(True)
            dlbl.get_style_context().add_class("tool-desc")
            info.pack_start(dlbl, False, False, 0)
            top.pack_start(info, True, True, 0)

            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            actions.set_valign(Gtk.Align.CENTER)
            pbar = Gtk.ProgressBar()
            pbar.set_no_show_all(True)

            is_busy = tool.id in self._busy_ids
            if tool.status == "coming_soon":
                b_soon = Gtk.Button(label="Próximamente")
                b_soon.set_sensitive(False)
                b_soon.get_style_context().add_class("ghost-btn")
                actions.pack_end(b_soon, False, False, 0)
            elif not st.installed:
                b_inst = Gtk.Button(label="Instalando..." if is_busy else "⬇ Instalar")
                b_inst.set_sensitive(not is_busy)
                b_inst.get_style_context().add_class("primary-btn")
                b_inst.connect("clicked", lambda _b, tl=tool, pb=pbar: self._run_install(tl, pb))
                actions.pack_end(b_inst, False, False, 0)
            else:
                b_open = Gtk.Button(label="Abrir")
                b_open.get_style_context().add_class("primary-btn")
                b_open.connect("clicked", lambda _b, tl=tool: self._open_tool_ui(tl))
                actions.pack_start(b_open, False, False, 0)

                if tool.status != "builtin":
                    if st.running:
                        b_stop = Gtk.Button(label="⏹ Detener")
                        b_stop.get_style_context().add_class("ghost-btn")
                        b_stop.connect("clicked", lambda _b, tl=tool: self._run_simple(tl, stop_tool))
                        actions.pack_start(b_stop, False, False, 0)
                    else:
                        b_start = Gtk.Button(label="▶ Iniciar")
                        b_start.get_style_context().add_class("ghost-btn")
                        b_start.connect("clicked", lambda _b, tl=tool: self._run_simple(tl, start_tool))
                        actions.pack_start(b_start, False, False, 0)

                    b_upd = Gtk.Button(label="↻")
                    b_upd.set_tooltip_text("Actualizar desde GitHub")
                    b_upd.set_sensitive(not is_busy)
                    b_upd.get_style_context().add_class("ghost-btn")
                    b_upd.connect("clicked", lambda _b, tl=tool, pb=pbar: self._run_install(tl, pb))
                    actions.pack_start(b_upd, False, False, 0)

                b_rm = Gtk.Button(label="🗑")
                b_rm.set_tooltip_text("Desactivar" if tool.status == "builtin" else "Desinstalar")
                b_rm.set_sensitive(not is_busy)
                b_rm.get_style_context().add_class("ghost-btn")
                b_rm.connect("clicked", lambda _b, tl=tool: self._run_uninstall(tl))
                actions.pack_start(b_rm, False, False, 0)

            top.pack_end(actions, False, False, 0)
            card.pack_start(top, False, False, 0)
            card.pack_start(pbar, False, False, 0)
            self.cards_box.pack_start(card, False, False, 0)

        self.cards_box.show_all()

    def _run_install(self, tool: SuiteTool, pbar: Gtk.ProgressBar) -> None:
        if tool.id in self._busy_ids:
            return
        self._busy_ids.add(tool.id)
        pbar.show()
        pbar.set_fraction(0.05)

        def on_prog(frac: float, msg: str) -> None:
            GLib.idle_add(lambda: (pbar.set_fraction(frac), self.status_lbl.set_text(msg), False)[-1])

        def worker():
            ok, msg = install_or_update_tool(tool, self.profile, on_progress=on_prog)

            def done():
                self._busy_ids.discard(tool.id)
                self.status_lbl.set_text(msg if ok else f"Error: {msg}")
                self._render_cards()
                return False

            GLib.idle_add(done)

        threading.Thread(target=worker, daemon=True).start()

    def _open_tool_ui(self, tool: SuiteTool) -> None:
        if tool.id == "sihiza-portguard":
            from .modules.portguard import open_portguard_window

            open_portguard_window(self)
        elif tool.id == "sihiza-docklens":
            from .modules.docklens import open_docklens_window

            open_docklens_window(self)
        elif tool.id == "sihiza-diskpulse":
            from .modules.diskpulse import open_diskpulse_window

            open_diskpulse_window(self)
        elif tool.id == "sihiza-quickssh":
            from .modules.quickssh import open_quickssh_window

            open_quickssh_window(self)
        else:
            self._run_simple(tool, open_tool)

    def _run_simple(self, tool: SuiteTool, fn) -> None:
        def worker():
            ok, msg = fn(tool)
            GLib.idle_add(lambda: (self.status_lbl.set_text(msg if ok else f"Error: {msg}"), self._render_cards(), False)[-1])

        threading.Thread(target=worker, daemon=True).start()

    def _run_uninstall(self, tool: SuiteTool) -> None:
        dlg = Gtk.MessageDialog(
            transient_for=self,
            flags=Gtk.DialogFlags.MODAL,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"¿Desinstalar {tool.name}?",
        )
        resp = dlg.run()
        dlg.destroy()
        if resp == Gtk.ResponseType.OK:
            self._run_simple(tool, uninstall_tool)


def run_suite(_argv: list[str] | None = None) -> int:
    SuiteWindow()
    Gtk.main()
    return 0
