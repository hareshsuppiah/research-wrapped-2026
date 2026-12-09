"""Settings shared by every pipeline step.

Everything personal lives in config.toml (never committed). If it is missing,
config.example.toml is used, which is enough to try the pipeline.
Pick a different file with --config path/to/file.toml or RW_CONFIG=...
"""

from __future__ import annotations

import locale
import os
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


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
    exclude: list[str] = field(default_factory=list)
    genres: dict[str, str] = field(default_factory=dict)
    data_dir: Path = ROOT / "data"
    out: Path = ROOT / "video" / "src" / "data" / "wrapped.json"
    source: Path | None = None


def system_locale() -> str:
    """Your computer's region setting, e.g. "en-AU", used to format dates on the cards."""
    candidates = [os.environ.get("LC_ALL"), os.environ.get("LANG")]
    if sys.platform == "darwin":  # macOS keeps the region in user defaults, not the shell
        mac = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True, text=True).stdout
        candidates.insert(0, mac.strip().split("@")[0])
    candidates.append(locale.getlocale()[0])
    for value in candidates:
        if value and value[:2].isalpha() and value not in ("C", "POSIX"):
            return value.split(".")[0].replace("_", "-")
    return "en-US"


def _path(p: str) -> Path:
    p = Path(os.path.expandvars(os.path.expanduser(p)))
    return p if p.is_absolute() else ROOT / p


def load(path: str | Path | None = None) -> Config:
    """Read a TOML config. Order: explicit path, --config, $RW_CONFIG, config.toml, config.example.toml."""
    if path is None and "--config" in sys.argv:
        path = sys.argv[sys.argv.index("--config") + 1]
    path = path or os.environ.get("RW_CONFIG")
    if path is None:
        path = next(p for p in (ROOT / "config.toml", ROOT / "config.example.toml") if p.exists())
    path = _path(str(path))
    raw = tomllib.loads(path.read_text())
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
        exclude=[e.strip().lower() for e in priv.get("exclude", [])],
        genres=dict(raw.get("genres", {})),
        data_dir=_path(paths.get("data_dir", "data")),
        out=_path(paths.get("out", "video/src/data/wrapped.json")),
        source=path,
    )
