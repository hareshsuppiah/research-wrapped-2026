"""Make your Research Wrapped video with one command.

    uv run python wrapped.py              # read your history, look the papers up, render the video
    uv run python wrapped.py --no-video   # stop after the numbers (data/review.csv, wrapped.json)
    uv run python wrapped.py --config examples/demo.toml   # the demo, from a made-up reading list
    uv run python wrapped.py --open       # open the video when it's ready (the installers use this)

The first run asks for your surname, so your own papers are left out, and
saves it in config.toml (RW_NAMES="Surname" answers it in advance, for the
installers and AI agents). Before the video is made, it lists the papers the
video will name, so you can keep any of them off the cards.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "pipeline"))

import config  # noqa: E402
import harvest  # noqa: E402
import resolve  # noqa: E402
import stats  # noqa: E402

VIDEO = ROOT / "video"
VIDEO_OUT = ROOT / "out" / "research-wrapped.mp4"


def interactive() -> bool:
    return sys.stdin.isatty() and "--no-review" not in sys.argv


def first_run_settings() -> None:
    """Create config.toml from the example, with the user's surname filled in."""
    target = ROOT / "config.toml"
    if target.exists() or "--config" in sys.argv or os.environ.get("RW_CONFIG"):
        return
    text = (ROOT / "config.example.toml").read_text(encoding="utf-8")
    print("First run: making your settings file, config.toml.\n")
    answer = os.environ.get("RW_NAMES", "").strip()
    if not answer:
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


def named_papers(out: dict) -> list[dict]:
    """The papers the video names on a card, in the order they appear."""
    tm = out.get("timeMachine") or {}
    seen, named = set(), []
    for p in [*(out.get("top5") or []), tm.get("oldest"), tm.get("freshest"), out.get("classic")]:
        if p and p.get("id") and p["id"] not in seen:
            seen.add(p["id"])
            named.append(p)
    return named


def add_hidden(path: Path, papers: list[dict]) -> bool:
    """Add papers to `hide` in the settings file. False if the file couldn't be changed safely."""
    text = path.read_text(encoding="utf-8")
    ids = [p["id"] for p in papers]
    note = "".join(f"# Kept off the cards on {date.today():%d %b %Y}: {p['id']} {p['title'][:70]}\n" for p in papers)
    line = re.search(r"(?m)^hide\s*=\s*\[([^\]\n]*)\]", text)
    if line:
        current = [x.strip() for x in line.group(1).split(",") if x.strip()]
        entries = current + [json.dumps(i) for i in ids if json.dumps(i) not in current]
        new = text[:line.start()] + note + "hide = [" + ", ".join(entries) + "]" + text[line.end():]
    elif re.search(r"(?m)^hide\s*=", text):
        return False  # spread over several lines: leave it to the user
    else:
        table = re.search(r"(?m)^\[privacy\][^\n]*\n", text)
        block = note + "hide = [" + ", ".join(json.dumps(i) for i in ids) + "]\n"
        new = text[:table.end()] + block + text[table.end():] if table else text.rstrip("\n") + "\n\n[privacy]\n" + block
    try:
        tomllib.loads(new.translate(config.CURLY))
    except tomllib.TOMLDecodeError:
        return False
    path.write_text(new, encoding="utf-8")
    return True


def list_named(cfg: config.Config, out: dict) -> None:
    """When nobody is at the keyboard (an installer run, or an AI agent), list the named papers with their IDs."""
    papers = named_papers(out)
    if not papers:
        return
    print("\nThese papers are named in your video:\n")
    for i, p in enumerate(papers, 1):
        where = ", ".join(str(x) for x in (p.get("journal"), p.get("year")) if x)
        print(f"  {i}. {p['title']}" + (f" ({where})" if where else "") + f"  [{p['id']}]")
    print(f"\nTo keep any of them off the cards, add their IDs to `hide` under [privacy] in {cfg.source.name},")
    print('for example hide = ["W123"], then run this again. They still count in your totals.')


