<p align="center">
  <img src="assets/banner.svg" alt="Sihiza IT Suite Banner" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.0.0-1B75BC?style=for-the-badge" alt="Version"/>
  <img src="https://img.shields.io/badge/Linux-GTK3%20%7C%20Wayland%20%7C%20X11-0B2C5D?style=for-the-badge&logo=linux&logoColor=white" alt="Linux"/>
  <img src="https://img.shields.io/badge/Python-3.10%2B-1B75BC?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/License-MIT-38BDF8?style=for-the-badge" alt="License"/>
</p>

<p align="center">
  <strong>OS-aware Linux IT Toolbox &amp; background launcher for lightweight open-source tools.</strong><br/>
  Zero telemetry. Lazy-loaded modules. One unified interface.
</p>

---

## Why Sihiza IT Suite?

Managing separate Linux utilities one by one wastes time and RAM. **Sihiza IT Suite** automatically detects your distribution, package manager (`apt` / `dnf` / `pacman`), desktop environment (`COSMIC`, `GNOME`, `KDE`), and display server (`Wayland` / `X11`) so you can install, launch, update, start/stop, and remove lightweight IT tools from one clean launcher.

---

## Included Tools

- **Sihiza HUD** *(GitHub App)* — Minimalist desktop, root-cause network/ISP (`Wi-Fi` / `Ethernet` / `DNS`), and cloud monitor (`sihizatech-oss/sihiza-hud`). Installs & runs in the background via `systemd --user`.
- **Sihiza PortGuard** *(Built-in, Lazy-Loaded)* — Live listening port inspector (`ss -tulnp`) with instant search and 1-click process release.
- **Sihiza DockLens** *(Built-in, Lazy-Loaded)* — Lightweight local Docker container & log manager without Docker Desktop.
- **Sihiza DiskPulse** *(Built-in, Lazy-Loaded)* — Safe developer SSD cleaner (`node_modules`, `.venv`, `venv`, `target`, `__pycache__`).
- **Sihiza QuickSSH** *(Built-in, Lazy-Loaded)* — Reads `~/.ssh/config`, probes port `22` live, and opens SSH sessions in 1 click.

---

## Installation

### 1. One-Line Install (Debian / Ubuntu / Pop!_OS / Mint)
```bash
curl -fsSL https://raw.githubusercontent.com/sihizatech-oss/sihiza-it-suite/main/scripts/install-online.sh | bash
```

### 2. `.deb` Package (Debian / Ubuntu / Pop!_OS)
Download `sihiza-it-suite_1.0.0_all.deb` from [Releases](https://github.com/sihizatech-oss/sihiza-it-suite/releases):
```bash
sudo apt install ./sihiza-it-suite_1.0.0_all.deb
sihiza-suite
```

### 3. From Source
```bash
git clone https://github.com/sihizatech-oss/sihiza-it-suite.git
cd sihiza-it-suite
./install.sh
sihiza-suite
```

---

## Support the Project / Apoya el proyecto

**English:**  
I build open, lightweight tools like **Sihiza IT Suite** and **Sihiza HUD** to give developers and sysadmins simple, telemetry-free utilities for everyday work. I am building this independent path while working hard to pay off personal debts and achieve stability for my family. If this toolbox saves you time, any contribution — no matter how small — directly supports ongoing maintenance and new open-source tools.

**Español:**  
Desarrollo herramientas abiertas y ligeras como **Sihiza IT Suite** y **Sihiza HUD** para aportar software sencillo, útil y sin telemetría para el día a día. Estoy construyendo este camino independiente mientras trabajo para saldar deudas personales y alcanzar tranquilidad para mi familia. Si esta suite te ahorra tiempo, cualquier aporte me ayuda directamente a mantenerla viva y crear más utilidades para la comunidad.

Use the **♡ Sponsor** button at the top of the repository to support the project, or directly via:
- **Ko-fi:** [ko-fi.com/sihiza](https://ko-fi.com/sihiza)
- **PayPal:** [paypal.me/paypaluyo](https://paypal.me/paypaluyo)

---

## License

MIT — see [LICENSE](LICENSE).
