"""Settings shared by every pipeline step.

Everything personal lives in config.toml (never committed). If it is missing,
config.example.toml is used, which is enough to try the pipeline.
Pick a different file with --config path/to/file.toml or RW_CONFIG=...
"""

from __future__ import annotations

import locale
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Some terminals (Windows, mostly) can't show every script. Print "?" there instead of crashing.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(errors="replace")


@dataclass
class Config:
    year: int = 2026
    locale: str = "en-US"
    own_names: list[str] = field(default_factory=list)
    own_ids: list[str] = field(default_factory=list)
    browsers: str | list[str] = "auto"
    history_files: list[Path] = field(default_factory=list)
    takeout_files: list[Path] = field(default_factory=list)
    doi_files: list[Path] = field(default_factory=list)
    downloads: bool = True
    exclude_hosts: list[str] = field(default_factory=list)
    proxy_suffixes: list[str] = field(default_factory=list)
    hide_institutions: list[str] = field(default_factory=list)
    hide: list[str] = field(default_factory=list)          # DOIs or OpenAlex IDs: counted, never named
    hide_topics: list[str] = field(default_factory=list)   # regexes on title, journal, keywords, topics
    exclude: list[str] = field(default_factory=list)
    genres: dict[str, str] = field(default_factory=dict)
    data_dir: Path = ROOT / "data"
    out: Path = ROOT / "video" / "src" / "data" / "wrapped.json"
    source: Path | None = None


LOCALE_TAG = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")


def system_locale() -> str:
    """Your computer's region setting, e.g. "en-AU", used to format dates on the cards."""
    candidates = [os.environ.get("LC_ALL"), os.environ.get("LANG")]
    if sys.platform == "darwin":  # macOS keeps the region in user defaults, not the shell
        mac = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True, text=True).stdout
        candidates.insert(0, mac.strip().split("@")[0])
    if sys.platform == "win32":  # Python reports "English_United States" here; ask Windows for "en-US"
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(85)
            if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
                candidates.insert(0, buf.value)
        except (OSError, AttributeError):
            pass
    candidates.append(locale.getlocale()[0])
    for value in candidates:
        tag = (value or "").split(".")[0].split("@")[0].replace("_", "-")
        if LOCALE_TAG.match(tag):  # skips "C", "POSIX" and Windows names the video can't use
            return tag
    return "en-US"


def _path(p: str) -> Path:
    p = Path(os.path.expandvars(os.path.expanduser(p)))
    return p if p.is_absolute() else ROOT / p


CURLY = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"})


def load(path: str | Path | None = None) -> Config:
    """Read a TOML config. Order: explicit path, --config, $RW_CONFIG, config.toml, config.example.toml."""
    if path is None and "--config" in sys.argv:
        path = sys.argv[sys.argv.index("--config") + 1]
    path = path or os.environ.get("RW_CONFIG")
    if path is None:
        path = next(p for p in (ROOT / "config.toml", ROOT / "config.example.toml") if p.exists())
    path = _path(str(path))
    text = path.read_text(encoding="utf-8")
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        # TextEdit and Word turn straight quotes into curly ones, which TOML rejects: put them back
        try:
            raw = tomllib.loads(text.translate(CURLY))
        except tomllib.TOMLDecodeError as e:
            sys.exit(f"{path} has a typing mistake that stops it being read ({e}).\n"
                     "Compare the line it names with config.example.toml.")
    you, src, priv, paths = (raw.get(k, {}) for k in ("you", "sources", "privacy", "paths"))
    return Config(
        year=int(raw.get("year", 2026)),
        locale=raw.get("locale") or system_locale(),
        own_names=list(you.get("names", [])),
        own_ids=[i.lower() for i in you.get("openalex_ids", [])],
        browsers=src.get("browsers", "auto"),
        history_files=[_path(p) for p in src.get("history_files", [])],
        takeout_files=[_path(p) for p in src.get("takeout_files", [])],
        doi_files=[_path(p) for p in src.get("doi_files", [])],
        downloads=bool(src.get("downloads", True)),
        exclude_hosts=list(priv.get("exclude_hosts", [])),
        proxy_suffixes=[s.lower().lstrip(".") for s in priv.get("proxy_suffixes", [])],
        hide_institutions=list(priv.get("hide_institutions", [])),
        hide=[h.strip().lower().removeprefix("https://doi.org/") for h in priv.get("hide", [])],
        hide_topics=list(priv.get("hide_topics", [])),
        exclude=[e.strip().lower() for e in priv.get("exclude", [])],
        genres=dict(raw.get("genres", {})),
        data_dir=_path(paths.get("data_dir", "data")),
        out=_path(paths.get("out", "video/src/data/wrapped.json")),
        source=path,
    )
