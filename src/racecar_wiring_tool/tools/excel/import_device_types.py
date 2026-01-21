from __future__ import annotations

import argparse
import copy
import logging
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import load_workbook
from jsonschema import ValidationError

from ...data_access.library_repo import LibraryRepository
from ...config.paths import default_library_root
from ..utilities.id_helpers import ensure_device_type_id
from .common import (
    DEVICE_TYPE_COLUMNS,
    DEVICE_TYPES_SHEET,
    col_index,
    normalize_header,
    parse_prefixed_columns,
    parse_tags,
)


logger = logging.getLogger(__name__)


def import_device_types(library_root: Path, workbook_path: Path) -> None:
    # Disable validation to avoid HTTP 404 errors on schema references
    repo = LibraryRepository(root_dir=library_root, validate_on_load=False, validate_on_save=False)
    existing_device_types = repo.list_device_types()
    existing_ids = set(existing_device_types)

    wb = load_workbook(workbook_path, data_only=True)
    if DEVICE_TYPES_SHEET not in wb.sheetnames:
        raise ValueError(f"Workbook is missing required '{DEVICE_TYPES_SHEET}' sheet")
    ws = wb[DEVICE_TYPES_SHEET]

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        if existing_ids:
            raise ValueError("Workbook has no rows; existing device types would be lost")
        return

    header = normalize_header(rows[0])

    idx_id = col_index(header, "id")
    if idx_id is None:
        raise ValueError("Workbook missing required 'id' column")

    imported_ids: set[str] = set()
    for row in rows[1:]:
        if row[idx_id] is None or str(row[idx_id]).strip() == "":
            continue
        imported_ids.add(str(row[idx_id]).strip())

    missing_existing = sorted(existing_ids - imported_ids)
    if missing_existing:
        raise ValueError(
            "Workbook is missing existing device_type ids: "
            + ", ".join(missing_existing)
        )

    seen_ids: set[str] = set()
    for row in rows[1:]:
        if row[idx_id] is None or str(row[idx_id]).strip() == "":
            continue

        obj: Dict[str, Any] = {}
        obj_id_raw = str(row[idx_id]).strip()
        obj_id = ensure_device_type_id(obj_id_raw)  # Auto-add D: prefix if missing
        if obj_id_raw != obj_id:
            logger.info(f"Auto-prefixed device type ID: {obj_id_raw} -> {obj_id}")
        if obj_id in seen_ids:
            raise ValueError(f"Duplicate device_type id '{obj_id}' in workbook")
        seen_ids.add(obj_id)
        base_obj = existing_device_types.get(obj_id)
        obj = copy.deepcopy(base_obj) if base_obj is not None else {"id": obj_id}

        idx_label = col_index(header, "label")
        idx_device_class = col_index(header, "device_class")
        idx_subclass = col_index(header, "subclass")
        idx_safety = col_index(header, "safety_critical")
        idx_description = col_index(header, "description")
        idx_tags = col_index(header, "tags")

        if idx_label is not None and row[idx_label] is not None:
            obj["label"] = str(row[idx_label]).strip()
        if idx_device_class is not None and row[idx_device_class] is not None:
            obj["device_class"] = str(row[idx_device_class]).strip()
        if idx_subclass is not None and row[idx_subclass] is not None:
            obj["subclass"] = str(row[idx_subclass]).strip()
        if idx_safety is not None and row[idx_safety] is not None:
            obj["safety_critical"] = str(row[idx_safety]).strip()
        if idx_description is not None and row[idx_description] is not None:
            obj["description"] = str(row[idx_description]).strip()
        if idx_tags is not None and row[idx_tags] is not None:
            tags = parse_tags(row[idx_tags])
            if tags is not None:
                obj["tags"] = tags

        properties, extensions = parse_prefixed_columns(
            header,
            row,
            base_columns=DEVICE_TYPE_COLUMNS,
        )
        if properties:
            obj["properties"] = properties
        if extensions:
            obj["extensions"] = extensions

        if "ports" not in obj:
            obj["ports"] = []

        try:
            if obj_id in existing_ids:
                repo.update_device_type(obj)
            else:
                repo.create_device_type(obj)
        except ValidationError as e:
            logger.error("Validation error for device_type '%s': %s", obj_id, e)
            raise


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import library device types from an Excel workbook.",
    )
    parser.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    parser.add_argument(
        "workbook",
        type=Path,
        help="Path to the input .xlsx file.",
    )

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    import_device_types(args.library_root, args.workbook)


if __name__ == "__main__":
    main()
