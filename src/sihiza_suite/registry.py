from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, field


DEFAULT_REGISTRY_URL = (
    "https://raw.githubusercontent.com/sihizatech-oss/sihiza-it-suite/main/registry.json"
)


@dataclass
class SuiteTool:
    id: str
    name: str
    tagline: str
    description: str
    category: str
    version: str
    repo_url: str
    binary_name: str
    service_name: str = ""
    launch_args: list[str] = field(default_factory=list)
    deps_apt: list[str] = field(default_factory=list)
    deps_dnf: list[str] = field(default_factory=list)
    deps_pacman: list[str] = field(default_factory=list)
    status: str = "available"  # available | coming_soon
    icon: str = "utilities-system-monitor"


BUILTIN_TOOLS: list[SuiteTool] = [
    SuiteTool(
        id="sihiza-hud",
        name="Sihiza HUD",
        tagline="Monitor de escritorio, red, ISP y servidores",
        description=(
            "Monitor minimalista GTK 3 / Wayland LayerShell con árbol de causa raíz "
            "(Wi-Fi/Cable, Router, DNS, ISP), templates Zabbix acumulables y alertas sin spam."
        ),
        category="Monitoring",
        version="1.0.0",
        repo_url="https://github.com/sihizatech-oss/sihiza-hud.git",
        binary_name="sihiza-hud",
        service_name="sihiza-hud.service",
        launch_args=["--settings"],
        deps_apt=[
            "python3-gi",
            "gir1.2-gtk-3.0",
            "gir1.2-gtklayershell-0.1",
            "gir1.2-ayatanaappindicator3-0.1",
            "libnotify-bin",
        ],
        deps_dnf=["python3-gobject", "gtk3", "gtk-layer-shell", "libappindicator-gtk3", "libnotify"],
        deps_pacman=["python-gobject", "gtk3", "gtk-layer-shell", "libayatana-appindicator", "libnotify"],
        status="available",
        icon="utilities-system-monitor",
    ),
    SuiteTool(
        id="sihiza-portguard",
        name="Sihiza PortGuard",
        tagline="Visor y liberador de puertos locales en 1 clic",
        description="Identifica qué proceso ocupa cada puerto (:3000, :5432, :8000) y libera procesos colgados sin terminal.",
        category="Networking",
        version="0.1.0",
        repo_url="https://github.com/sihizatech-oss/sihiza-portguard.git",
        binary_name="sihiza-portguard",
        status="builtin",
        icon="network-wired",
    ),
    SuiteTool(
        id="sihiza-docklens",
        name="Sihiza DockLens",
        tagline="Gestor ligero de Docker y logs sin Docker Desktop",
        description="Inicia, detiene, inspecciona logs en vivo y limpia contenedores e imágenes locales en ~35 MB de RAM.",
        category="Containers",
        version="1.0.0",
        repo_url="https://github.com/sihizatech-oss/sihiza-docklens.git",
        binary_name="sihiza-docklens",
        status="builtin",
        icon="applications-system",
    ),
    SuiteTool(
        id="sihiza-diskpulse",
        name="Sihiza DiskPulse",
        tagline="Limpiador seguro de SSD para desarrolladores",
        description="Encuentra node_modules, .venv, target/ y cachés pesadas de Docker/pip/npm mostrando el espacio recuperable.",
        category="Storage",
        version="1.0.0",
        repo_url="https://github.com/sihizatech-oss/sihiza-diskpulse.git",
        binary_name="sihiza-diskpulse",
        status="builtin",
        icon="drive-harddisk",
    ),
    SuiteTool(
        id="sihiza-quickssh",
        name="Sihiza QuickSSH",
        tagline="Lanzador SSH y túneles desde bandeja",
        description="Acceso en 1 clic a tus servidores VPS/Linux con estado en vivo y túneles locales (-L).",
        category="Remote",
        version="1.0.0",
        repo_url="https://github.com/sihizatech-oss/sihiza-quickssh.git",
        binary_name="sihiza-quickssh",
        status="builtin",
        icon="utilities-terminal",
    ),
]


def load_registry(remote_url: str | None = None, timeout: float = 4.0) -> list[SuiteTool]:
    """Return built-in catalog, optionally merged with a remote GitHub registry.json."""
    tools = {t.id: t for t in BUILTIN_TOOLS}
    if remote_url:
        try:
            with urllib.request.urlopen(remote_url, timeout=timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            for item in raw.get("tools", []):
                tid = item.get("id")
                if not tid:
                    continue
                tools[tid] = SuiteTool(
                    id=tid,
                    name=item.get("name", tid),
                    tagline=item.get("tagline", ""),
                    description=item.get("description", ""),
                    category=item.get("category", "Utilities"),
                    version=item.get("version", "0.1.0"),
                    repo_url=item.get("repo_url", ""),
                    binary_name=item.get("binary_name", tid),
                    service_name=item.get("service_name", ""),
                    launch_args=list(item.get("launch_args", [])),
                    deps_apt=list(item.get("deps_apt", [])),
                    deps_dnf=list(item.get("deps_dnf", [])),
                    deps_pacman=list(item.get("deps_pacman", [])),
                    status=item.get("status", "available"),
                    icon=item.get("icon", "utilities-system-monitor"),
                )
        except Exception:
            pass
    return list(tools.values())
