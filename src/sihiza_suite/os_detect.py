from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass
class SystemProfile:
    os_name: str
    distro_id: str
    distro_like: list[str]
    version: str
    arch: str
    pkg_manager: str
    desktop: str
    display_server: str
    has_systemd_user: bool
    tools: dict[str, bool] = field(default_factory=dict)

    @property
    def summary_line(self) -> str:
        return f"{self.os_name} ({self.arch}) · {self.desktop} · {self.display_server} · {self.pkg_manager}"


def _parse_os_release(path: str = "/etc/os-release") -> dict[str, str]:
    data: dict[str, str] = {}
    if not os.path.isfile(path):
        return data
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return data


def detect_package_manager() -> str:
    for cmd, name in (
        ("apt-get", "apt"),
        ("dnf", "dnf"),
        ("pacman", "pacman"),
        ("zypper", "zypper"),
        ("apk", "apk"),
    ):
        if shutil.which(cmd):
            return name
    return "unknown"


def detect_system_profile(os_release_path: str = "/etc/os-release") -> SystemProfile:
    rel = _parse_os_release(os_release_path)
    os_name = rel.get("PRETTY_NAME") or rel.get("NAME") or platform.system()
    distro_id = (rel.get("ID") or "linux").lower()
    distro_like = [x.lower() for x in rel.get("ID_LIKE", "").split() if x]
    version = rel.get("VERSION_ID") or ""
    arch = platform.machine() or "x86_64"
    pkg_manager = detect_package_manager()

    desktop = os.environ.get("XDG_CURRENT_DESKTOP") or os.environ.get("DESKTOP_SESSION") or "Linux Desktop"
    if os.environ.get("WAYLAND_DISPLAY") or os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland":
        display_server = "Wayland"
    elif os.environ.get("DISPLAY"):
        display_server = "X11"
    else:
        display_server = "Headless"

    has_systemd = False
    if shutil.which("systemctl"):
        try:
            r = subprocess.run(["systemctl", "--user", "status"], capture_output=True, timeout=2)
            has_systemd = r.returncode in (0, 3)
        except Exception:
            has_systemd = False

    tools = {
        "git": bool(shutil.which("git")),
        "curl": bool(shutil.which("curl")),
        "docker": bool(shutil.which("docker")),
        "ssh": bool(shutil.which("ssh")),
        "pkexec": bool(shutil.which("pkexec")),
        "sudo": bool(shutil.which("sudo")),
    }

    return SystemProfile(
        os_name=os_name,
        distro_id=distro_id,
        distro_like=distro_like,
        version=version,
        arch=arch,
        pkg_manager=pkg_manager,
        desktop=desktop,
        display_server=display_server,
        has_systemd_user=has_systemd,
        tools=tools,
    )
