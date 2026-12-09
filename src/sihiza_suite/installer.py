from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .os_detect import SystemProfile
from .registry import SuiteTool

APPS_DIR = Path.home() / ".local" / "share" / "sihiza-suite" / "apps"
BIN_DIR = Path.home() / ".local" / "bin"
STATE_FILE = Path.home() / ".config" / "sihiza-suite" / "modules.json"


def _load_enabled_modules() -> set[str]:
    if not STATE_FILE.is_file():
        return {"sihiza-portguard", "sihiza-docklens", "sihiza-diskpulse", "sihiza-quickssh"}
    try:
        return set(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("enabled", []))
    except Exception:
        return set()


def _save_enabled_modules(mods: set[str]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({"enabled": sorted(mods)}, indent=2), encoding="utf-8")


@dataclass
class ToolRuntimeState:
    installed: bool
    running: bool
    binary_path: str | None


def _resolve_binary(binary_name: str) -> str | None:
    found = shutil.which(binary_name)
    if found:
        return found
    local_bin = BIN_DIR / binary_name
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)
    return None


def inspect_tool_state(tool: SuiteTool) -> ToolRuntimeState:
    if tool.status == "builtin":
        en = tool.id in _load_enabled_modules()
        return ToolRuntimeState(installed=en, running=en, binary_path="builtin")
    bin_path = _resolve_binary(tool.binary_name)
    installed = bin_path is not None
    running = False
    if tool.service_name and shutil.which("systemctl"):
        try:
            r = subprocess.run(
                ["systemctl", "--user", "is-active", "--quiet", tool.service_name],
                timeout=2,
            )
            running = r.returncode == 0
        except Exception:
            running = False
    elif installed:
        try:
            r = subprocess.run(["pgrep", "-f", tool.binary_name], capture_output=True, timeout=2)
            running = r.returncode == 0
        except Exception:
            running = False
    return ToolRuntimeState(installed=installed, running=running, binary_path=bin_path)


def missing_system_deps(tool: SuiteTool, profile: SystemProfile) -> list[str]:
    if profile.pkg_manager == "apt" and tool.deps_apt:
        missing = []
        for pkg in tool.deps_apt:
            r = subprocess.run(["dpkg", "-s", pkg], capture_output=True)
            if r.returncode != 0:
                missing.append(pkg)
        return missing
    if profile.pkg_manager == "dnf" and tool.deps_dnf:
        return [p for p in tool.deps_dnf if subprocess.run(["rpm", "-q", p], capture_output=True).returncode != 0]
    if profile.pkg_manager == "pacman" and tool.deps_pacman:
        return [p for p in tool.deps_pacman if subprocess.run(["pacman", "-Qi", p], capture_output=True).returncode != 0]
    return []


def _build_pkg_install_cmd(pkg_manager: str, pkgs: list[str]) -> list[str] | None:
    if not pkgs:
        return None
    elevate = ["pkexec"] if shutil.which("pkexec") else (["sudo", "-n"] if shutil.which("sudo") else [])
    if pkg_manager == "apt":
        return [*elevate, "apt-get", "install", "-y", *pkgs]
    if pkg_manager == "dnf":
        return [*elevate, "dnf", "install", "-y", *pkgs]
    if pkg_manager == "pacman":
        return [*elevate, "pacman", "-S", "--noconfirm", *pkgs]
    return None


