"""Install CI requirements, building pinned upstream releases on Galaxy 5xx."""

import argparse
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from urllib.request import urlretrieve

import yaml

# Repository, release commit. The inventory library's repo omits the _v1 suffix.
RELEASES = {
    "ansible.windows": ("ansible.windows", "0ca5d920b396387614c70cd8f4fef932e3b50ec7"),
    "community.docker": (
        "community.docker",
        "17c6f4c23060670f3c41752c2da97d476c5b8dba",
    ),
    "community.library_inventory_filtering_v1": (
        "community.library_inventory_filtering",
        "5f70dd8678885157cb186e8b64382a30cab3e12f",
    ),
    "ansible.posix": ("ansible.posix", "31376a3ee6bda4ff735ce43bf76e808a6593873f"),
}


def build_release(name, version, directory):
    repo, commit = RELEASES[name]
    archive = directory / f"{repo}.tgz"
    urlretrieve(
        f"https://codeload.github.com/ansible-collections/{repo}/tar.gz/{commit}",
        archive,
    )
    with tarfile.open(archive) as source:
        source.extractall(directory, filter="data")
    root = directory / f"{repo}-{commit}"
    metadata = yaml.safe_load((root / "galaxy.yml").read_text())
    if (metadata["namespace"], metadata["name"], metadata["version"]) != (
        *name.split("."),
        version,
    ):
        raise SystemExit(f"{repo}@{commit} does not match {name} {version}")
    subprocess.run(
        [
            "ansible-galaxy",
            "collection",
            "build",
            str(root),
            "--output-path",
            str(directory),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--collections-path", required=True)
    parser.add_argument("--requirements-file", required=True, type=Path)
    args = parser.parse_args()
    install = [
        "ansible-galaxy",
        "collection",
        "install",
        "--collections-path",
        args.collections_path,
    ]
    result = subprocess.run(
        [*install, "--requirements-file", args.requirements_file],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    print(result.stdout, flush=True)
    if not result.returncode:
        return
    if not re.search(
        r"ERROR! .*galaxy\.ansible\.com.*HTTP (?:Code: |Error )5\d\d\b", result.stdout
    ):
        raise SystemExit(result.returncode)

    print("Galaxy unavailable, building reviewed GitHub releases", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for entry in yaml.safe_load(args.requirements_file.read_text())["collections"]:
            build_release(entry["name"], entry["version"], directory)
        # Resolve dependencies together, including Docker's inventory library.
        subprocess.run([*install, "--offline", *directory.glob("*.tar.gz")], check=True)


if __name__ == "__main__":
    main()
