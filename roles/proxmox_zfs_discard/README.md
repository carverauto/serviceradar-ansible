# proxmox_zfs_discard

Audits Proxmox VE thin-provisioned QEMU VM disks (`scsi*` / `virtio*`) for
`discard=on` in both VM configuration (`qm config`) and live QEMU processes
(`/proc/<pid>/cmdline`), optionally adds `discard=on` to VM configs, and runs
guest `fstrim -av` via QEMU Guest Agent (`qm guest exec`) on running VMs whose
QEMU process already has live discard enabled.

## Safety model

- Never reboots or stops VMs. Disks where `discard=on` is present in `qm config`
  but not yet live in the running QEMU process are reported in
  `vms_pending_reboot` so operators can schedule a graceful rolling restart
  (for example, cordoning and draining Kubernetes nodes first).
- Defaults to audit + trim only (`proxmox_zfs_discard_enable_config: false`).
  Set `proxmox_zfs_discard_enable_config: true` to add `discard=on` to disks
  that do not have it yet.
- Defaults to `serial: 1` so only one Proxmox VE host runs TRIM operations at a
  time.

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `target_hosts` | `all` | Keep `all` in AWX and pass an explicit Proxmox host limit. |
| `proxmox_zfs_discard_serial` | `1` | Proxmox VE hosts processed concurrently. |
| `proxmox_zfs_discard_vmids` | `[]` | Optional numeric VMID filter; empty processes all running VMs. |
| `proxmox_zfs_discard_enable_config` | `false` | Add `discard=on` via `qm set` for eligible disks missing it. |
| `proxmox_zfs_discard_run_guest_fstrim` | `true` | Run `fstrim -av` via `qm guest exec` on VMs with live `discard=on`. |
| `proxmox_zfs_discard_prune_k3s_images` | `false` | Opt-in `k3s crictl rmi --prune` via `qm guest exec` before `fstrim`. |
| `proxmox_zfs_discard_guest_exec_timeout` | `180` | Per-VM timeout in seconds for `qm guest exec`. |
| `proxmox_zfs_discard_fail_on_guest_exec_error` | `false` | Fail the host if QEMU Guest Agent fails on any eligible VM. |
| `proxmox_zfs_discard_helper_path` | `/usr/local/sbin/serviceradar-proxmox-zfs-discard` | Helper script path on the Proxmox host. |

## Check mode

Supports `--check`. If the helper script is not yet installed on the host in
check mode, the task runs the helper only when present (or installs it during a
non-check run); in check mode no `qm set` or `qm guest exec` mutations are made
and the report returns `status: planned`.
