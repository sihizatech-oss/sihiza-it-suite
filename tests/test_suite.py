from __future__ import annotations

import os
import tempfile
import unittest

from sihiza_suite.installer import _build_pkg_install_cmd, inspect_tool_state
from sihiza_suite.os_detect import detect_system_profile
from sihiza_suite.registry import BUILTIN_TOOLS, load_registry


class SuiteTests(unittest.TestCase):
    def test_os_detect_parses_os_release(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write('NAME="Pop!_OS"\nPRETTY_NAME="Pop!_OS 24.04 LTS"\nID=pop\nID_LIKE="ubuntu debian"\nVERSION_ID="24.04"\n')
            p = f.name
        try:
            prof = detect_system_profile(p)
            self.assertEqual(prof.os_name, "Pop!_OS 24.04 LTS")
            self.assertEqual(prof.distro_id, "pop")
            self.assertEqual(prof.distro_like, ["ubuntu", "debian"])
        finally:
            os.unlink(p)

    def test_registry_and_pkg_command(self):
        tools = load_registry(None)
        ids = {t.id for t in tools}
        self.assertIn("sihiza-hud", ids)
        hud = next(t for t in BUILTIN_TOOLS if t.id == "sihiza-hud")
        st = inspect_tool_state(hud)
        self.assertIsInstance(st.installed, bool)
        cmd = _build_pkg_install_cmd("apt", ["python3-gi"])
        self.assertIsNotNone(cmd)
        self.assertIn("apt-get", cmd)

    def test_builtin_modules_helpers(self):
        from sihiza_suite.modules.diskpulse import scan_dev_caches
        from sihiza_suite.modules.portguard import list_listening_ports
        from sihiza_suite.modules.quickssh import parse_ssh_config

        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("Host demo\n  HostName 127.0.0.1\n  User dev\n  Port 2222\n")
            p = f.name
        try:
            hosts = parse_ssh_config(p)
            self.assertEqual(hosts[0]["alias"], "demo")
            self.assertEqual(hosts[0]["port"], 2222)
        finally:
            os.unlink(p)

        self.assertIsInstance(list_listening_ports(), list)
        self.assertIsInstance(scan_dev_caches(tempfile.gettempdir(), max_depth=1), list)


if __name__ == "__main__":
    unittest.main()
