from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict


_CONFIG_FILE = Path(__file__).with_name("paths.json")


@dataclass(frozen=True)
class PathConfig:
    library_root: Path
    library_schema_dir: Path
    library_enums_dir: Path
    library_data_dir: Path
    project_root: Path
    project_schema_dir: Path
    drawio_schema_dir: Path
    drawio_templates_dir: Path
    drawio_config_dir: Path


def _package_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_paths() -> Dict[str, Path]:
    data = json.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
    base = _package_root()
    resolved: Dict[str, Path] = {}
    for key, rel_path in data.items():
        if not isinstance(rel_path, str) or not rel_path:
            raise ValueError(f"Invalid path mapping for '{key}'.")
        resolved[key] = base / rel_path
    return resolved


@lru_cache(maxsize=1)
def path_config() -> PathConfig:
    paths = _load_paths()
    return PathConfig(
        library_root=paths["library_root"],
        library_schema_dir=paths["library_schema_dir"],
        library_enums_dir=paths["library_enums_dir"],
        library_data_dir=paths["library_data_dir"],
        project_root=paths["project_root"],
        project_schema_dir=paths["project_schema_dir"],
        drawio_schema_dir=paths["drawio_schema_dir"],
        drawio_templates_dir=paths["drawio_templates_dir"],
        drawio_config_dir=paths["drawio_config_dir"],
    )


def package_root() -> Path:
    return _package_root()


def default_library_root() -> Path:
    return path_config().library_root


def default_library_schema_dir() -> Path:
    return path_config().library_schema_dir


def default_library_enums_dir() -> Path:
    return path_config().library_enums_dir


def default_library_data_dir() -> Path:
    return path_config().library_data_dir


def default_project_root() -> Path:
    return path_config().project_root


def default_project_schema_dir() -> Path:
    return path_config().project_schema_dir


def default_drawio_schema_dir() -> Path:
    return path_config().drawio_schema_dir


def default_drawio_templates_dir() -> Path:
    return path_config().drawio_templates_dir


def default_drawio_config_dir() -> Path:
    return path_config().drawio_config_dir


# Convenience constants
PACKAGE_ROOT = _package_root()
CONFIG_DIR = PACKAGE_ROOT / "config"
PROJECTS_DIR = default_project_root()
DRAWIO_TEMPLATES_DIR = default_drawio_templates_dir()
DRAWIO_CONFIG_DIR = default_drawio_config_dir()
