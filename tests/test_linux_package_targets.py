"""The Proxmox inventory contract forbids display-name fallback before setup."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml


class PackageTargets(unittest.TestCase):
    def test_resolution_before_first_connection(self):
        cases = [
            ("guest", {"ansible_host": "192.0.2.2"}, True, False),
            ("node", {"serviceradar_address_source": "none", "ansible_host": "192.0.2.2"}, False, False),
            ("pve", {"serviceradar_address_source": "plugin_default", "ansible_host": "192.0.2.1"}, False, True),
            ("missing", {}, False, False),
            ("blank", {"ansible_host": "  "}, False, False),
            ("static", {"ansible_host": "192.0.2.2"}, False, True),
        ]
        for name, variables, grouped, allowed in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                attempt = Path(directory) / "attempt"
                ssh = Path(directory) / "ssh"
                ssh.write_text('#!/bin/sh\ntouch "$ATTEMPT"\nexit 255\n')
                ssh.chmod(0o700)
                inventory = Path(directory) / "inventory.yml"
                hosts = {"canary": {"ansible_host": "192.0.2.3"}, name: variables}
                group = {"hosts": {name: {}}} if grouped else {"hosts": {"excluded": {}}}
                inventory.write_text(yaml.safe_dump({"all": {
                    "vars": {"ansible_connection": "ssh", "ansible_ssh_executable": str(ssh)},
                    "hosts": hosts,
                    "children": {"address_unresolved": group},
                }}, sort_keys=False))
                result = subprocess.run(
                    [sys.executable, "-m", "ansible.cli.playbook", "-i", str(inventory),
                     "--limit", f"canary,{name}", "--check", "upgrade-linux-packages.yml"],
                    cwd=Path(__file__).parent.parent,
                    env={**os.environ, "ATTEMPT": str(attempt), "ANSIBLE_NOCOLOR": "1"},
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                )
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertEqual(attempt.exists(), allowed, result.stdout)
                if not allowed:
                    self.assertIn(f"Unresolved Proxmox address for {name}", result.stdout)
