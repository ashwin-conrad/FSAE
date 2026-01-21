from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Iterable, List

from openpyxl import Workbook

from ...data_access.library_repo import LibraryRepository
from ...config.paths import default_library_root
from .common import (
    DEVICE_TYPE_COLUMNS,
    DEVICE_TYPES_SHEET,
    build_header,
    format_tags,
    gather_dict_columns,
)


def export_device_types(library_root: Path, output_path: Path) -> None:
    # Disable validation to avoid HTTP 404 errors on schema references
    repo = LibraryRepository(root_dir=library_root, validate_on_load=False, validate_on_save=False)
    device_types = repo.list("device_type")

    wb = Workbook()
    ws = wb.active
    ws.title = DEVICE_TYPES_SHEET

    property_columns = gather_dict_columns(device_types, "properties")
    extension_columns = gather_dict_columns(device_types, "extensions")

    header = build_header(DEVICE_TYPE_COLUMNS, property_columns, extension_columns)
    ws.append(header)

    for device_type_id in sorted(device_types):
        obj = device_types[device_type_id]
        tags_val: Iterable[str] = obj.get("tags") or []
        tags_str = format_tags(tags_val)
        row: List[Any] = [
            obj.get("id", ""),
            obj.get("label", ""),
            obj.get("device_class", ""),
            obj.get("subclass", ""),
            obj.get("safety_critical", ""),
            obj.get("description", ""),
            tags_str,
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
        output_path = output_path / "device_types.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export library device types to an Excel workbook.",
    )
    parser.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Path to the output .xlsx file.",
    )

    args = parser.parse_args(argv)
    export_device_types(args.library_root, args.output)


if __name__ == "__main__":
    main()
