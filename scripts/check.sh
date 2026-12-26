#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}"

python3 tests/validate_repository.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 -m py_compile \
  roles/proxmox_zfs_discard/files/proxmox-zfs-discard-reclaim \
  roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-activate \
  roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-metadata-digest \
  roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-policy-digest \
  roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-commit \
  scripts/awx_callback_credential_contract.py \
  scripts/content_digest.py \
  scripts/render_proxmox_address_compose.py \
  tests/test_awx_callback_credential_contract.py \
  tests/test_disk_reclaim.py \
  tests/test_linux_snmp_agent_role.py \
  tests/test_workflow_yaml_contract.py \
  tests/validate_repository.py
bash -n roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-rollback
if ! command -v shellcheck >/dev/null 2>&1; then
  echo "FAIL: shellcheck is required for repository shell gates" >&2
  exit 1
fi
shellcheck \
  roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-rollback \
  scripts/check.sh
python3 scripts/content_digest.py

if command -v yamllint >/dev/null 2>&1; then
  yamllint .
else
  echo "SKIP: yamllint is not installed" >&2
fi

if command -v ansible-lint >/dev/null 2>&1; then
  ansible-lint ${GITHUB_ACTIONS:+--offline}
else
  echo "SKIP: ansible-lint is not installed" >&2
fi

if command -v ansible-playbook >/dev/null 2>&1; then
  ansible-playbook -i 'localhost,' tests/windows_qga_path_contract.yml
  while IFS= read -r wrapper; do
    ansible-playbook --syntax-check -i 'localhost,' "${wrapper}"
  done < <(
    find . -maxdepth 1 -type f \
      \( -name 'remote-access-*.yml' -o -name 'install-*.yml' \
         -o -name 'reclaim-*.yml' -o -name 'qemu-guest-agent-*.yml' \
         -o -name 'upgrade-linux-packages.yml' -o -name 'ping.yml' \) \
      -print | sort
  )
else
  echo "SKIP: ansible-playbook is not installed" >&2
fi

if command -v molecule >/dev/null 2>&1; then
  molecule ${GITHUB_ACTIONS:+--base-config .github/molecule.yml} syntax -s windows_qga_static
else
  echo "SKIP: molecule is not installed" >&2
fi
