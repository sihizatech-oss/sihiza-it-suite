# Contributing to Sihiza IT Suite / Contribuir a Sihiza IT Suite

Thank you for helping improve **Sihiza IT Suite**! Contributions—new lightweight modules, distro support (`apt`/`dnf`/`pacman`), bug fixes, and docs—are welcome.

1. Fork the repository and create a branch from `main` (`feat/...` or `fix/...`).
2. Verify syntax and unit tests before opening a PR:
   ```bash
   python3 -m py_compile src/sihiza_suite/*.py src/sihiza_suite/modules/*.py
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```
3. Never include private IPs, credentials, tokens, or local config files.
