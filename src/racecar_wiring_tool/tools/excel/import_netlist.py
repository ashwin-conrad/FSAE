from __future__ import annotations

import argparse
import copy
import logging
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import load_workbook
from jsonschema import ValidationError

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from ..utilities.id_helpers import ensure_net_id, ensure_device_type_id
from .common import (
    CONNECTIONS_SHEET,
    NET_COLUMNS,
    NETS_SHEET,
    col_index,
    normalize_header,
    parse_prefixed_columns,
)


logger = logging.getLogger(__name__)


def import_netlist(project_root: Path, workbook_path: Path) -> None:
    repo = ProjectRepository(root_dir=project_root)
    existing_nets = repo.list_nets()
    existing_net_ids = set(existing_nets)

    wb = load_workbook(workbook_path, data_only=True)

    if NETS_SHEET not in wb.sheetnames:
        raise ValueError(f"Workbook is missing required '{NETS_SHEET}' sheet")
    if CONNECTIONS_SHEET not in wb.sheetnames:
        raise ValueError(f"Workbook is missing required '{CONNECTIONS_SHEET}' sheet")

    ws_nets = wb[NETS_SHEET]
    ws_conns = wb[CONNECTIONS_SHEET]

    # Load existing instances to validate references during import.
    instances = repo.list("device_instance")
    existing_instance_ids = set(instances.keys())

    # Parse Nets sheet
    net_rows = list(ws_nets.iter_rows(values_only=True))
    if not net_rows:
        if existing_net_ids:
            raise ValueError("Workbook has no net rows; existing nets would be lost")
        return

    header_nets = normalize_header(net_rows[0])

    idx_id = col_index(header_nets, "id")
    if idx_id is None:
        raise ValueError("Nets sheet missing required 'id' column")

    nets: Dict[str, Dict[str, Any]] = {}
    seen_ids: set[str] = set()
    for row in net_rows[1:]:
        if row[idx_id] is None or str(row[idx_id]).strip() == "":
            continue
        net_id_raw = str(row[idx_id]).strip()
        net_id = ensure_net_id(net_id_raw)  # Auto-add W: prefix if missing
        if net_id_raw != net_id:
            logger.info(f"Auto-prefixed net ID: {net_id_raw} -> {net_id}")
        if net_id in seen_ids:
            raise ValueError(f"Duplicate net id '{net_id}' in workbook")
        seen_ids.add(net_id)
        base_obj = existing_nets.get(net_id)
        obj: Dict[str, Any] = (
            copy.deepcopy(base_obj) if base_obj is not None else {"id": net_id}
        )

        idx_label = col_index(header_nets, "label")
        idx_signal_role = col_index(header_nets, "signal_role")
        idx_electrical_class = col_index(header_nets, "electrical_class")
        idx_voltage_domain = col_index(header_nets, "voltage_domain")

        if idx_label is not None and row[idx_label] is not None:
            obj["label"] = str(row[idx_label]).strip()
        elif "label" not in obj:
            obj["label"] = net_id
        if idx_signal_role is not None and row[idx_signal_role] is not None:
            obj["signal_role"] = str(row[idx_signal_role]).strip()
        if idx_electrical_class is not None and row[idx_electrical_class] is not None:
            obj["electrical_class"] = str(row[idx_electrical_class]).strip()
        if idx_voltage_domain is not None and row[idx_voltage_domain] is not None:
            obj["voltage_domain"] = str(row[idx_voltage_domain]).strip()

        properties, extensions = parse_prefixed_columns(
            header_nets,
            row,
            base_columns=NET_COLUMNS,
        )
        if properties:
            obj["properties"] = properties
        if extensions:
            obj["extensions"] = extensions

        nets[net_id] = obj

    # Parse Connections sheet
    conn_rows = list(ws_conns.iter_rows(values_only=True))
    if conn_rows:
        header_conns = normalize_header(conn_rows[0])

        idx_net_id = col_index(header_conns, "net_id")
        idx_dev = col_index(header_conns, "device_instance_id")
        idx_port = col_index(header_conns, "port_id")
        idx_pin = col_index(header_conns, "pin_id")

        if idx_net_id is None:
            raise ValueError("Connections sheet missing required 'net_id' column")

        grouped_connections: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        for row in conn_rows[1:]:
            if row[idx_net_id] is None or str(row[idx_net_id]).strip() == "":
                continue
            net_id_raw = str(row[idx_net_id]).strip()
            net_id = ensure_net_id(net_id_raw)  # Auto-add W: prefix if missing

            device_instance_id_raw = (
                str(row[idx_dev]).strip() if idx_dev is not None and row[idx_dev] else ""
            )
            device_instance_id = ensure_device_type_id(device_instance_id_raw) if device_instance_id_raw else ""
            port_id = (
                str(row[idx_port]).strip()
                if idx_port is not None and row[idx_port]
                else ""
            )
            pin_id = (
                str(row[idx_pin]).strip() if idx_pin is not None and row[idx_pin] else ""
            )

            # Skip incomplete connection rows to support incomplete nets.
            if not (device_instance_id and port_id and pin_id):
                continue

            if device_instance_id not in existing_instance_ids:
                logger.error(
                    "Connection references non-existent device_instance_id '%s' for net '%s'",
                    device_instance_id,
                    net_id,
                )
                raise ValueError(
                    f"Non-existent device_instance_id '{device_instance_id}' in net '{net_id}'"
                )

            grouped_connections[net_id].append(
                {
                    "device_instance_id": device_instance_id,
                    "port_id": port_id,
                    "pin_id": pin_id,
                }
            )

        # Attach connections to nets (support nets defined only in Connections sheet).
        for net_id, connections in grouped_connections.items():
            net_obj = nets.get(net_id)
            if net_obj is None:
                net_obj = {"id": net_id, "label": net_id}
                nets[net_id] = net_obj
            net_obj["connections"] = connections

    missing_existing = sorted(existing_net_ids - set(nets))
    if missing_existing:
        raise ValueError(
            "Workbook is missing existing net ids: " + ", ".join(missing_existing)
        )

    # Save all nets back through the repository with schema validation.
    for net_id, obj in nets.items():
        if "connections" not in obj:
            obj["connections"] = []
        try:
            if net_id in existing_net_ids:
                repo.update_net(obj)
            else:
                repo.create_net(obj)
        except ValidationError as e:
            logger.error("Validation error for net '%s': %s", net_id, e)
            raise


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import project netlist from an Excel workbook.",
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
    import_netlist(args.project_root, args.workbook)


if __name__ == "__main__":
    main()
