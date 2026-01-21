from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, Iterable, List

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.styles import Font
from openpyxl.worksheet.worksheet import Worksheet

from ...data_access.library_repo import LibraryRepository
from ...config.paths import default_library_root
from .common import (
    PROP_PREFIX,
    EXT_PREFIX,
    build_header,
    format_tags,
    gather_dict_columns,
)
from .schema_runtime import (
    load_excel_schema,
    build_headers,
    render_row_for_export,
)


def export_library_workbook(library_root: Path, output_path: Path) -> None:
    """
    Export a complete library (device types, connector types, enums) to a hierarchical Excel workbook.
    
    Sheets:
    - DeviceTypes: Device metadata with port_count and 20 per-port pin count columns
    - Ports: Port definitions with connector_type_id reference
    - Pins: Pin definitions
    - ConnectorTypes: Connector metadata for BOM
    - Enums (hidden): Reference data for dropdowns (refreshed on every export)
    """
    # Disable validation to avoid HTTP 404 errors on schema references
    repo = LibraryRepository(
        root_dir=library_root,
        validate_on_load=False,
        validate_on_save=False,
    )
    
    wb = Workbook()
    wb.remove(wb.active)  # Remove default sheet
    
    # Load data
    device_types = repo.list("device_type")
    connector_types = repo.list("connector_type")
    
    # Load enums (refreshed every export)
    enums_data = {}
    for enum_name in repo.list_enums():
        try:
            enums_data[enum_name] = repo.get_enum(enum_name)
        except Exception:
            pass
    
    # Create sheets
    _export_device_types_sheet(wb, device_types)
    _export_ports_sheet(wb, device_types)
    _export_pins_sheet(wb, device_types)
    _export_connector_types_sheet(wb, connector_types)
    _export_enums_sheet(wb, enums_data)
    
    # Save workbook
    # Default to <library_root>/library.xlsx if output_path is just a directory
    if output_path.is_dir():
        output_path = output_path / "library.xlsx"
    elif not output_path.suffix:
        output_path = output_path.with_suffix(".xlsx")
    elif output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"✓ Exported library to {output_path}")


