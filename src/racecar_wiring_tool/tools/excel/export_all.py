from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.styles import Font

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from .export_library import (
    _export_device_types_sheet,
    _export_ports_sheet,
    _export_pins_sheet,
    _export_connector_types_sheet,
    _export_enums_sheet,
)
from .common import (
    DEVICE_INSTANCES_SHEET,
    NETS_SHEET,
    CONNECTIONS_SHEET,
    DEVICE_INSTANCE_COLUMNS,
    NET_COLUMNS,
    CONNECTION_COLUMNS,
    build_header,
    gather_dict_columns,
)


def export_all_unified(project_name: str, output_path: Path) -> None:
    """
    Export unified workbook containing both library and project data.
    
    Sheets:
    - DeviceTypes (from project library)
    - Ports (from project library)
    - Pins (from project library)
    - ConnectorTypes (from project library)
    - DeviceInstances (from project data)
    - Nets (from project data)
    - Connections (from project data)
    - Enums (hidden, from project library)
    """
    project_root = default_project_root()
    project_path = project_root / project_name
    
    if not project_path.exists():
        raise ValueError(f"Project '{project_name}' does not exist at {project_path}")
    
    project_library_path = project_path / "library"
    if not project_library_path.exists():
        raise ValueError(f"Project '{project_name}' does not have a library directory")
    
    repo = ProjectRepository(root_dir=project_path)
    
    # Load library data
    device_types = repo.list_device_types()
    connector_types = repo.list_connector_types()
    
    # Load project data
    device_instances = repo.list_device_instances()
    nets = repo.list_nets()
    
    # Load enums
    enums_data = {}
    try:
        for enum_name in repo.project_library_repo.list_enums() if repo.project_library_repo else []:
            enums_data[enum_name] = repo.get_enum(enum_name)
    except Exception:
        pass
    
    wb = Workbook()
    wb.remove(wb.active)  # Remove default sheet
    
    # Export library sheets
    _export_device_types_sheet(wb, device_types)
    _export_ports_sheet(wb, device_types)
    _export_pins_sheet(wb, device_types)
    _export_connector_types_sheet(wb, connector_types)
    
    # Export project sheets
    _export_device_instances_sheet(wb, device_instances)
    _export_nets_sheet(wb, nets)
    _export_connections_sheet(wb, nets)
    
    # Export enums
    _export_enums_sheet(wb, enums_data)
    
    # Save workbook
    # Ensure output_path has .xlsx extension
    if output_path.is_dir():
        output_path = output_path / f"{project_name}_unified.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"✓ Exported unified workbook for project '{project_name}' to {output_path}")


def _export_device_instances_sheet(wb: Workbook, device_instances: Dict[str, Dict]) -> None:
    """Export DeviceInstances sheet."""
    ws = wb.create_sheet(DEVICE_INSTANCES_SHEET)
    
    property_columns = gather_dict_columns(device_instances, "properties")
    extension_columns = gather_dict_columns(device_instances, "extensions")
    
    header = build_header(DEVICE_INSTANCE_COLUMNS, property_columns, extension_columns)
    ws.append(header)
    
    for instance_id in sorted(device_instances):
        obj = device_instances[instance_id]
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
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_nets_sheet(wb: Workbook, nets: Dict[str, Dict]) -> None:
    """Export Nets sheet (metadata only)."""
    ws = wb.create_sheet(NETS_SHEET)
    
    property_columns = gather_dict_columns(nets, "properties")
    extension_columns = gather_dict_columns(nets, "extensions")
    
    header = build_header(NET_COLUMNS, property_columns, extension_columns)
    ws.append(header)
    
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
        for name in property_columns:
            row.append(properties.get(name, ""))
        
        extensions = obj.get("extensions") or {}
        for name in extension_columns:
            row.append(extensions.get(name, ""))
        
        ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_connections_sheet(wb: Workbook, nets: Dict[str, Dict]) -> None:
    """Export Connections sheet (flattened net connections)."""
    ws = wb.create_sheet(CONNECTIONS_SHEET)
    
    ws.append(CONNECTION_COLUMNS)
    
    for net_id in sorted(nets):
        net = nets[net_id]
        connections = net.get("connections", [])
        
        for conn in connections:
            row = [
                net_id,
                conn.get("device_instance_id", ""),
                conn.get("port_id", ""),
                conn.get("pin_id", ""),
            ]
            ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export unified workbook (library + project data) for a project.",
    )
    parser.add_argument(
        "project",
        help="Project name to export.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Path to the output .xlsx file.",
    )

    args = parser.parse_args(argv)
    export_all_unified(args.project, args.output)


if __name__ == "__main__":
    main()
