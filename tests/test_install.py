"""Regression coverage for copying a local source tree with install.sh."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

INSTALLER = Path(__file__).resolve().parent.parent / "install.sh"


@pytest.mark.skipif(sys.platform == "win32" or not shutil.which("sh") or not shutil.which("tar"),
                    reason="install.sh is the Mac and Linux installer")
def test_local_install_preserves_bundled_sample_and_skips_private_data(tmp_path):
    source = tmp_path / "local checkout"
    target = tmp_path / "install"
    files = {
        "wrapped.py": "",
        "data/private.csv": "private reading history",
        "video/src/data/sample.json": "{}",
        "video/src/data/wrapped.json": "private video data",
        "video/node_modules/package/index.js": "",
        "video/public/music.wav": "",
        ".gitignore": "",
    }
    for name, body in files.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    (target / "wrapped.py").parent.mkdir()
    (target / "wrapped.py").touch()
    for tool in (".tools/bin/uv", ".tools/node/bin/node"):
        path = target / tool
        path.parent.mkdir(parents=True)
        path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        path.chmod(0o755)

    env = {**os.environ, "RW_SOURCE": str(source), "RW_DIR": str(target), "RW_YES": "1"}
    subprocess.run(["sh", str(INSTALLER)], env=env, check=True, capture_output=True, text=True)
    assert (target / "video/src/data/sample.json").read_text(encoding="utf-8") == "{}"
    assert (target / ".gitignore").is_file()
    assert not (target / "data").exists()
    assert not (target / "video/src/data/wrapped.json").exists()
    assert not (target / "video/node_modules").exists()
    assert not (target / "video/public/music.wav").exists()
