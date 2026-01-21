from __future__ import annotations

import argparse
import copy
import logging
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import load_workbook
from jsonschema import ValidationError

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from ..utilities.id_helpers import ensure_device_type_id
from .common import (
    DEVICE_INSTANCE_COLUMNS,
    DEVICE_INSTANCES_SHEET,
    col_index,
    normalize_header,
    parse_prefixed_columns,
)


logger = logging.getLogger(__name__)


def import_instances(project_root: Path, workbook_path: Path) -> None:
    repo = ProjectRepository(root_dir=project_root)
    existing_instances = repo.list_device_instances()
    existing_ids = set(existing_instances)

    wb = load_workbook(workbook_path, data_only=True)
    if DEVICE_INSTANCES_SHEET not in wb.sheetnames:
        raise ValueError(
            f"Workbook is missing required '{DEVICE_INSTANCES_SHEET}' sheet"
        )
    ws = wb[DEVICE_INSTANCES_SHEET]

    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        if existing_ids:
            raise ValueError(
                "Workbook has no rows; existing device instances would be lost"
            )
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
            "Workbook is missing existing device_instance ids: "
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
            logger.info(f"Auto-prefixed device instance ID: {obj_id_raw} -> {obj_id}")
        if obj_id in seen_ids:
            raise ValueError(f"Duplicate device_instance id '{obj_id}' in workbook")
        seen_ids.add(obj_id)
        base_obj = existing_instances.get(obj_id)
        obj = copy.deepcopy(base_obj) if base_obj is not None else {"id": obj_id}

        idx_label = col_index(header, "label")
        idx_device_type_id = col_index(header, "device_type_id")
        idx_refdes = col_index(header, "reference_designator")

        if idx_label is not None and row[idx_label] is not None:
            obj["label"] = str(row[idx_label]).strip()
        if idx_device_type_id is not None and row[idx_device_type_id] is not None:
            device_type_id_raw = str(row[idx_device_type_id]).strip()
            obj["device_type_id"] = ensure_device_type_id(device_type_id_raw)  # Auto-add D: prefix
            if device_type_id_raw != obj["device_type_id"]:
                logger.info(f"Auto-prefixed device_type_id: {device_type_id_raw} -> {obj['device_type_id']}")
        if idx_refdes is not None and row[idx_refdes] is not None:
            obj["reference_designator"] = str(row[idx_refdes]).strip()

        location: Dict[str, Any] = {}
        for axis in ("x", "y", "z", "zone"):
            idx = col_index(header, f"location.{axis}")
            if idx is not None and row[idx] not in (None, ""):
                location[axis] = row[idx]
        if location:
            obj["location"] = location

        properties, extensions = parse_prefixed_columns(
            header,
            row,
            base_columns=DEVICE_INSTANCE_COLUMNS,
        )
        if properties:
            obj["properties"] = properties
        if extensions:
            obj["extensions"] = extensions

        try:
            if obj_id in existing_ids:
                repo.update_device_instance(obj)
            else:
                repo.create_device_instance(obj)
        except ValidationError as e:
            logger.error("Validation error for device_instance '%s': %s", obj_id, e)
            raise


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import project device instances from an Excel workbook.",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    parser.add_argument(
        "workbook",
        type=Path,
        help="Path to the input .xlsx file.",
    )

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    import_instances(args.project_root, args.workbook)


if __name__ == "__main__":
    main()
