"""
Data access layer for RaceCarWiringTool.

This package provides simple repository-style helpers for loading and saving
JSON documents that conform to the schemas in the library/ and projects/
directories. Repositories are intentionally minimal and do not contain any
business logic.
"""

from .library_repo import LibraryRepository
from .project_repo import ProjectRepository
from .layout_repo import LayoutRepository

__all__ = [
    "LibraryRepository",
    "ProjectRepository",
    "LayoutRepository",
]

