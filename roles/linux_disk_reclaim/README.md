# linux_disk_reclaim

Prunes unused container images, optionally vacuums systemd journals, runs
`fstrim` to return freed blocks to thin-provisioned storage (ZFS, Ceph,
LVM-thin, NVMe), and enables `fstrim.timer` on Linux hosts and Kubernetes nodes.

## Intended use

Designed for recurring scheduled execution from ServiceRadar / AWX or on-demand
runs via the ServiceRadar CLI. Unused image pruning and `fstrim` do not stop
running containers or reboot the host, so the playbook can run safely on a
weekly schedule once thin-disk discard is active on the guest.

The root playbook `reclaim-linux-disk-space.yml` defaults to `serial: 1` so
image pruning and TRIM operations roll one host at a time without creating a
simultaneous storage I/O storm.

## Inputs

| Variable | Default | Purpose |
| --- | --- | --- |
| `target_hosts` | `all` | Keep `all` in AWX and pass an explicit host limit at launch. |
| `linux_disk_reclaim_serial` | `1` | Hosts processed per rolling batch (`1` or a percentage such as `"25%"`). |
| `linux_disk_reclaim_prune_container_images` | `true` | Prune unused images from detected container runtimes. |
| `linux_disk_reclaim_container_runtimes` | `["k3s", "crictl", "docker", "podman"]` | Runtimes checked for unused image pruning. |
| `linux_disk_reclaim_run_fstrim` | `true` | Run `fstrim --all --verbose` (or explicit mount points). |
| `linux_disk_reclaim_mount_points` | `[]` | Optional list of absolute mount paths to trim instead of `--all`. |
| `linux_disk_reclaim_enable_fstrim_timer` | `true` | Enable and start `fstrim.timer` when present. |
| `linux_disk_reclaim_vacuum_journal` | `false` | Opt-in `journalctl` vacuum before `fstrim`. |
| `linux_disk_reclaim_journal_vacuum_size` | `"500M"` | Size ceiling when journal vacuuming is enabled. |
| `linux_disk_reclaim_journal_vacuum_time` | `""` | Optional age retention (for example `"14d"`) when journal vacuuming is enabled. |
| `linux_disk_reclaim_fail_on_missing_discard` | `false` | Fail if any disk reports `DISC-GRAN=0` (hypervisor `discard=on` not live). |

## Check mode

Supports `--check`. Check mode inspects current disk usage, block-device
discard capability (`lsblk`), available container runtimes, and `fstrim.timer`
state without deleting images or running `fstrim`, and reports
`status: planned` with any `devices_without_discard`.
