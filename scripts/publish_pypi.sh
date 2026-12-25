#!/usr/bin/env bash

set -euo pipefail

script_dir="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(CDPATH= cd -- "${script_dir}/.." && pwd)"
dry_run=false

if [[ "${1:-}" == "--dry-run" ]]; then
  dry_run=true
elif [[ $# -gt 0 ]]; then
  printf 'Usage: %s [--dry-run]\n' "$0" >&2
  exit 2
fi

cd "$repo_root"

python - "$repo_root" <<'PY'
from pathlib import Path
import re
import sys
import tomllib

root = Path(sys.argv[1])
with (root / "pyproject.toml").open("rb") as project_file:
    project = tomllib.load(project_file)["project"]

version = project["version"]
license_data = project.get("license")
license_files = list(root.glob("LICENSE*")) + list(root.glob("COPYING*"))
if not license_data or not license_files:
    raise SystemExit(
        "Release blocked: select a license, add its LICENSE/COPYING file, "
        "and declare it in pyproject.toml (project decision ADR-008)."
    )

changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
version_heading = re.compile(
    rf"^##\s+\[?{re.escape(version)}\]?(?:\s|$)", re.MULTILINE
)
if not version_heading.search(changelog):
    raise SystemExit(
        f"Release blocked: add a dated '## {version} - YYYY-MM-DD' "
        "section to CHANGELOG.md before publishing."
    )

print(f"Preparing ContentForge {version} for PyPI.")
PY

if ! python -m build --version >/dev/null 2>&1; then
  printf 'Install build first: python -m pip install -e ".[dev]"\n' >&2
  exit 1
fi
if ! python -m twine --version >/dev/null 2>&1; then
  printf 'Install Twine first: python -m pip install -e ".[dev]"\n' >&2
  exit 1
fi

release_dir="$(mktemp -d)"
cleanup() {
  unset TWINE_USERNAME TWINE_PASSWORD
  rm -rf "$release_dir"
}
trap cleanup EXIT

python -m build --outdir "$release_dir"
python -m twine check "$release_dir"/*

if [[ "$dry_run" == true ]]; then
  printf 'Dry run complete; nothing was uploaded.\n'
  exit 0
fi

if [[ -z "${TWINE_PASSWORD:-}" ]]; then
  if [[ ! -t 0 ]]; then
    printf 'Set TWINE_PASSWORD or run this script in an interactive terminal.\n' >&2
    exit 1
  fi
  read -r -s -p 'PyPI API token: ' TWINE_PASSWORD
  printf '\n'
fi

export TWINE_USERNAME='__token__'
export TWINE_PASSWORD
python -m twine upload \
  --non-interactive \
  --repository-url 'https://upload.pypi.org/legacy/' \
  "$release_dir"/*

printf 'Published ContentForge to PyPI.\n'
