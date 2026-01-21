from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, List

from openpyxl import Workbook

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from .common import (
    DEVICE_INSTANCE_COLUMNS,
    DEVICE_INSTANCES_SHEET,
    build_header,
    gather_dict_columns,
)


def export_instances(project_root: Path, output_path: Path) -> None:
    repo = ProjectRepository(root_dir=project_root)
    instances = repo.list("device_instance")

    wb = Workbook()
    ws = wb.active
    ws.title = DEVICE_INSTANCES_SHEET

    property_columns = gather_dict_columns(instances, "properties")
    extension_columns = gather_dict_columns(instances, "extensions")

    header = build_header(DEVICE_INSTANCE_COLUMNS, property_columns, extension_columns)
    ws.append(header)

    for instance_id in sorted(instances):
        obj = instances[instance_id]
        location = obj.get("location") or {}
        row: List[Any] = [
            obj.get("id", ""),
            obj.get("label", ""),
            obj.get("device_type_id", ""),
            obj.get("reference_designator", ""),
            location.get("x", ""),
            location.get("y", ""),
            location.get("z", ""),
            location.get("zone", ""),
        ]
        properties = obj.get("properties") or {}
        for name in property_columns:
            row.append(properties.get(name, ""))
        extensions = obj.get("extensions") or {}
        for name in extension_columns:
            row.append(extensions.get(name, ""))
        ws.append(row)

    # Ensure output_path has .xlsx extension
    if output_path.is_dir():
        output_path = output_path / "instances.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export project device instances to an Excel workbook.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Path to the output .xlsx file.",
    )

    args = parser.parse_args(argv)
    export_instances(args.project_root, args.output)


if __name__ == "__main__":
    main()
