"""Make your Research Wrapped video with one command.

    uv run python wrapped.py              # read your history, look the papers up, render the video
    uv run python wrapped.py --no-video   # stop after the numbers (data/review.csv, wrapped.json)
    uv run python wrapped.py --config examples/demo.toml   # the demo, from a made-up reading list

The first run asks for your surname, so your own papers are left out, and
saves it in config.toml. Edit that file later for anything else.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "pipeline"))

import config  # noqa: E402
import harvest  # noqa: E402
import resolve  # noqa: E402
import stats  # noqa: E402

VIDEO = ROOT / "video"


def first_run_settings() -> None:
    """Create config.toml from the example, with the user's surname filled in."""
    target = ROOT / "config.toml"
    if target.exists() or "--config" in sys.argv or os.environ.get("RW_CONFIG"):
        return
    text = (ROOT / "config.example.toml").read_text(encoding="utf-8")
    print("First run: making your settings file, config.toml.\n")
    print("Papers you wrote are left out of the video. Type your surname as it appears")
    print("on your papers (or several, separated by commas), then press Enter.")
    print("Press Enter on its own to skip.")
    try:
        answer = input("> ").strip()
    except EOFError:
        answer = ""
    names = [n.strip() for n in answer.split(",") if n.strip()]
    if names:
        text = text.replace("names = []", "names = " + json.dumps(names, ensure_ascii=False), 1)
    target.write_text(text, encoding="utf-8")
    print(f"Saved {target}. Edit it any time to change the year, browsers or privacy settings.\n")


def npm(*args: str) -> None:
    exe = shutil.which("npm")
    if not exe:
        sys.exit("\nNode.js isn't installed, so the video can't be made yet. Install the LTS version\n"
                 "from https://nodejs.org, close and reopen this window, then run this again.")
    sys.stdout.flush()  # keep our messages above npm's when the output is piped or logged
    result = subprocess.run([exe, *args], cwd=VIDEO)
    if result.returncode:
        sys.exit(f"\n'npm {' '.join(args)}' stopped with an error (see above).")


def main() -> None:
    first_run_settings()
    cfg = config.load()
    print(f"settings: {cfg.source}")
    for step in (harvest, resolve, stats):
        print(f"\n== {step.__name__} ==")
        step.main(cfg)

    if "--no-video" in sys.argv:
        print(f"\nDone. Your reading list is in {cfg.data_dir / 'review.csv'}.")
        return
    if cfg.out.resolve() != (VIDEO / "src" / "data" / "wrapped.json").resolve():
        print(f"\nThe video reads video/src/data/wrapped.json, but these settings write {cfg.out}. Skipping the video.")
        return
    print("\n== video ==")
    if not (VIDEO / "node_modules").exists():
        print("Installing the video tools. This happens once and takes a few minutes.")
        npm("install")
    print("Rendering. This takes a few minutes; the progress bar shows how far along it is.")
    npm("run", "render")
    print(f"\nDone. Your video: {ROOT / 'out' / 'research-wrapped.mp4'}")
    print(f"Before you post it, read your reading list: {cfg.data_dir / 'review.csv'}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run it again to carry on: finished lookups are saved.")
