from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, List

from openpyxl import Workbook

from ...data_access.layout_repo import LayoutRepository
from ...config.paths import default_project_root


VIEW_POSITIONS_SHEET = "ViewPositions"
VIEW_POSITIONS_COLUMNS = [
    "view_id",
    "node_id",
    "node_label",
    "ref_type",
    "ref_id",
    "x",
    "y",
    "width",
    "height",
    "layer",
    "group",
]


def export_views(project_root: Path, output_path: Path) -> None:
    """
    Export all views from the project to an Excel file.
    
    Creates a ViewPositions sheet with node geometry and grouping metadata.
    
    Args:
        project_root: Path to the project root directory
        output_path: Path to the output Excel file
    """
    layout_repo = LayoutRepository(root_dir=project_root, validate_on_load=False, validate_on_save=False)
    views = layout_repo.list_views()

    wb = Workbook()
    ws = wb.active
    ws.title = VIEW_POSITIONS_SHEET

    # Write header
    ws.append(VIEW_POSITIONS_COLUMNS)

    # Process each view
    for view_id in sorted(views):
        view = views[view_id]
        nodes = view.get("nodes") or []
        
        for node in nodes:
            position = node.get("position") or {}
            size = node.get("size") or {}
            properties = node.get("properties") or {}
            
            row: List[Any] = [
                view.get("id", ""),
                node.get("id", ""),
                node.get("label", ""),
                node.get("ref_type", ""),
                node.get("ref_id", ""),
                position.get("x", ""),
                position.get("y", ""),
                size.get("width", ""),
                size.get("height", ""),
                properties.get("layer", ""),
                properties.get("group", ""),
            ]
            ws.append(row)

    # Ensure output_path has .xlsx extension
    if output_path.is_dir():
        output_path = output_path / "views.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    wb.save(output_path)
    print(f"✓ Views exported to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Export view positions from a RaceCarWiring project to Excel."
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=None,
        help="Path to the project root directory. Defaults to config default.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Path to the output Excel file (e.g., views.xlsx).",
    )
    args = parser.parse_args()

    project_root = args.project_root or default_project_root()
    export_views(project_root, args.output)


if __name__ == "__main__":
    main()
