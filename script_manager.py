"""Manages persistent storage of saved Python script entries."""

import json
import os
import uuid
from pathlib import Path

DATA_DIR = Path.home() / ".pyscriptsrunner"
DATA_FILE = DATA_DIR / "scripts.json"


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_scripts() -> list[dict]:
    """Load saved scripts from the JSON data file.

    Each entry is a dict with keys: id, name, path.
    """
    _ensure_data_dir()
    if not DATA_FILE.exists():
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return []


def save_scripts(scripts: list[dict]):
    """Persist the full list of scripts to disk."""
    _ensure_data_dir()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(scripts, f, indent=2, ensure_ascii=False)


def add_script(name: str, path: str) -> dict:
    """Add a new script entry. Returns the created entry."""
    scripts = load_scripts()
    entry = {"id": uuid.uuid4().hex[:12], "name": name, "path": os.path.abspath(path)}
    scripts.append(entry)
    save_scripts(scripts)
    return entry


def remove_script(script_id: str):
    """Remove a script entry by its id."""
    scripts = load_scripts()
    scripts = [s for s in scripts if s.get("id") != script_id]
    save_scripts(scripts)


def update_script(script_id: str, name: str | None = None, path: str | None = None):
    """Update fields of an existing script entry."""
    scripts = load_scripts()
    for s in scripts:
        if s.get("id") == script_id:
            if name is not None:
                s["name"] = name
            if path is not None:
                s["path"] = os.path.abspath(path)
            break
    save_scripts(scripts)
