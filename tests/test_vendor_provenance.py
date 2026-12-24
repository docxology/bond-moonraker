"""The copy under ``vendor/`` is a dependency, not a fork.

It must match its recorded provenance.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_vendored_copies_match_their_provenance() -> None:
    """A change inside ``vendor/`` splits the copy from upstream; this fails."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "vendor.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_bytecode_caches_are_not_copy_drift(tmp_path: Path) -> None:
    """Importing a vendored module writes ``__pycache__``; that is not drift."""
    spec = importlib.util.spec_from_file_location(
        "moonraker_vendor_tool", ROOT / "scripts" / "vendor.py"
    )
    assert spec is not None and spec.loader is not None
    vendor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vendor)

    copy = tmp_path / "vendor"
    shutil.copytree(ROOT / "vendor", copy)
    manifest = vendor.Manifest.load(copy / "bond-api" / "PROVENANCE.json")
    pycache = copy / "bond-api" / "src" / "bond_api" / "__pycache__"
    pycache.mkdir(parents=True)
    (pycache / "__init__.cpython-312.pyc").write_bytes(b"bytecode")

    tree = manifest.module_tree()
    assert not any("__pycache__" in name or name.endswith(".pyc") for name in tree)
    assert vendor.check_one(manifest) == []
