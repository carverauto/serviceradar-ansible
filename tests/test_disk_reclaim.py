"""Tests for linux_disk_reclaim and proxmox_zfs_discard playbooks and helpers."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import io
import json
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
HELPER_PATH = (
    REPO_ROOT
    / "roles"
    / "proxmox_zfs_discard"
    / "files"
    / "proxmox-zfs-discard-reclaim"
)


def load_helper_module():
    loader = importlib.machinery.SourceFileLoader("proxmox_zfs_discard_reclaim", str(HELPER_PATH))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class DiskReclaimPlaybookContractTests(unittest.TestCase):
    def test_root_playbooks_follow_awx_limit_and_serial_contract(self) -> None:
        expectations = {
            "reclaim-linux-disk-space.yml": ("linux_disk_reclaim", "linux_disk_reclaim_serial"),
            "reclaim-proxmox-zfs-discard.yml": ("proxmox_zfs_discard", "proxmox_zfs_discard_serial"),
        }
        for filename, (role_name, serial_var) in expectations.items():
            plays = yaml.safe_load((REPO_ROOT / filename).read_text(encoding="utf-8"))
            self.assertEqual(len(plays), 1, filename)
            play = plays[0]
            self.assertEqual(play["hosts"], "{{ target_hosts | default('all') }}")
            self.assertEqual(play["serial"], f"{{{{ {serial_var} | default(1) }}}}")
            self.assertIs(play["become"], True)
            self.assertEqual(play["roles"], [{"role": role_name}])

    def test_role_argument_specs_match_defaults(self) -> None:
        for role_name in ("linux_disk_reclaim", "proxmox_zfs_discard"):
            role_dir = REPO_ROOT / "roles" / role_name
            defaults = yaml.safe_load((role_dir / "defaults" / "main.yml").read_text(encoding="utf-8"))
            arg_specs = yaml.safe_load((role_dir / "meta" / "argument_specs.yml").read_text(encoding="utf-8"))
            spec_options = arg_specs["argument_specs"]["main"]["options"]
            self.assertEqual(set(defaults.keys()), set(spec_options.keys()), role_name)


class ProxmoxZfsDiscardHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.helper = load_helper_module()

    def test_parse_zpool_list(self) -> None:
        sample = "rpool\t1594291860275\t595926777856\t998365082419\t37%\n"
        pools = self.helper.parse_zpool_list(sample)
        self.assertEqual(
            pools,
            {
                "rpool": {
                    "size_bytes": 1594291860275,
                    "alloc_bytes": 595926777856,
                    "free_bytes": 998365082419,
                    "cap_pct": 37,
                }
            },
        )

    def test_parse_running_vms_filters_stopped(self) -> None:
        sample = (
            "      VMID NAME                 STATUS     MEM(MB)    BOOTDISK(GB) PID\n"
            "       101 worker-a             running    16384            200.00 1234\n"
            "       102 stopped-vm           stopped    8192             100.00 0\n"
        )
        self.assertEqual(self.helper.parse_running_vms(sample), [{"vmid": 101, "name": "worker-a"}])

    def test_parse_vm_disks_skips_cloudinit_and_cdrom(self) -> None:
        cfg = (
            "boot: order=scsi0\n"
            "ide2: local-zfs:vm-101-cloudinit,media=cdrom\n"
            "scsi0: local-zfs:vm-101-disk-0,iothread=1,size=200G\n"
            "scsi1: local-zfs:vm-101-cloudinit,media=cdrom\n"
            "virtio0: local-zfs:vm-101-disk-1,discard=on,size=50G\n"
        )
        self.assertEqual(
            self.helper.parse_vm_disks(cfg),
            {
                "scsi0": "local-zfs:vm-101-disk-0,iothread=1,size=200G",
                "virtio0": "local-zfs:vm-101-disk-1,discard=on,size=50G",
            },
        )

    def test_add_discard_to_spec_is_idempotent_and_overrides_ignore(self) -> None:
        self.assertEqual(
            self.helper.add_discard_to_spec("local-zfs:vm-101-disk-0,iothread=1,size=200G"),
            "local-zfs:vm-101-disk-0,iothread=1,size=200G,discard=on",
        )
        self.assertEqual(
            self.helper.add_discard_to_spec("local-zfs:vm-101-disk-0,discard=ignore,size=200G"),
            "local-zfs:vm-101-disk-0,discard=on,size=200G",
        )

    def test_main_audit_enable_and_trim_flows(self) -> None:
        qm_list = (
            "      VMID NAME      STATUS   MEM(MB) BOOTDISK(GB) PID\n"
            "       101 worker-a  running  16384   200.00       1111\n"
            "       102 worker-b  running  16384   200.00       2222\n"
            "       103 worker-c  running  16384   200.00       3333\n"
        )
        configs = {
            "101": "scsi0: local-zfs:vm-101-disk-0,discard=on,iothread=1,size=200G\n",
            "102": "scsi0: local-zfs:vm-102-disk-0,discard=on,iothread=1,size=200G\n",
            "103": "scsi0: local-zfs:vm-103-disk-0,iothread=1,size=200G\n",
        }
        calls: list[list[str]] = []

        def fake_run_cmd(argv: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
            calls.append(argv)
            if argv[:2] == ["zpool", "list"]:
                return subprocess.CompletedProcess(
                    argv, 0, "rpool\t1000\t400\t600\t40%\n", ""
                )
            if argv == ["qm", "list"]:
                return subprocess.CompletedProcess(argv, 0, qm_list, "")
            if argv[:2] == ["qm", "config"]:
                return subprocess.CompletedProcess(argv, 0, configs[argv[2]], "")
            if argv[:2] == ["qm", "set"]:
                return subprocess.CompletedProcess(argv, 0, "", "")
            if argv[:3] == ["qm", "guest", "exec"]:
                payload = json.dumps({"exitcode": 0, "exited": 1, "out-data": "/: 10 GiB (10737418240 bytes) trimmed on /dev/sda\n"})
                return subprocess.CompletedProcess(argv, 0, payload, "")
            raise AssertionError(f"Unexpected command: {argv}")

        def fake_live(vmid: int, _disks: dict[str, str]) -> set[str]:
            # 101 has live discard; 102 has config discard pending reboot; 103 has none.
            return {"scsi0"} if vmid == 101 else set()

        buf = io.StringIO()
        with (
            mock.patch.object(self.helper, "run_cmd", side_effect=fake_run_cmd),
            mock.patch.object(self.helper, "qemu_live_discard_disks", side_effect=fake_live),
            redirect_stdout(buf),
        ):
            rc = self.helper.main(["--enable-config", "--run-guest-fstrim"])

        self.assertEqual(rc, 0)
        report = json.loads(buf.getvalue())
        self.assertTrue(report["changed"])
        self.assertEqual(report["vms_audited"], 3)
        self.assertEqual(len(report["vms_trimmed"]), 1)
        self.assertEqual(report["vms_trimmed"][0]["vmid"], 101)
        self.assertEqual(len(report["vms_config_updated"]), 1)
        self.assertEqual(report["vms_config_updated"][0]["vmid"], 103)
        self.assertEqual(
            report["vms_pending_reboot"],
            [
                {"vmid": 102, "name": "worker-b", "disks": ["scsi0"]},
                {"vmid": 103, "name": "worker-c", "disks": ["scsi0"]},
            ],
        )
        self.assertIn(
            ["qm", "set", "103", "--scsi0", "local-zfs:vm-103-disk-0,iothread=1,size=200G,discard=on"],
            calls,
        )


if __name__ == "__main__":
    unittest.main()