def install_or_update_tool(
    tool: SuiteTool,
    profile: SystemProfile,
    on_progress: Callable[[float, str], None] | None = None,
    on_log: Callable[[str], None] | None = None,
) -> tuple[bool, str]:
    def prog(val: float, msg: str) -> None:
        if on_progress:
            on_progress(val, msg)
        if on_log:
            on_log(msg)

    if tool.status == "builtin":
        mods = _load_enabled_modules()
        mods.add(tool.id)
        _save_enabled_modules(mods)
        prog(1.0, f"{tool.name} activado.")
        return True, f"{tool.name} activado y listo."
    try:
        prog(0.1, f"[{tool.name}] Verificando dependencias ({profile.pkg_manager})...")
        missing = missing_system_deps(tool, profile)
        if missing:
            cmd = _build_pkg_install_cmd(profile.pkg_manager, missing)
            if not cmd:
                return False, f"Faltan paquetes del sistema: {', '.join(missing)}"
            prog(0.2, f"Instalando dependencias: {', '.join(missing)}")
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                return False, (r.stderr or r.stdout or "Error instalando dependencias").strip()[:160]

        APPS_DIR.mkdir(parents=True, exist_ok=True)
        app_dir = APPS_DIR / tool.id
        if (app_dir / ".git").is_dir():
            prog(0.45, f"Actualizando {tool.name} desde GitHub...")
            r = subprocess.run(["git", "-C", str(app_dir), "pull", "--ff-only"], capture_output=True, text=True)
        else:
            if app_dir.exists():
                shutil.rmtree(app_dir)
            prog(0.45, f"Descargando {tool.name} ({tool.repo_url})...")
            r = subprocess.run(["git", "clone", "--depth", "1", tool.repo_url, str(app_dir)], capture_output=True, text=True)
        if r.returncode != 0:
            return False, (r.stderr or r.stdout or "Error descargando desde GitHub").strip()[:160]

        inst_sh = app_dir / "install.sh"
        if inst_sh.is_file():
            prog(0.75, f"Ejecutando instalador de {tool.name}...")
            r2 = subprocess.run(["bash", str(inst_sh)], cwd=str(app_dir), capture_output=True, text=True)
            if r2.returncode != 0:
                return False, (r2.stderr or r2.stdout or "Error en install.sh").strip()[:160]

        if tool.service_name and profile.has_systemd_user:
            prog(0.9, f"Activando servicio {tool.service_name}...")
            subprocess.run(["systemctl", "--user", "daemon-reload"], capture_output=True)
            subprocess.run(["systemctl", "--user", "enable", "--now", tool.service_name], capture_output=True)
            subprocess.run(["systemctl", "--user", "restart", tool.service_name], capture_output=True)

        prog(1.0, f"{tool.name} instalado y funcionando.")
        return True, f"{tool.name} listo y activo."
    except Exception as exc:
        return False, str(exc)[:160]


def start_tool(tool: SuiteTool) -> tuple[bool, str]:
    if tool.service_name and shutil.which("systemctl"):
        r = subprocess.run(["systemctl", "--user", "start", tool.service_name], capture_output=True, text=True)
        if r.returncode == 0:
            return True, f"{tool.name} iniciado."
        return False, (r.stderr or "Error al iniciar servicio").strip()[:120]
    bp = _resolve_binary(tool.binary_name)
    if bp:
        subprocess.Popen([bp], start_new_session=True)
        return True, f"{tool.name} iniciado."
    return False, "Binario no encontrado."


def stop_tool(tool: SuiteTool) -> tuple[bool, str]:
    if tool.service_name and shutil.which("systemctl"):
        r = subprocess.run(["systemctl", "--user", "stop", tool.service_name], capture_output=True, text=True)
        return (r.returncode == 0), (r.stderr or f"{tool.name} detenido.").strip()[:120]
    subprocess.run(["pkill", "-f", tool.binary_name], capture_output=True)
    return True, f"{tool.name} detenido."


def open_tool(tool: SuiteTool) -> tuple[bool, str]:
    bp = _resolve_binary(tool.binary_name)
    if not bp:
        return False, "Herramienta no instalada."
    subprocess.Popen([bp, *tool.launch_args], start_new_session=True)
    return True, f"Abriendo {tool.name}..."


def uninstall_tool(tool: SuiteTool) -> tuple[bool, str]:
    if tool.status == "builtin":
        mods = _load_enabled_modules()
        mods.discard(tool.id)
        _save_enabled_modules(mods)
        return True, f"{tool.name} desactivado."
    if tool.service_name and shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "disable", "--now", tool.service_name], capture_output=True)
    app_dir = APPS_DIR / tool.id
    uninst = app_dir / "uninstall.sh"
    if uninst.is_file():
        subprocess.run(["bash", str(uninst)], cwd=str(app_dir), capture_output=True)
    if app_dir.exists():
        shutil.rmtree(app_dir, ignore_errors=True)
    return True, f"{tool.name} desinstalado."
