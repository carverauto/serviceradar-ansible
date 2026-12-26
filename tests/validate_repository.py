#!/usr/bin/env python3
"""Repository checks using the standard library and exact-pinned PyYAML."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shlex
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
IGNORED_DIRS = {".git", ".venv", ".ansible", ".cache", ".collections", ".molecule", "__pycache__"}
# Published examples use the RFC 5737 documentation ranges, never an address
# from a private (RFC 1918) network.
PRIVATE_ADDRESS = re.compile(
    r"(?<![0-9.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))"
    r"\.\d{1,3}\.\d{1,3}(?![0-9.])"
)

INTEGRATED_WRAPPERS = {
    "remote-access-integrated-preflight.yml": ("preflight", "present", "enroll"),
    "remote-access-integrated-stage.yml": ("stage", "present", "enroll"),
    "remote-access-integrated-overlap-stage.yml": ("stage", "present", "overlap"),
    "remote-access-integrated-retire-stage.yml": ("stage", "present", "retire"),
    "remote-access-integrated-absent-stage.yml": ("stage", "absent", "remove"),
    "remote-access-integrated-enroll-verify.yml": ("verify", "present", "enroll"),
    "remote-access-integrated-enroll-commit.yml": ("commit", "present", "enroll"),
    "remote-access-integrated-overlap-verify.yml": ("verify", "present", "overlap"),
    "remote-access-integrated-overlap-commit.yml": ("commit", "present", "overlap"),
    "remote-access-integrated-retire-verify.yml": ("verify", "present", "retire"),
    "remote-access-integrated-retire-commit.yml": ("commit", "present", "retire"),
    "remote-access-integrated-absent-verify.yml": ("verify", "absent", "remove"),
    "remote-access-integrated-absent-commit.yml": ("commit", "absent", "remove"),
}

WINDOWS_EE_VERSION_GUARD = re.compile(
    r"RUN\s+ansible-galaxy\s+collection\s+list\s+ansible\.windows\s*\|\s*"
    r"grep\s+(?:-Eq|-qE|-E\s+-q|-q\s+-E)\s+"
    r"(?:'(?P<single>[^']*)'|\"(?P<double>[^\"]*)\")"
)

WINDOWS_QGA_REQUIRED_FILES = {
    "install-qemu-guest-agent-windows.yml",
    "qemu-guest-agent-windows-preflight.yml",
    "docs/windows-qemu-guest-agent.md",
    "examples/windows-qemu-guest-agent-inventory.yml",
    "roles/windows_qemu_guest_agent/README.md",
    "roles/windows_qemu_guest_agent/defaults/main.yml",
    "roles/windows_qemu_guest_agent/meta/argument_specs.yml",
    "roles/windows_qemu_guest_agent/meta/main.yml",
    "roles/windows_qemu_guest_agent/tasks/main.yml",
    "roles/windows_qemu_guest_agent/vars/main.yml",
    "molecule/windows_qga_static/molecule.yml",
    "molecule/windows_qga_static/converge.yml",
    "tests/windows_qga_path_contract.yml",
    "requirements.yml",
}

LINUX_TRUSTED_CA_REQUIRED_FILES = {
    "install-linux-trusted-ca.yml",
    "roles/linux_trusted_ca/README.md",
    "roles/linux_trusted_ca/defaults/main.yml",
    "roles/linux_trusted_ca/handlers/main.yml",
    "roles/linux_trusted_ca/meta/argument_specs.yml",
    "roles/linux_trusted_ca/meta/main.yml",
    "roles/linux_trusted_ca/tasks/apply_item.yml",
    "roles/linux_trusted_ca/tasks/main.yml",
    "roles/linux_trusted_ca/tasks/validate_item.yml",
    "roles/linux_trusted_ca/tasks/validate_shape.yml",
}

PROXMOX_INVENTORY_REQUIRED_FILES = {
    "inventory/proxmox.proxmox.yml",
    "docs/proxmox-dynamic-inventory.md",
    "scripts/render_proxmox_address_compose.py",
    "collections/requirements.yml",
    "awx/credential-types/proxmox-api-token-ca/v1/inputs.json",
    "awx/credential-types/proxmox-api-token-ca/v1/injectors.json",
}

FLEET_SSH_REQUIRED_FILES = {
    "install-fleet-ssh-ca.yml",
    "install-fleet-ssh-known-hosts.yml",
    "docs/fleet-ssh-ca-enrollment.md",
    "examples/fleet-ssh-ca-inventory.yml",
    "roles/fleet_ssh_enroll/README.md",
    "roles/fleet_ssh_enroll/defaults/main.yml",
    "roles/fleet_ssh_enroll/handlers/main.yml",
    "roles/fleet_ssh_enroll/meta/argument_specs.yml",
    "roles/fleet_ssh_enroll/meta/main.yml",
    "roles/fleet_ssh_enroll/tasks/main.yml",
    "roles/fleet_ssh_enroll/tasks/validate.yml",
    "roles/fleet_ssh_enroll/tasks/enroll.yml",
    "roles/fleet_ssh_enroll/tasks/verify.yml",
    "roles/fleet_ssh_enroll/templates/60-serviceradar-user-ca.conf.j2",
}

LINUX_SNMP_AGENT_REQUIRED_FILES = {
    "install-linux-snmp-agent.yml",
    "awx/credential-types/linux-snmp-agent/v1/inputs.json",
    "awx/credential-types/linux-snmp-agent/v1/injectors.json",
    "roles/linux_snmp_agent/README.md",
    "roles/linux_snmp_agent/defaults/main.yml",
    "roles/linux_snmp_agent/handlers/main.yml",
    "roles/linux_snmp_agent/meta/argument_specs.yml",
    "roles/linux_snmp_agent/meta/main.yml",
    "roles/linux_snmp_agent/vars/main.yml",
    "roles/linux_snmp_agent/tasks/main.yml",
    "roles/linux_snmp_agent/tasks/validate.yml",
    "roles/linux_snmp_agent/tasks/present.yml",
    "roles/linux_snmp_agent/tasks/read_state.yml",
    "roles/linux_snmp_agent/tasks/configure.yml",
    "roles/linux_snmp_agent/tasks/source_filter.yml",
    "roles/linux_snmp_agent/tasks/firewall.yml",
    "roles/linux_snmp_agent/tasks/client_config.yml",
    "roles/linux_snmp_agent/tasks/v3_user.yml",
    "roles/linux_snmp_agent/tasks/verify.yml",
    "roles/linux_snmp_agent/tasks/absent.yml",
    "roles/linux_snmp_agent/templates/snmpd.conf.j2",
    "roles/linux_snmp_agent/templates/source-filter.conf.j2",
    "roles/linux_snmp_agent/templates/client-snmp.conf.j2",
    "molecule/linux_snmp_agent/molecule.yml",
    "molecule/linux_snmp_agent/prepare.yml",
    "molecule/linux_snmp_agent/converge.yml",
    "molecule/linux_snmp_agent/verify.yml",
    "molecule/linux_snmp_agent/tasks/expect_rejection.yml",
    "molecule/linux_snmp_agent/tasks/poll.yml",
    "molecule/linux_snmp_agent/tasks/poller_clients.yml",
    "molecule/linux_snmp_agent/vars/role_inputs.yml",
    "tests/test_linux_snmp_agent_role.py",
}

MOLECULE_DOCKER_SCENARIOS = ("preflight", "linux_snmp_agent")


def repository_files(pattern: str = "*"):
    for path in ROOT.rglob(pattern):
        if path.is_file() and not any(part in IGNORED_DIRS for part in path.parts):
            yield path


def load_unique_yaml(path: Path):
    """Load trusted repository YAML while rejecting duplicate mapping keys."""

    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_unique_mapping(loader, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as exc:
                raise AssertionError(f"unhashable YAML key in {path}") from exc
            if duplicate:
                raise AssertionError(f"duplicate YAML key in {path}: {key!r}")
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
        construct_unique_mapping,
    )
    with path.open(encoding="utf-8") as source:
        return yaml.load(source, Loader=UniqueKeyLoader)


def check_json() -> None:
    for path in repository_files("*.json"):
        with path.open(encoding="utf-8") as source:
            json.load(source)


def check_callback_response_schema() -> None:
    path = ROOT / "catalog/ssh-ca-bundle-response.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))

    if schema.get("$schema") != "http://json-schema.org/draft-07/schema#":
        raise AssertionError("callback response schema must use the supported draft-07 contract")
    if "$defs" in schema or "definitions" not in schema:
        raise AssertionError("callback response schema definitions are not draft-07 compatible")
    if "job_id" not in schema.get("required", []):
        raise AssertionError("callback response schema must require the AWX runtime job ID")
    if schema.get("properties", {}).get("job_id") != {"type": "integer", "minimum": 1}:
        raise AssertionError("callback response schema has an invalid AWX runtime job ID")
    if schema.get("properties", {}).get("targets", {}).get("items") != {
        "$ref": "#/definitions/target"
    }:
        raise AssertionError("callback response schema target reference is not canonical")


def check_wrappers() -> None:
    missing = sorted(name for name in INTEGRATED_WRAPPERS if not (ROOT / name).is_file())
    if missing:
        raise AssertionError(f"missing integrated wrappers: {missing}")
    for name, (phase, state, operation) in INTEGRATED_WRAPPERS.items():
        content = (ROOT / name).read_text(encoding="utf-8")
        if "ansible.builtin.import_playbook: playbooks/integrated.yml" not in content:
            raise AssertionError(f"integrated wrapper bypasses fixed entrypoint: {name}")
        literals = {
            f"SERVICERADAR_CALLBACK_PHASE') == '{phase}'",
            f"SERVICERADAR_CALLBACK_STATE') == '{state}'",
            f"SERVICERADAR_CALLBACK_OPERATION') == '{operation}'",
        }
        missing_literals = sorted(value for value in literals if value not in content)
        if missing_literals:
            raise AssertionError(f"wrapper intent is not literal in {name}: {missing_literals}")

    integrated = (ROOT / "playbooks/integrated.yml").read_text(encoding="utf-8")
    required_boundaries = {
        "Snapshot the exact AWX-limited host set without contacting targets",
        "Materialize every exact AWX host binding before callback",
        "connection: local",
        "Resolve and validate the callback exactly once on the AWX controller",
        "hosts: serviceradar_callback_targets",
    }
    missing = sorted(value for value in required_boundaries if value not in integrated)
    if missing:
        raise AssertionError(f"integrated controller/managed boundary missing: {missing}")
    if "serial:" in integrated:
        raise AssertionError("integrated callback must not repeat across serial batches")
    materialization = integrated.split(
        "- name: Materialize every exact AWX host binding before callback", 1
    )[1].split(
        "- name: Resolve and validate the callback exactly once on the AWX controller", 1
    )[0]
    if "delegate_to: localhost" not in materialization or "run_once:" in materialization:
        raise AssertionError(
            "AWX scope materialization must run locally once for every limited host"
        )

    callback = (ROOT / "roles/serviceradar_callback/tasks/main.yml").read_text(
        encoding="utf-8"
    )
    if callback.count("ansible.builtin.uri:") != 1:
        raise AssertionError("callback consumer must have exactly one HTTP invocation")
    for value in ("SERVICERADAR_CALLBACK_IDEMPOTENCY_KEY", "Idempotency-Key"):
        if value not in callback:
            raise AssertionError(f"callback idempotency boundary missing: {value}")
    for value in (
        "lookup('ansible.builtin.env', 'JOB_ID') is match('^[1-9][0-9]{0,18}$')",
        "job_id: \"{{ lookup('ansible.builtin.env', 'JOB_ID') | int }}\"",
        "sr_callback_response.json.get('job_id', 0)",
    ):
        if value not in callback:
            raise AssertionError(f"exact AWX runtime job binding missing: {value}")

    catalog = (ROOT / "catalog/remote-access-ssh-ca.yml").read_text(encoding="utf-8")
    if "awx_runtime_environment:\n      - JOB_ID" not in catalog:
        raise AssertionError("catalog must identify JOB_ID as AWX runtime state")
    custom_environment = catalog.split("custom_credential_environment:", 1)[1].split(
        "awx_runtime_environment:", 1
    )[0]
    if "JOB_ID" in custom_environment:
        raise AssertionError("JOB_ID must not be injected by the custom credential")
    for value in (
        "status_code: [200, 409]",
        "until: sr_callback_response.status | default(0) == 200",
        "timeout: 5",
        "retries: 30",
    ):
        if value not in callback:
            raise AssertionError(f"bounded callback retry contract missing: {value}")
    if "^(sr_ra_|sr_callback_|_sr_)" not in integrated:
        raise AssertionError("integrated host set lacks exhaustive reserved-prefix rejection")

    activation = (
        ROOT / "roles/remote_access_ssh_ca/files/serviceradar-ssh-ca-activate"
    ).read_text(encoding="utf-8")
    for primitive in ("fcntl.LOCK_EX", "renameat2", "ensure_before_deadline"):
        if primitive not in activation:
            raise AssertionError(f"atomic activation primitive missing: {primitive}")

    transition = (
        ROOT / "roles/remote_access_ssh_ca/tasks/validate_transition.yml"
    ).read_text(encoding="utf-8")
    for operation in ("enroll", "overlap", "retire"):
        if f"sr_ra_operation == '{operation}'" not in transition:
            raise AssertionError(f"CA delta gate missing for {operation}")


def check_no_private_material() -> None:
    forbidden = re.compile(
        r"-----BEGIN (?:OPENSSH|RSA|EC|DSA|ENCRYPTED) PRIVATE KEY-----|"
        r"ssh-ca export|serviceradar-cli.+ca",
        re.IGNORECASE,
    )
    findings: list[str] = []
    for path in repository_files():
        if path == Path(__file__):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if forbidden.search(content):
            findings.append(str(path.relative_to(ROOT)))
    if findings:
        raise AssertionError(f"private material/export pattern found: {findings}")


def check_windows_qga() -> None:
    missing = sorted(
        name for name in WINDOWS_QGA_REQUIRED_FILES if not (ROOT / name).is_file()
    )
    if missing:
        raise AssertionError(f"missing Windows QGA content: {missing}")

    wrapper = (ROOT / "install-qemu-guest-agent-windows.yml").read_text(
        encoding="utf-8"
    )
    for value in (
        "hosts: \"{{ target_hosts | default('all') }}\"",
        "role: windows_qemu_guest_agent",
        "gather_facts: true",
    ):
        if value not in wrapper:
            raise AssertionError(f"Windows QGA wrapper contract missing: {value}")

    preflight = (ROOT / "qemu-guest-agent-windows-preflight.yml").read_text(
        encoding="utf-8"
    )
    for value in (
        "gather_facts: false",
        "Win32_LogicalDisk",
        "DriveType=5",
        "Get-AuthenticodeSignature",
        "Get-FileHash",
        "authenticode_status",
        "allow_unsigned_pinned_iso",
        "sha256",
        "path",
    ):
        if value not in preflight:
            raise AssertionError(f"Windows QGA read-only preflight missing: {value}")
    for value in (
        "ansible.windows.win_package:",
        "ansible.windows.win_service:",
        "ansible.windows.win_reboot:",
        "ansible.windows.win_file:",
        "ansible.windows.win_get_url:",
    ):
        if value in preflight:
            raise AssertionError(f"Windows QGA preflight contains mutation: {value}")

    tasks = (ROOT / "roles/windows_qemu_guest_agent/tasks/main.yml").read_text(
        encoding="utf-8"
    )
    required_task_boundaries = {
        "windows_qemu_guest_agent_source != 'https'",
        "windows_qemu_guest_agent_source != 'mounted_iso'",
        "match('^https://[^/@?#]+",
        "match('^[A-Fa-f0-9]{64}$')",
        "ansible.windows.win_get_url:",
        "validate_certs: true",
        "checksum_algorithm: sha256",
        "ansible.windows.win_package:",
        "Get-AuthenticodeSignature",
        "windows_qemu_guest_agent_signature.output[0].status == 'Valid'",
        "['Valid', 'NotSigned']",
        "windows_qemu_guest_agent_signature_policy != 'require_valid'",
        "allow_unsigned_pinned_iso",
        "Win32_LogicalDisk",
        "drive_type | int == 5",
        "ansible.windows.win_reboot:",
        "ansible.windows.win_service:",
        "ansible.windows.win_service_info:",
        "windows_qemu_guest_agent_service_name == 'QEMU-GA'",
        "windows_qemu_guest_agent_binary.output[0].file_version",
        "qm agent <vmid> ping",
    }
    missing_boundaries = sorted(
        value for value in required_task_boundaries if value not in tasks
    )
    if missing_boundaries:
        raise AssertionError(
            f"Windows QGA security/readiness boundary missing: {missing_boundaries}"
        )

    forbidden_task_patterns = {
        "validate_certs: false",
        "verify_signature:",
        "ansible.windows.win_shell:",
        "ansible.windows.win_command:",
        "ansible.builtin.raw:",
        "ignore_errors: true",
        "url_username:",
        "url_password:",
        "/latest/",
    }
    present = sorted(value for value in forbidden_task_patterns if value in tasks)
    if present:
        raise AssertionError(f"unsafe Windows QGA task pattern present: {present}")

    galaxy = load_unique_yaml(ROOT / "galaxy.yml")
    requirements = load_unique_yaml(ROOT / "requirements.yml")
    execution_environment = load_unique_yaml(ROOT / "execution-environment.yml")
    if galaxy.get("dependencies", {}).get("ansible.windows") != ">=2.4.0,<3.0.0":
        raise AssertionError("collection must declare the supported ansible.windows range")
    windows_requirements = [
        entry
        for entry in requirements.get("collections", [])
        if "ansible.windows" in (entry if isinstance(entry, str) else str(entry.get("name", "")))
    ]
    if windows_requirements != [
        {
            "name": "https://github.com/ansible-collections/ansible.windows.git",
            "type": "git",
            "version": "0ca5d920b396387614c70cd8f4fef932e3b50ec7",
        }
    ]:
        raise AssertionError("AWX requires the reviewed ansible.windows 2.4.0 release commit")
    if execution_environment.get("images", {}).get("base_image", {}).get("name") != (
        "quay.io/ansible/awx-ee@sha256:d6fca88c8c26e143b1fc71cc60db3b0ee06c43cc46fd395e902dcec3dbc5af9b"
    ):
        raise AssertionError("Windows AWX execution environment must use the pinned AWX EE image")
    if execution_environment.get("dependencies", {}).get("galaxy") != "requirements.yml":
        raise AssertionError("Windows AWX execution environment must install requirements.yml")
    final_steps = execution_environment.get("additional_build_steps", {}).get("append_final")
    guard_patterns = [
        match.group("single") if match.group("single") is not None else match.group("double")
        for step in (final_steps if isinstance(final_steps, list) else [])
        if isinstance(step, str)
        for match in [WINDOWS_EE_VERSION_GUARD.fullmatch(step.strip())]
        if match
    ]

    def guard_accepts(pattern: str, listing: str) -> bool:
        return subprocess.run(
            ["grep", "-Eq", "--", pattern],
            input=listing,
            text=True,
            capture_output=True,
            check=False,
        ).returncode == 0

    if not any(
        all(
            guard_accepts(pattern, listing) == accepted
            for listing, accepted in (
                ("ansible.windows 2.4.0\n", True),
                # ansible-galaxy pads short versions to the width of "Version".
                ("ansible.windows 2.4.0  \n", True),
                ("ansible.windows 2.4.1\n", False),
                ("ansible.windows 2.4.0.post1\n", False),
                ("ansible.windows 3.0.0\n", False),
                ("community.windows 2.4.0\n", False),
                ("", False),
            )
        )
        for pattern in guard_patterns
    ):
        raise AssertionError("Windows AWX execution environment needs the ansible.windows 2.4.0 check")

    scenario = (ROOT / "molecule/windows_qga_static/converge.yml").read_text(
        encoding="utf-8"
    )
    for value in (
        "windows_qemu_guest_agent_source: https",
        "windows_qemu_guest_agent_source: mounted_iso",
        "qemu-ga-x86_64.msi",
    ):
        if value not in scenario:
            raise AssertionError(f"Windows QGA static scenario missing: {value}")

    guide = (ROOT / "docs/windows-qemu-guest-agent.md").read_text(encoding="utf-8")
    for value in (
        "QGA cannot bootstrap WinRM or OpenSSH",
        "qm set <vmid> --agent enabled=1",
        "vioserial",
        "ansible_connection: winrm",
        "ansible_connection: ssh",
        "Proxmox graphical console",
        "machine credential",
    ):
        if value not in guide:
            raise AssertionError(f"Windows QGA operator guidance missing: {value}")

    public_lab_leaks = []
    for path in WINDOWS_QGA_REQUIRED_FILES:
        content = (ROOT / path).read_text(encoding="utf-8")
        if PRIVATE_ADDRESS.search(content):
            public_lab_leaks.append(path)
    if public_lab_leaks:
        raise AssertionError(f"private lab target leaked into public content: {public_lab_leaks}")


def check_linux_trusted_ca() -> None:
    missing = sorted(
        name for name in LINUX_TRUSTED_CA_REQUIRED_FILES if not (ROOT / name).is_file()
    )
    if missing:
        raise AssertionError(f"missing Linux trusted CA content: {missing}")

    wrapper = (ROOT / "install-linux-trusted-ca.yml").read_text(encoding="utf-8")
    for value in (
        "hosts: \"{{ target_hosts | default('all') }}\"",
        "become: true",
        "role: linux_trusted_ca",
        "gather_facts: true",
    ):
        if value not in wrapper:
            raise AssertionError(f"Linux trusted CA wrapper contract missing: {value}")

    task_text = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in LINUX_TRUSTED_CA_REQUIRED_FILES
        if name.endswith((".yml", ".md"))
    )
    required = {
        "CA:TRUE",
        "sha256_fingerprint",
        "checksum_algorithm: sha256",
        "/usr/local/share/ca-certificates",
        "/etc/pki/ca-trust/source/anchors",
        "update-ca-certificates",
        "update-ca-trust",
        "validate_certs: true",
        "follow_redirects: none",
        "use_netrc: false",
        "use_proxy: false",
        "openssl\n          - verify",
        "-partial_chain",
        "Refresh Linux CA trust",
        "Restart CA consumers",
        "state: absent",
    }
    absent = sorted(value for value in required if value not in task_text)
    if absent:
        raise AssertionError(f"Linux trusted CA security boundary missing: {absent}")

    forbidden = {
        "validate_certs: false",
        "get_url:",
        "url_username:",
        "url_password:",
        "-----BEGIN PRIVATE KEY-----",
        "ignore_errors: true",
    }
    present = sorted(value for value in forbidden if value in task_text)
    if present:
        raise AssertionError(f"unsafe Linux trusted CA pattern present: {present}")


def check_proxmox_inventory() -> None:
    missing = sorted(
        name for name in PROXMOX_INVENTORY_REQUIRED_FILES if not (ROOT / name).is_file()
    )
    if missing:
        raise AssertionError(f"missing Proxmox inventory content: {missing}")

    inventory = (ROOT / "inventory/proxmox.proxmox.yml").read_text(encoding="utf-8")
    required = {
        "plugin: community.proxmox.proxmox",
        "PROXMOX_URL",
        "PROXMOX_USER",
        "PROXMOX_TOKEN_ID",
        "PROXMOX_TOKEN_SECRET",
        "validate_certs: true",
        "want_facts: true",
        "proxmox_agent_interfaces",
        "proxmox_lxc_interfaces",
        "proxmox_net0",
        "serviceradar_address_source",
        "serviceradar_primary_mac",
        "address_unresolved",
    }
    absent = sorted(value for value in required if value not in inventory)
    if absent:
        raise AssertionError(f"Proxmox inventory security boundary missing: {absent}")
    if "validate_certs: false" in inventory:
        raise AssertionError("Proxmox inventory must never disable TLS verification")

    requirements = load_unique_yaml(ROOT / "collections/requirements.yml")
    if requirements != {
        "collections": [
            {
                "name": "https://github.com/ansible-collections/community.proxmox.git",
                "type": "git",
                "version": "988661033eaba978379f1b47f5324200e262f974",
            }
        ]
    }:
        raise AssertionError("AWX requires the reviewed community.proxmox 2.0.0 release commit")

    inputs = json.loads(
        (
            ROOT
            / "awx/credential-types/proxmox-api-token-ca/v1/inputs.json"
        ).read_text(encoding="utf-8")
    )
    injectors = json.loads(
        (
            ROOT
            / "awx/credential-types/proxmox-api-token-ca/v1/injectors.json"
        ).read_text(encoding="utf-8")
    )

    fields = {field["id"]: field for field in inputs.get("fields", [])}
    if set(fields) != {"url", "user", "token_id", "token_secret", "ca_bundle"}:
        raise AssertionError("Proxmox credential type has an unexpected input surface")
    if fields["token_secret"].get("secret") is not True:
        raise AssertionError("Proxmox token secret must be an AWX secret input")
    if set(inputs.get("required", [])) != set(fields):
        raise AssertionError("Proxmox credential type must require every reviewed field")
    if injectors.get("file") != {"template": "{{ ca_bundle }}"}:
        raise AssertionError("Proxmox CA must use the AWX temporary credential file")

    environment = injectors.get("env", {})
    if environment.get("REQUESTS_CA_BUNDLE") != "{{ tower.filename }}":
        raise AssertionError("Proxmox credential must bind requests to the reviewed CA file")
    if environment.get("PROXMOX_VALIDATE_CERTS") != "true":
        raise AssertionError("Proxmox credential must force certificate validation")
    if "PROXMOX_TOKEN_SECRET" not in environment:
        raise AssertionError("Proxmox token secret injector is missing")

    proxy_variables = sorted(name for name in environment if name.upper().endswith("_PROXY"))
    if proxy_variables:
        raise AssertionError(
            f"Proxmox credential must reach the API directly, without a proxy: {proxy_variables}"
        )


def check_fleet_ssh_enroll() -> None:
    missing = sorted(
        name for name in FLEET_SSH_REQUIRED_FILES if not (ROOT / name).is_file()
    )
    if missing:
        raise AssertionError(f"missing fleet SSH enrollment content: {missing}")

    wrapper = (ROOT / "install-fleet-ssh-ca.yml").read_text(encoding="utf-8")
    for value in (
        "hosts: \"{{ target_hosts | default('all') }}\"",
        "become: true",
        "role: fleet_ssh_enroll",
        "gather_facts: true",
    ):
        if value not in wrapper:
            raise AssertionError(f"fleet SSH wrapper contract missing: {value}")

    task_text = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in FLEET_SSH_REQUIRED_FILES
        if name.endswith((".yml", ".md", ".j2"))
    )
    required = {
        "password: \"!\"",
        "TrustedUserCAKeys",
        "AuthorizedPrincipalsFile",
        "srp_v1_",
        "/usr/sbin/sshd\n      - -t",
        "sshd\n      - -T",
        "state: reloaded",
        "FLEET_SSH_CA_PUBLIC_KEY",
        "FLEET_SSH_CA_FINGERPRINT",
        "FLEET_SSH_PRINCIPALS",
        "ssh-keyscan",
        "known_hosts",
    }
    absent = sorted(value for value in required if value not in task_text)
    if absent:
        raise AssertionError(f"fleet SSH security boundary missing: {absent}")

    forbidden = {
        "state: restarted",
        "ignore_errors: true",
        "validate_certs: false",
        "-----BEGIN PRIVATE KEY-----",
    }
    present = sorted(value for value in forbidden if value in task_text)
    present += sorted(set(PRIVATE_ADDRESS.findall(task_text)))
    if present:
        raise AssertionError(f"unsafe fleet SSH pattern present: {present}")

    example = (ROOT / "examples/fleet-ssh-ca-inventory.yml").read_text(
        encoding="utf-8"
    )
    if "192.0.2." not in example:
        raise AssertionError(
            "fleet SSH example inventory must use documentation addresses"
        )


def check_linux_snmp_agent() -> None:
    missing = sorted(
        name for name in LINUX_SNMP_AGENT_REQUIRED_FILES if not (ROOT / name).is_file()
    )
    if missing:
        raise AssertionError(f"missing Linux SNMP agent content: {missing}")

    wrapper = (ROOT / "install-linux-snmp-agent.yml").read_text(encoding="utf-8")
    for value in (
        "hosts: \"{{ target_hosts | default('all') }}\"",
        "become: true",
        "role: linux_snmp_agent",
        "gather_facts: true",
    ):
        if value not in wrapper:
            raise AssertionError(f"Linux SNMP agent wrapper contract missing: {value}")

    # The SNMP secret reaches a job only through the AWX credential type's
    # environment injectors. No wrapper, default, example or document may
    # carry a value for it.
    inputs = json.loads(
        (ROOT / "awx/credential-types/linux-snmp-agent/v1/inputs.json").read_text(
            encoding="utf-8"
        )
    )
    injectors = json.loads(
        (ROOT / "awx/credential-types/linux-snmp-agent/v1/injectors.json").read_text(
            encoding="utf-8"
        )
    )
    fields = {field["id"]: field for field in inputs.get("fields", [])}
    expected_environment = {
        "SERVICERADAR_SNMP_V3_USER": "v3_user",
        "SERVICERADAR_SNMP_V3_AUTH_PASSPHRASE": "v3_auth_passphrase",
        "SERVICERADAR_SNMP_V3_PRIV_PASSPHRASE": "v3_priv_passphrase",
        "SERVICERADAR_SNMP_V2C_COMMUNITY": "v2c_community",
    }
    if set(fields) != set(expected_environment.values()):
        raise AssertionError("SNMP agent credential type has an unexpected input surface")
    if not all(field.get("secret") is True for field in fields.values()):
        raise AssertionError("every SNMP agent credential input must be an AWX secret input")
    if set(inputs.get("required", [])) != set(fields) - {"v2c_community"}:
        raise AssertionError(
            "SNMP agent credential type must require SNMPv3 and leave the community optional"
        )
    if injectors != {
        "env": {name: "{{ " + field + " }}" for name, field in expected_environment.items()}
    }:
        raise AssertionError("SNMP agent credential injectors differ from the reviewed contract")
    defaults = (ROOT / "roles/linux_snmp_agent/defaults/main.yml").read_text(encoding="utf-8")
    for name, field in expected_environment.items():
        expected = (
            f"linux_snmp_agent_{field}: "
            f"\"{{{{ lookup('ansible.builtin.env', '{name}') }}}}\""
        )
        if expected not in defaults:
            raise AssertionError(f"SNMP agent secret default is not the injected variable: {name}")
    for name in ("install-linux-snmp-agent.yml", "roles/linux_snmp_agent/tasks/main.yml"):
        if re.search(r"(passphrase|community)\s*:", (ROOT / name).read_text(encoding="utf-8")):
            raise AssertionError(f"SNMP secret variable assigned outside the credential: {name}")

    role_files = sorted(
        name
        for name in LINUX_SNMP_AGENT_REQUIRED_FILES
        if name.startswith("roles/linux_snmp_agent/") and name.endswith((".yml", ".j2"))
    )
    role_text = "\n".join((ROOT / name).read_text(encoding="utf-8") for name in role_files)
    required = {
        "linux_snmp_agent_mode: v3",
        "choices: [SHA-256, SHA-384, SHA-512]",
        "linux_snmp_agent_v3_priv_protocol: AES",
        "priv -V {{ linux_snmp_agent_view_name }}",
        "v2c noauth exact {{ linux_snmp_agent_view_name }} none none",
        "Refusing to configure an agent that would answer any source",
        "is a well-known default value and is refused",
        "IPAddressDeny=any",
        "snmpd: ALL",
        "validate: >-",
        "notify: Restart snmpd",
        "Require the agent to answer the supplied credential",
        "Require the agent to have discarded the plaintext passphrases",
        "Require the agent to ignore the well-known default community",
        "Require an enforcing source filter",
        "SNMPCONFPATH",
    }
    absent = sorted(value for value in required if value not in role_text)
    if absent:
        raise AssertionError(f"Linux SNMP agent security boundary missing: {absent}")
    forbidden = {
        "rocommunity",
        "rwcommunity",
        "rwuser",
        "MD5",
        "DES",
        "noAuthNoPriv",
        "ignore_errors: true",
        "no_log: false",
        "-A\n",
        "-X\n",
    }
    present = sorted(value for value in forbidden if value in role_text)
    present += sorted(set(PRIVATE_ADDRESS.findall(role_text)))
    if present:
        raise AssertionError(f"unsafe Linux SNMP agent pattern present: {present}")

    public_text = "\n".join(
        (ROOT / name).read_text(encoding="utf-8")
        for name in sorted(LINUX_SNMP_AGENT_REQUIRED_FILES)
    )
    leaks = sorted(set(PRIVATE_ADDRESS.findall(public_text)))
    if leaks:
        raise AssertionError(f"private address in public SNMP agent content: {leaks}")

    scenario = load_unique_yaml(ROOT / "molecule/linux_snmp_agent/molecule.yml")
    if scenario["scenario"]["test_sequence"] != [
        "destroy",
        "create",
        "prepare",
        "converge",
        "idempotence",
        "verify",
        "destroy",
    ]:
        raise AssertionError("SNMP agent scenario must converge, prove idempotence and verify")
    verify = (ROOT / "molecule/linux_snmp_agent/verify.yml").read_text(encoding="utf-8")
    cases = {
        "the allowed poller reads sysName with the right SNMPv3 credential",
        "the allowed poller is refused with a wrong SNMPv3 passphrase",
        "a non-allowed source gets no answer even with the right SNMPv3 credential",
        "the allowed poller gets no answer for the well-known community",
        "the allowed poller is refused with the superseded credential",
        "the allowed poller gets no answer over SNMPv1 with the right community",
        "a non-allowed source gets no answer even with the right community",
        "firewalld alone drops a non-allowed source",
        "no poller sources",
        "every source as one CIDR",
        "the default community public",
        "the default community private in another letter case",
        "SNMPv2c without a community",
        "no TCP wrappers, no systemd IP filter and no active firewall",
        "a drop-in that grants access",
        "Require that no SNMPv3 passphrase is stored or logged",
        "the allowed poller gets no answer after removal",
    }
    missing_cases = sorted(value for value in cases if value not in verify)
    if missing_cases:
        raise AssertionError(f"SNMP agent scenario coverage missing: {missing_cases}")


def check_integrated_catalog_only() -> None:
    catalog = (ROOT / "catalog/remote-access-ssh-ca.yml").read_text(encoding="utf-8")
    if "direct_wrappers_catalog_eligible: false" not in catalog:
        raise AssertionError("direct wrappers must remain catalog-ineligible")
    if "production_import_ready: false" not in catalog:
        raise AssertionError("untested integrated content must remain production-gated")
    if "remote-access-direct-" in catalog:
        raise AssertionError("catalog must not bind a direct wrapper")


QUALITY_WORKFLOW = ".github/workflows/quality.yml"
QUALITY_RUNNER = "ubuntu-24.04"
QUALITY_BOUNDARY_STEP = "Assert secretless GitHub-hosted runner boundary"
PINNED_ACTION = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$")


def check_quality_commands(jobs: dict) -> None:
    """Require standalone Bash commands, allowing strict mode and an EXIT trap."""
    for name, job in jobs.items():
        required = {"requirements.yml"}
        molecule = name == "molecule-systemd-sshd"
        if molecule:
            required.add("molecule/preflight/collections.yml")
        tested = False
        for step in job["steps"]:
            if "uses" in step or step.get("shell", "bash") != "bash":
                continue
            script = step.get("run", "").replace("\\\n", "")
            lines = [
                line for line in script.splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ]
            if not 1 <= len(lines) <= 3:
                continue
            try:
                commands = [shlex.split(line, comments=True, posix=False) for line in lines]
            except ValueError:
                continue
            if commands[0] == ["set", "-euo", "pipefail"]:
                commands.pop(0)
            match commands:
                case [argv] | [["trap", _, "EXIT"], argv]:
                    pass
                case _:
                    continue
            if argv[:-1] == [
                ".venv/bin/python", ".github/install_collections.py",
                "--collections-path", ".collections", "--requirements-file",
            ]:
                required.discard(argv[-1])
            if molecule and not required and argv == [
                "molecule", "--base-config", ".github/molecule.yml", "test",
                "-s", '"${MOLECULE_SCENARIO}"',
            ]:
                if step.get("env", {}).get("MOLECULE_SCENARIO") == "${{ matrix.scenario }}":
                    tested = True
        if required:
            raise AssertionError(f"{name} missing collection installs: {sorted(required)}")
        if molecule and not tested:
            raise AssertionError("Molecule must test the matrix scenario after collection installs")


def check_ci_boundary(workflow_path: Path | None = None) -> None:
    """The gate must run for every pull request on a secretless hosted runner.

    This repository is public and accepts fork pull requests, so the workflow
    must never select a self-hosted runner, read a secret, widen its token, or
    run pull-request code with base-repository privileges.
    """

    if workflow_path is None:
        workflow_path = ROOT / QUALITY_WORKFLOW
        retired = sorted(
            str(path.relative_to(ROOT)) for path in ROOT.glob(".forgejo/**/*") if path.is_file()
        )
        if retired:
            raise AssertionError(
                f"retired Forgejo workflows do not run and must not return: {retired}"
            )
        defined = sorted(path.name for path in (ROOT / ".github/workflows").glob("*"))
        if defined != ["quality.yml"]:
            raise AssertionError(f"unreviewed GitHub workflow files present: {defined}")

    workflow = workflow_path.read_text(encoding="utf-8")
    parsed = load_unique_yaml(workflow_path)
    if not isinstance(parsed, dict):
        raise AssertionError("quality workflow must be a mapping")

    triggers = parsed.get("on")
    if not isinstance(triggers, dict) or set(triggers) != {"pull_request", "push"}:
        raise AssertionError(
            "quality workflow must run on exactly pull_request and push"
        )
    if triggers["pull_request"] is not None:
        raise AssertionError("quality workflow must not filter pull requests")
    if triggers["push"] != {"branches": ["main"]}:
        raise AssertionError("quality workflow push trigger must be main only")
    if parsed.get("permissions") != {"contents": "read"}:
        raise AssertionError("quality workflow token must be exactly contents: read")
    if parsed.get("defaults") != {"run": {"shell": "bash"}}:
        raise AssertionError("quality workflow must execute boundary checks with Bash")

    jobs = parsed.get("jobs")
    if not isinstance(jobs, dict) or set(jobs) != {
        "lint-and-syntax",
        "molecule-systemd-sshd",
    }:
        raise AssertionError("quality workflow must contain exactly the reviewed jobs")

    boundary_required = {
        'test "${RUNNER_ENVIRONMENT:-}" = "github-hosted"',
        "test ! -e /var/run/secrets/kubernetes.io/serviceaccount/token",
        "GITHUB_TOKEN",
        "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
        "KUBECONFIG",
        "VAULT_TOKEN",
        "OPENBAO_TOKEN",
        "COSIGN_KEY_REF",
        "PLUGIN_UPLOAD_SIGNING_PRIVATE_KEY",
        "HARBOR_ROBOT_SECRET",
        "exit 1",
    }
    job_scripts = {}
    for job_name, job in jobs.items():
        if job.get("runs-on") != QUALITY_RUNNER:
            raise AssertionError(
                f"{job_name} must use only the GitHub-hosted {QUALITY_RUNNER} runner"
            )
        for forbidden_key in ("permissions", "container", "services", "environment", "if"):
            if forbidden_key in job:
                raise AssertionError(f"{job_name} must not declare {forbidden_key}")
        steps = job.get("steps")
        if not isinstance(steps, list) or len(steps) < 2:
            raise AssertionError(f"{job_name} steps are missing")
        if any("if" in step or "continue-on-error" in step for step in steps):
            raise AssertionError(f"{job_name} steps must not be conditional or ignorable")

        boundary = steps[0]
        if boundary.get("name") != QUALITY_BOUNDARY_STEP or "uses" in boundary:
            raise AssertionError(
                f"{job_name} must assert the runner boundary before any other step"
            )
        missing = sorted(
            value for value in boundary_required if value not in boundary.get("run", "")
        )
        if missing:
            raise AssertionError(f"{job_name} runner boundary missing: {missing}")

        checkout = steps[1]
        if not str(checkout.get("uses", "")).startswith("actions/checkout@"):
            raise AssertionError(f"{job_name} must check out directly after the boundary")
        if checkout.get("with") != {"persist-credentials": False}:
            raise AssertionError(f"{job_name} checkout must not persist credentials")
        for step in steps:
            if "uses" in step and not PINNED_ACTION.fullmatch(step["uses"]):
                raise AssertionError(
                    f"{job_name} action is not pinned to a full commit: {step['uses']}"
                )
        job_scripts[job_name] = "\n".join(step.get("run", "") for step in steps)

    forbidden = {
        "self-hosted",
        "arc-runner",
        "ubuntu-latest",
        "serviceradar-signing",
        "pull_request_target",
        "workflow_run",
        "secrets.",
        "id-token",
    }
    present = sorted(value for value in forbidden if value in workflow)
    if present:
        raise AssertionError(f"unsafe quality workflow content present: {present}")

    lint = job_scripts["lint-and-syntax"]
    lint_required = {
        "--require-hashes -r requirements-ci.lock",
        "shellcheck=0.9.0-1",
        'test "$(shellcheck --version | awk \'/^version:/ {print $2}\')" = "0.9.0"',
        "scripts/check.sh",
        "ansible-galaxy collection build --force --output-path dist",
        "python scripts/content_digest.py",
    }
    missing = sorted(value for value in lint_required if value not in lint)
    if missing:
        raise AssertionError(f"lint quality gate missing: {missing}")

    molecule = job_scripts["molecule-systemd-sshd"]
    molecule_required = {
        "--require-hashes -r requirements-ci.lock",
        '"molecule/${MOLECULE_SCENARIO}/molecule.yml"',
        'test "${#platform_images[@]}" -eq 4',
        "docker info",
        "sudo apparmor_parser -R /etc/apparmor.d/unix-chkpwd",
    }
    missing = sorted(value for value in molecule_required if value not in molecule)
    if missing:
        raise AssertionError(f"Molecule quality gate missing: {missing}")
    if jobs["molecule-systemd-sshd"].get("strategy") != {
        "fail-fast": False,
        "matrix": {"scenario": list(MOLECULE_DOCKER_SCENARIOS)},
    }:
        raise AssertionError("Molecule scenario matrix differs from the reviewed set")
    check_quality_commands(jobs)

    # The Docker driver's collections are not part of ansible-core. Without an
    # exact reviewed pin the scenario depends on whatever a runner happens to
    # carry, or on an unpinned install at run time.
    driver_collections = load_unique_yaml(ROOT / "molecule/preflight/collections.yml")
    pinned = {
        entry.get("name"): str(entry.get("version"))
        for entry in driver_collections.get("collections", [])
    }
    if set(pinned) != {
        "community.docker",
        "community.library_inventory_filtering_v1",
        "ansible.posix",
    } or not all(re.fullmatch(r"\d+\.\d+\.\d+", version) for version in pinned.values()):
        raise AssertionError(
            f"Molecule Docker driver collections are not exactly pinned: {pinned}"
        )
    for name in MOLECULE_DOCKER_SCENARIOS:
        scenario = (ROOT / f"molecule/{name}/molecule.yml").read_text(encoding="utf-8")
        platforms = load_unique_yaml(ROOT / f"molecule/{name}/molecule.yml")["platforms"]
        for platform in platforms:
            if (
                not re.fullmatch(
                    r"docker\.io/[a-z0-9/_.-]+@sha256:[0-9a-f]{64}", platform["image"]
                )
                or platform.get("pre_build_image") is not True
            ):
                raise AssertionError(
                    "Molecule platform must run its digest-pinned image unmodified: "
                    f"{platform['name']}"
                )
        if "ansible_become" in scenario:
            raise AssertionError(
                "Molecule fixtures must escalate through sudo like a managed host"
            )
        if len(platforms) != 4:
            raise AssertionError(
                f"Molecule {name} platform matrix differs from the reviewed set"
            )
        if "collections_path: ${MOLECULE_PROJECT_DIRECTORY}/.collections" not in scenario:
            raise AssertionError(
                f"Molecule {name} scenario must resolve only the reviewed collections"
            )
    verify = (ROOT / "molecule/preflight/verify.yml").read_text(encoding="utf-8")
    rejection_cases = {
        "a second Include in the stock drop-in",
        "a different Include path in the stock drop-in",
        "the stock Include line in a differently named drop-in",
        "a CA directive in the crypto-policy back-end",
        "a Match block in the crypto-policy back-end",
        "a missing crypto-policy back-end",
        "the equals form of the stock Include",
        "an equals-form CA directive beside the stock Include",
        "a quoted-keyword CA directive beside the stock Include",
        "an equals-form Match beside the stock Include",
        "an equals-form CA directive in the crypto-policy back-end",
        "an equals-form Include in the main sshd configuration",
        "an equals-form Match in the main sshd configuration",
        "an unmanaged CA path containing a space in the main sshd configuration",
        "Accept the restored stock fixture",
    }
    missing = sorted(value for value in rejection_cases if value not in verify)
    if missing:
        raise AssertionError(f"stock Include allowance coverage missing: {missing}")
    requirements = (ROOT / "requirements-ci.txt").read_text(encoding="utf-8")
    lock = (ROOT / "requirements-ci.lock").read_text(encoding="utf-8")
    if "pyyaml==6.0.3" not in requirements or "pyyaml==6.0.3" not in lock:
        raise AssertionError(
            "strict workflow YAML parser dependency is not exactly pinned"
        )

    check_script = (ROOT / "scripts/check.sh").read_text(encoding="utf-8")
    for required in (
        "command -v shellcheck",
        "scripts/check.sh",
        "shellcheck \\",
    ):
        if required not in check_script:
            raise AssertionError(f"repository ShellCheck gate missing: {required}")


def main() -> None:
    check_json()
    check_callback_response_schema()
    check_wrappers()
    check_no_private_material()
    check_windows_qga()
    check_linux_trusted_ca()
    check_proxmox_inventory()
    check_fleet_ssh_enroll()
    check_linux_snmp_agent()
    check_integrated_catalog_only()
    check_ci_boundary()
    print("repository contract checks passed")


if __name__ == "__main__":
    main()
