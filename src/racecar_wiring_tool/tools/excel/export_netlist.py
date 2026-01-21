from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, List

from openpyxl import Workbook

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from .common import (
    CONNECTION_COLUMNS,
    CONNECTIONS_SHEET,
    NET_COLUMNS,
    NETS_SHEET,
    build_header,
    gather_dict_columns,
)


def export_netlist(project_root: Path, output_path: Path) -> None:
    repo = ProjectRepository(root_dir=project_root)
    nets = repo.list("net")

    wb = Workbook()

    # Net summary sheet
    ws_nets = wb.active
    ws_nets.title = NETS_SHEET

    net_property_columns = gather_dict_columns(nets, "properties")
    net_extension_columns = gather_dict_columns(nets, "extensions")
    header_nets = build_header(NET_COLUMNS, net_property_columns, net_extension_columns)
    ws_nets.append(header_nets)

    for net_id in sorted(nets):
        obj = nets[net_id]
        row: List[Any] = [
            obj.get("id", ""),
            obj.get("label", ""),
            obj.get("signal_role", ""),
            obj.get("electrical_class", ""),
            obj.get("voltage_domain", ""),
        ]
        properties = obj.get("properties") or {}
        for name in net_property_columns:
            row.append(properties.get(name, ""))
        extensions = obj.get("extensions") or {}
        for name in net_extension_columns:
            row.append(extensions.get(name, ""))
        ws_nets.append(row)

    # Connections sheet
    ws_conns = wb.create_sheet(title=CONNECTIONS_SHEET)
    header_conns = CONNECTION_COLUMNS
    ws_conns.append(header_conns)

    for net_id in sorted(nets):
        net_obj = nets[net_id]
        connections = sorted(
            net_obj.get("connections") or [],
            key=lambda conn: (
                str(conn.get("device_instance_id", "")),
                str(conn.get("port_id", "")),
                str(conn.get("pin_id", "")),
            ),
        )
        for conn in connections:
            ws_conns.append(
                [
                    net_id,
                    conn.get("device_instance_id", ""),
                    conn.get("port_id", ""),
                    conn.get("pin_id", ""),
                ]
            )

    # Ensure output_path has .xlsx extension
    if output_path.is_dir():
        output_path = output_path / "netlist.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export project netlist to an Excel workbook.",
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
    export_netlist(args.project_root, args.output)


if __name__ == "__main__":
    main()