def _export_device_types_sheet(wb: Workbook, device_types: Dict[str, Dict]) -> None:
    """
    Export DeviceTypes sheet using schema-driven approach with 20 per-port pin columns.
    
    Replaces legacy pins_per_port with per-port pin counts (Pins in port 1..20).
    """
    ws = wb.create_sheet("DeviceTypes")
    
    # Load schema
    schema = load_excel_schema("library.device_types")
    
    # Build headers (includes 20 stable pin columns)
    headers = build_headers(schema, list(device_types.values()))
    ws.append(headers)
    
    # Export each device type
    for device_type_id in sorted(device_types):
        obj = device_types[device_type_id]
        
        # Ensure port_count is calculated for export
        if "ports" in obj:
            ports = obj["ports"]
            # Add pin_count to each port for schema export
            for port in ports:
                port["pin_count"] = len(port.get("pins", []))
        
        # Render row using schema
        row_data = render_row_for_export(obj, schema, headers)
        
        # Build row in header order
        row = [row_data.get(header, "") for header in headers]
        ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_ports_sheet(wb: Workbook, device_types: Dict[str, Dict]) -> None:
    """Export Ports sheet with connector_type_id column."""
    ws = wb.create_sheet("Ports")
    
    # Gather all ports from all device types
    all_ports = []
    for device_type_id in sorted(device_types):
        device_type = device_types[device_type_id]
        ports = device_type.get("ports", [])
        for port in ports:
            all_ports.append({
                "device_type_id": device_type_id,
                "port_id": port.get("id", ""),
                "label": port.get("label", ""),
                "description": port.get("description", ""),
                "direction": port.get("direction", ""),
                "gender": port.get("gender", ""),
                "signal_role": port.get("signal_role", ""),
                "electrical_class": port.get("electrical_class", ""),
                "connector_type_id": port.get("connector_type_id", ""),
                "properties": port.get("properties", {}),
                "extensions": port.get("extensions", {}),
            })
    
    property_columns = gather_dict_columns({str(i): p for i, p in enumerate(all_ports)}, "properties")
    extension_columns = gather_dict_columns({str(i): p for i, p in enumerate(all_ports)}, "extensions")
    
    base_columns = [
        "device_type_id",
        "port_id",
        "label",
        "description",
        "direction",
        "gender",
        "signal_role",
        "electrical_class",
        "connector_type_id",
    ]
    
    header = build_header(base_columns, property_columns, extension_columns)
    ws.append(header)
    
    for port in all_ports:
        row: List[Any] = [
            port["device_type_id"],
            port["port_id"],
            port["label"],
            port["description"],
            port["direction"],
            port["gender"],
            port["signal_role"],
            port["electrical_class"],
            port["connector_type_id"],
        ]
        
        for name in property_columns:
            row.append(port["properties"].get(name, ""))
        
        for name in extension_columns:
            row.append(port["extensions"].get(name, ""))
        
        ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_pins_sheet(wb: Workbook, device_types: Dict[str, Dict]) -> None:
    """Export Pins sheet."""
    ws = wb.create_sheet("Pins")
    
    # Gather all pins from all ports
    all_pins = []
    for device_type_id in sorted(device_types):
        device_type = device_types[device_type_id]
        ports = device_type.get("ports", [])
        for port in ports:
            port_id = port.get("id", "")
            pins = port.get("pins", [])
            for pin in pins:
                all_pins.append({
                    "device_type_id": device_type_id,
                    "port_id": port_id,
                    "pin_id": pin.get("id", ""),
                    "index": pin.get("index", ""),
                    "label": pin.get("label", ""),
                    "gender": pin.get("gender", ""),
                    "signal_role": pin.get("signal_role", ""),
                    "electrical_class": pin.get("electrical_class", ""),
                    "properties": pin.get("properties", {}),
                    "extensions": pin.get("extensions", {}),
                })
    
    property_columns = gather_dict_columns({str(i): p for i, p in enumerate(all_pins)}, "properties")
    extension_columns = gather_dict_columns({str(i): p for i, p in enumerate(all_pins)}, "extensions")
    
    base_columns = [
        "device_type_id",
        "port_id",
        "pin_id",
        "index",
        "label",
        "gender",
        "signal_role",
        "electrical_class",
    ]
    
    header = build_header(base_columns, property_columns, extension_columns)
    ws.append(header)
    
    for pin in all_pins:
        row: List[Any] = [
            pin["device_type_id"],
            pin["port_id"],
            pin["pin_id"],
            pin["index"],
            pin["label"],
            pin["gender"],
            pin["signal_role"],
            pin["electrical_class"],
        ]
        
        for name in property_columns:
            row.append(pin["properties"].get(name, ""))
        
        for name in extension_columns:
            row.append(pin["extensions"].get(name, ""))
        
        ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_connector_types_sheet(wb: Workbook, connector_types: Dict[str, Dict]) -> None:
    """Export ConnectorTypes sheet."""
    ws = wb.create_sheet("ConnectorTypes")
    
    property_columns = gather_dict_columns(connector_types, "properties")
    extension_columns = gather_dict_columns(connector_types, "extensions")
    
    base_columns = [
        "id",
        "label",
        "manufacturer",
        "part_number",
        "pin_count",
        "gender",
        "contact_part_number",
        "seal_part_number",
        "wire_size_range",
        "datasheet_url",
        "description",
        "tags",
    ]
    
    header = build_header(base_columns, property_columns, extension_columns)
    ws.append(header)
    
    for connector_type_id in sorted(connector_types):
        obj = connector_types[connector_type_id]
        tags_val: Iterable[str] = obj.get("tags") or []
        tags_str = format_tags(tags_val)
        
        row: List[Any] = [
            obj.get("id", ""),
            obj.get("label", ""),
            obj.get("manufacturer", ""),
            obj.get("part_number", ""),
            obj.get("pin_count", ""),
            obj.get("gender", ""),
            obj.get("contact_part_number", ""),
            obj.get("seal_part_number", ""),
            obj.get("wire_size_range", ""),
            obj.get("datasheet_url", ""),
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
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def _export_enums_sheet(wb: Workbook, enums_data: Dict[str, Dict]) -> None:
    """Export Enums sheet (hidden) for dropdown reference."""
    ws = wb.create_sheet("Enums")
    ws.sheet_state = "hidden"
    
    # Extract enum values for common types
    enum_values = {}
    
    for enum_name, enum_schema in enums_data.items():
        if "definitions" in enum_schema:
            for def_name, def_schema in enum_schema["definitions"].items():
                if "enum" in def_schema:
                    enum_values[def_name] = def_schema["enum"]
    
    # Write enum columns
    ws.append(["device_class", "subclass", "safety_critical", "signal_role", "electrical_class", 
               "voltage_domain", "direction", "gender"])
    
    max_rows = max((len(v) for v in enum_values.values()), default=0)
    
    for row_idx in range(max_rows):
        row = []
        for col_name in ["device_class", "subclass", "safety_critical", "signal_role", 
                        "electrical_class", "voltage_domain", "direction", "gender"]:
            values = enum_values.get(col_name, [])
            if row_idx < len(values):
                row.append(values[row_idx])
            else:
                row.append("")
        ws.append(row)
    
    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Export library to a hierarchical Excel workbook.",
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
    export_library_workbook(args.library_root, args.output)


if __name__ == "__main__":
    main()