def review(cfg: config.Config, out: dict) -> config.Config:
    """List the papers the video names and let the user keep any of them off the cards."""
    while True:
        papers = named_papers(out)
        if not papers:
            return cfg
        print("\nThese papers are named in your video:\n")
        for i, p in enumerate(papers, 1):
            where = ", ".join(str(x) for x in (p.get("journal"), p.get("year")) if x)
            print(f"  {i}. {p['title']}" + (f" ({where})" if where else ""))
        print("\nTo keep any of them off the cards, type their numbers (for example: 2 5) and press Enter.")
        print("They still count in your totals. Press Enter on its own to carry on.")
        try:
            answer = input("> ").strip()
        except EOFError:
            return cfg
        if not answer:
            return cfg
        picks = {int(n) for n in re.findall(r"\d+", answer) if 1 <= int(n) <= len(papers)}
        if not picks:
            print("Those numbers aren't on the list.")
            continue
        chosen = [papers[i - 1] for i in sorted(picks)]
        if not add_hidden(cfg.source, chosen):
            print(f"\nCouldn't change {cfg.source} safely. Add these to `hide` under [privacy] yourself,")
            print("then run this again: " + ", ".join(json.dumps(p["id"]) for p in chosen))
            return cfg
        print(f"\nSaved in {cfg.source.name} under `hide`. Delete an entry there to bring a paper back.")
        cfg = config.load(cfg.source)
        out, _ = stats.main(cfg)


def video_tools_ready(video: Path = VIDEO) -> bool:
    """True if the installed video packages are the versions package-lock.json lists.

    npm records what it installed in node_modules/.package-lock.json. Packages for other
    computers (marked optional) are listed but never installed, so only their versions are
    compared when they are there. An update that changes a version makes this False.
    """
    try:
        want = json.loads((video / "package-lock.json").read_text(encoding="utf-8"))["packages"]
        have = json.loads((video / "node_modules" / ".package-lock.json").read_text(encoding="utf-8"))["packages"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    needed = all(have.get(k, {}).get("version") == v.get("version")
                 for k, v in want.items() if k and not (v.get("optional") or v.get("devOptional")))
    return needed and all(want.get(k, {}).get("version") == v.get("version") for k, v in have.items())


def install_video_tools() -> None:
    npm("ci", "--no-audit", "--no-fund")


def npm(*args: str) -> None:
    exe = shutil.which("npm")
    if not exe:
        sys.exit("\nNode.js isn't installed, so the video can't be made yet. Install the LTS version\n"
                 "from https://nodejs.org, close and reopen this window, then run this again.")
    sys.stdout.flush()  # keep our messages above npm's when the output is piped or logged
    result = subprocess.run([exe, *args], cwd=VIDEO)
    if result.returncode:
        sys.exit(f"\n'npm {' '.join(args)}' stopped with an error (see above).")


def open_file(path: Path) -> None:
    try:
        if sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        elif os.name == "nt":
            os.startfile(path)  # type: ignore[attr-defined]
        elif shutil.which("xdg-open"):
            subprocess.run(["xdg-open", str(path)], check=False)
    except OSError:
        pass


def main() -> None:
    first_run_settings()
    cfg = config.load()
    print(f"settings: {cfg.source}")
    for step in (harvest, resolve):
        print(f"\n== {step.__name__} ==")
        step.main(cfg)
    print("\n== stats ==")
    out, _ = stats.main(cfg)
    if interactive():
        cfg = review(cfg, out)
    else:
        list_named(cfg, out)

    if "--no-video" in sys.argv:
        print(f"\nDone. Your reading list is in {cfg.data_dir / 'review.csv'}.")
        return
    if cfg.out.resolve() != (VIDEO / "src" / "data" / "wrapped.json").resolve():
        print(f"\nThe video reads video/src/data/wrapped.json, but these settings write {cfg.out}. Skipping the video.")
        return
    print("\n== video ==")
    if not video_tools_ready():
        print("Installing the video tools. This happens once (and after updates) and takes a few minutes.")
        install_video_tools()
    print("Rendering. This takes a few minutes; the progress bar shows how far along it is.")
    npm("run", "render")
    print(f"\nDone. Your video: {VIDEO_OUT}")
    print(f"Your full reading list: {cfg.data_dir / 'review.csv'}")
    if "--open" in sys.argv:
        open_file(VIDEO_OUT)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run it again to carry on: finished lookups are saved.")
