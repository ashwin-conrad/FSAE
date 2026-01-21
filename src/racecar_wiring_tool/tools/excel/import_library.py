from __future__ import annotations

import argparse
import copy
import logging
from pathlib import Path
from typing import Any, Dict, List, Set

from openpyxl import load_workbook
from jsonschema import ValidationError

from ...data_access.library_repo import LibraryRepository
from ...config.paths import default_library_root
from ..utilities.id_helpers import (
    ensure_device_type_id,
    ensure_connector_type_id,
    renumber_ports,
    renumber_pins
)
from .common import (
    col_index,
    normalize_header,
    parse_prefixed_columns,
    parse_tags,
)


logger = logging.getLogger(__name__)


def import_library_workbook(library_root: Path, workbook_path: Path) -> None:
    """
    Import a complete library from a hierarchical Excel workbook.
    
    Implements additive-only merging for ports/pins:
    - Device sheet port_count/pins_per_port can add ports/pins
    - Ports/Pins sheets can add additional ports/pins
    - Deletion is flagged as error requiring manual intervention
    - Existing port/pin IDs are preserved
    """
    repo = LibraryRepository(root_dir=library_root)
    
    wb = load_workbook(workbook_path, data_only=True)
    
    # Import connector types first (for validation)
    connector_types = _import_connector_types_sheet(repo, wb)
    
    # Import device types with port/pin generation
    device_types = _import_device_types_sheet(repo, wb, connector_types)
    
    # Merge ports and pins from their respective sheets (additive only)
    _merge_ports_sheet(repo, wb, device_types)
    _merge_pins_sheet(repo, wb, device_types)
    
    # Save all device types
    _save_device_types(repo, device_types)
    
    # Save all connector types
    _save_connector_types(repo, connector_types)
    
    print(f"✓ Imported library from {workbook_path}")


def _import_device_types_sheet(
    repo: LibraryRepository,
    wb,
    connector_types: Dict[str, Dict]
) -> Dict[str, Dict]:
    """Import DeviceTypes sheet and generate ports/pins based on port_count and pins_per_port."""
    if "DeviceTypes" not in wb.sheetnames:
        raise ValueError("Workbook is missing required 'DeviceTypes' sheet")
    
    ws = wb["DeviceTypes"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("DeviceTypes sheet has no rows")
    
    header = normalize_header(rows[0])
    idx_id = col_index(header, "id")
    idx_label = col_index(header, "label")
    idx_device_class = col_index(header, "device_class")
    idx_subclass = col_index(header, "subclass")
    idx_safety = col_index(header, "safety_critical")
    idx_description = col_index(header, "description")
    idx_tags = col_index(header, "tags")
    idx_port_count = col_index(header, "port_count")
    idx_pins_per_port = col_index(header, "pins_per_port")
    
    if idx_id is None:
        raise ValueError("DeviceTypes sheet missing required 'id' column")
    
    existing_device_types = repo.list_device_types()
    device_types: Dict[str, Dict] = {}
    
    for row in rows[1:]:
        if row[idx_id] is None or str(row[idx_id]).strip() == "":
            continue
        
        obj_id_raw = str(row[idx_id]).strip()
        obj_id = ensure_device_type_id(obj_id_raw)  # Auto-add D: prefix if missing
        if obj_id_raw != obj_id:
            logger.info(f"Auto-prefixed device type ID: {obj_id_raw} -> {obj_id}")
        base_obj = existing_device_types.get(obj_id)
        obj = copy.deepcopy(base_obj) if base_obj is not None else {"id": obj_id}
        
        # Update metadata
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
            header, row,
            base_columns=["id", "label", "device_class", "subclass", "safety_critical", 
                         "description", "tags", "port_count", "pins_per_port"]
        )
        if properties:
            obj["properties"] = properties
        if extensions:
            obj["extensions"] = extensions
        
        # Generate ports/pins from port_count and pins_per_port
        existing_ports = obj.get("ports", [])
        port_count_requested = 0
        pins_per_port_requested = 0
        
        if idx_port_count is not None and row[idx_port_count] is not None:
            try:
                port_count_requested = int(row[idx_port_count])
            except (ValueError, TypeError):
                pass
        
        if idx_pins_per_port is not None and row[idx_pins_per_port] is not None:
            try:
                pins_per_port_requested = int(row[idx_pins_per_port])
            except (ValueError, TypeError):
                pass
        
        if port_count_requested > 0 and pins_per_port_requested > 0:
            # Generate ports preserving existing ones
            ports = _generate_ports_additive(
                existing_ports, 
                port_count_requested, 
                pins_per_port_requested
            )
            obj["ports"] = ports
        elif "ports" not in obj:
            obj["ports"] = []
        
        device_types[obj_id] = obj
    
    return device_types


def _generate_ports_additive(
    existing_ports: List[Dict],
    port_count: int,
    pins_per_port: int
) -> List[Dict]:
    """
    Generate ports additively, preserving existing port/pin IDs.
    
    If port_count < len(existing_ports), flag error.
    If port_count >= len(existing_ports), add new ports with sequential IDs.
    """
    if len(existing_ports) > port_count:
        logger.error(
            f"ERROR: Device sheet requests {port_count} ports but {len(existing_ports)} exist. "
            f"Manual deletion required - cannot auto-delete ports."
        )
        # Keep existing ports, don't delete
        return existing_ports
    
    ports = copy.deepcopy(existing_ports)
    
    # Add missing ports
    for port_idx in range(len(ports), port_count):
        port_id = f"P{port_idx + 1}"
        
        # Generate pins for this port
        pins = []
        for pin_idx in range(pins_per_port):
            pins.append({
                "id": str(pin_idx + 1),
                "label": f"Pin {pin_idx + 1}",
                "index": pin_idx + 1,
                "gender": "female",
                "electrical_class": "DIGITAL_SINGLE_ENDED",
                "signal_role": "OTHER",
                "properties": {},
                "extensions": {}
            })
        
        ports.append({
            "id": port_id,
            "label": f"Port {port_idx + 1}",
            "description": "",
            "direction": "other",
            "gender": "female",
            "signal_role": "OTHER",
            "electrical_class": "DIGITAL_SINGLE_ENDED",
            "pins": pins,
            "properties": {},
            "extensions": {}
        })
    
    # Add missing pins to existing ports
    for port in ports:
        existing_pins = port.get("pins", [])
        if len(existing_pins) < pins_per_port:
            max_index = max((p.get("index", 0) for p in existing_pins), default=0)
            for pin_idx in range(len(existing_pins), pins_per_port):
                existing_pins.append({
                    "id": str(max_index + pin_idx + 1),
                    "label": f"Pin {max_index + pin_idx + 1}",
                    "index": max_index + pin_idx + 1,
                    "gender": port.get("gender", "female"),
                    "electrical_class": "DIGITAL_SINGLE_ENDED",
                    "signal_role": "OTHER",
                    "properties": {},
                    "extensions": {}
                })
            port["pins"] = existing_pins
        elif len(existing_pins) > pins_per_port:
            logger.error(
                f"ERROR: Port {port.get('id')} has {len(existing_pins)} pins but sheet requests {pins_per_port}. "
                f"Manual deletion required."
            )
    
    return ports


def _merge_ports_sheet(repo: LibraryRepository, wb, device_types: Dict[str, Dict]) -> None:
    """Merge ports from Ports sheet additively."""
    if "Ports" not in wb.sheetnames:
        logger.warning("No Ports sheet found, skipping port merge")
        return
    
    ws = wb["Ports"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return
    
    header = normalize_header(rows[0])
    idx_device_type_id = col_index(header, "device_type_id")
    idx_port_id = col_index(header, "port_id")
    idx_label = col_index(header, "label")
    idx_description = col_index(header, "description")
    idx_direction = col_index(header, "direction")
    idx_gender = col_index(header, "gender")
    idx_signal_role = col_index(header, "signal_role")
    idx_electrical_class = col_index(header, "electrical_class")
    idx_connector_type_id = col_index(header, "connector_type_id")
    
    if idx_device_type_id is None or idx_port_id is None:
        logger.warning("Ports sheet missing required columns, skipping")
        return
    
    for row in rows[1:]:
        if row[idx_device_type_id] is None or row[idx_port_id] is None:
            continue
        
        device_type_id = str(row[idx_device_type_id]).strip()
        port_id = str(row[idx_port_id]).strip()
        
        if device_type_id not in device_types:
            logger.warning(f"Ports sheet references unknown device_type '{device_type_id}', skipping")
            continue
        
        device_type = device_types[device_type_id]
        ports = device_type.get("ports", [])
        
        # Find existing port or create new
        port = None
        for p in ports:
            if p.get("id") == port_id:
                port = p
                break
        
        if port is None:
            # Add new port
            port = {
                "id": port_id,
                "label": "",
                "description": "",
                "direction": "other",
                "gender": "female",
                "pins": [],
                "properties": {},
                "extensions": {}
            }
            ports.append(port)
        
        # Update port metadata
        if idx_label is not None and row[idx_label] is not None:
            port["label"] = str(row[idx_label]).strip()
        if idx_description is not None and row[idx_description] is not None:
            port["description"] = str(row[idx_description]).strip()
        if idx_direction is not None and row[idx_direction] is not None:
            port["direction"] = str(row[idx_direction]).strip()
        if idx_gender is not None and row[idx_gender] is not None:
            port["gender"] = str(row[idx_gender]).strip()
        if idx_signal_role is not None and row[idx_signal_role] is not None:
            port["signal_role"] = str(row[idx_signal_role]).strip()
        if idx_electrical_class is not None and row[idx_electrical_class] is not None:
            port["electrical_class"] = str(row[idx_electrical_class]).strip()
        if idx_connector_type_id is not None and row[idx_connector_type_id] is not None:
            connector_id = str(row[idx_connector_type_id]).strip()
            if connector_id:
                port["connector_type_id"] = connector_id
        
        properties, extensions = parse_prefixed_columns(
            header, row,
            base_columns=["device_type_id", "port_id", "label", "description", "direction", 
                         "gender", "signal_role", "electrical_class", "connector_type_id"]
        )
        if properties:
            port["properties"] = properties
        if extensions:
            port["extensions"] = extensions


def _merge_pins_sheet(repo: LibraryRepository, wb, device_types: Dict[str, Dict]) -> None:
    """Merge pins from Pins sheet additively."""
    if "Pins" not in wb.sheetnames:
        logger.warning("No Pins sheet found, skipping pin merge")
        return
    
    ws = wb["Pins"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return
    
    header = normalize_header(rows[0])
    idx_device_type_id = col_index(header, "device_type_id")
    idx_port_id = col_index(header, "port_id")
    idx_pin_id = col_index(header, "pin_id")
    idx_index = col_index(header, "index")
    idx_label = col_index(header, "label")
    idx_gender = col_index(header, "gender")
    idx_signal_role = col_index(header, "signal_role")
    idx_electrical_class = col_index(header, "electrical_class")
    
    if idx_device_type_id is None or idx_port_id is None or idx_pin_id is None:
        logger.warning("Pins sheet missing required columns, skipping")
        return
    
    for row in rows[1:]:
        if row[idx_device_type_id] is None or row[idx_port_id] is None or row[idx_pin_id] is None:
            continue
        
        device_type_id = str(row[idx_device_type_id]).strip()
        port_id = str(row[idx_port_id]).strip()
        pin_id = str(row[idx_pin_id]).strip()
        
        if device_type_id not in device_types:
            logger.warning(f"Pins sheet references unknown device_type '{device_type_id}', skipping")
            continue
        
        device_type = device_types[device_type_id]
        ports = device_type.get("ports", [])
        
        # Find port
        port = None
        for p in ports:
            if p.get("id") == port_id:
                port = p
                break
        
        if port is None:
            logger.warning(f"Pins sheet references unknown port '{port_id}' in device '{device_type_id}', skipping")
            continue
        
        pins = port.get("pins", [])
        
        # Find existing pin or create new
        pin = None
        for p in pins:
            if p.get("id") == pin_id:
                pin = p
                break
        
        if pin is None:
            # Add new pin
            pin = {
                "id": pin_id,
                "label": "",
                "index": 1,
                "gender": port.get("gender", "female"),
                "properties": {},
                "extensions": {}
            }
            pins.append(pin)
        
        # Update pin metadata
        if idx_index is not None and row[idx_index] is not None:
            try:
                pin["index"] = int(row[idx_index])
            except (ValueError, TypeError):
                pass
        if idx_label is not None and row[idx_label] is not None:
            pin["label"] = str(row[idx_label]).strip()
        if idx_gender is not None and row[idx_gender] is not None:
            pin["gender"] = str(row[idx_gender]).strip()
        if idx_signal_role is not None and row[idx_signal_role] is not None:
            pin["signal_role"] = str(row[idx_signal_role]).strip()
        if idx_electrical_class is not None and row[idx_electrical_class] is not None:
            pin["electrical_class"] = str(row[idx_electrical_class]).strip()
        
        properties, extensions = parse_prefixed_columns(
            header, row,
            base_columns=["device_type_id", "port_id", "pin_id", "index", "label", 
                         "gender", "signal_role", "electrical_class"]
        )
        if properties:
            pin["properties"] = properties
        if extensions:
            pin["extensions"] = extensions


def _import_connector_types_sheet(repo: LibraryRepository, wb) -> Dict[str, Dict]:
    """Import ConnectorTypes sheet."""
    if "ConnectorTypes" not in wb.sheetnames:
        logger.warning("No ConnectorTypes sheet found")
        return {}
    
    ws = wb["ConnectorTypes"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return {}
    
    header = normalize_header(rows[0])
    idx_id = col_index(header, "id")
    
    if idx_id is None:
        logger.warning("ConnectorTypes sheet missing 'id' column")
        return {}
    
    connector_types: Dict[str, Dict] = {}
    existing = repo.list("connector_type")
    
    for row in rows[1:]:
        if row[idx_id] is None or str(row[idx_id]).strip() == "":
            continue
        
        obj_id_raw = str(row[idx_id]).strip()
        obj_id = ensure_connector_type_id(obj_id_raw)  # Auto-add C: prefix if missing
        if obj_id_raw != obj_id:
            logger.info(f"Auto-prefixed connector type ID: {obj_id_raw} -> {obj_id}")
        base_obj = existing.get(obj_id)
        obj = copy.deepcopy(base_obj) if base_obj is not None else {"id": obj_id}
        
        # Parse columns
        for col_name in ["label", "manufacturer", "part_number", "gender", 
                        "contact_part_number", "seal_part_number", "wire_size_range",
                        "datasheet_url", "description"]:
            idx = col_index(header, col_name)
            if idx is not None and row[idx] is not None:
                obj[col_name] = str(row[idx]).strip()
        
        idx_pin_count = col_index(header, "pin_count")
        if idx_pin_count is not None and row[idx_pin_count] is not None:
            try:
                obj["pin_count"] = int(row[idx_pin_count])
            except (ValueError, TypeError):
                pass
        
        idx_tags = col_index(header, "tags")
        if idx_tags is not None and row[idx_tags] is not None:
            tags = parse_tags(row[idx_tags])
            if tags is not None:
                obj["tags"] = tags
        
        properties, extensions = parse_prefixed_columns(
            header, row,
            base_columns=["id", "label", "manufacturer", "part_number", "pin_count", 
                         "gender", "contact_part_number", "seal_part_number", 
                         "wire_size_range", "datasheet_url", "description", "tags"]
        )
        if properties:
            obj["properties"] = properties
        if extensions:
            obj["extensions"] = extensions
        
        connector_types[obj_id] = obj
    
    return connector_types


def _save_device_types(repo: LibraryRepository, device_types: Dict[str, Dict]) -> None:
    """Save all device types to repository with renumbered ports/pins."""
    existing_ids = set(repo.list_device_types().keys())
    
    for obj_id, obj in device_types.items():
        # Renumber ports and pins sequentially before saving
        if "ports" in obj and obj["ports"]:
            obj["ports"] = renumber_ports(obj["ports"])
            for port in obj["ports"]:
                if "pins" in port and port["pins"]:
                    port["pins"] = renumber_pins(port["pins"])
        
        try:
            if obj_id in existing_ids:
                repo.update_device_type(obj)
            else:
                repo.create_device_type(obj)
        except ValidationError as e:
            logger.error("Validation error for device_type '%s': %s", obj_id, e)
            raise


def _save_connector_types(repo: LibraryRepository, connector_types: Dict[str, Dict]) -> None:
    """Save all connector types to repository."""
    existing_ids = set(repo.list("connector_type").keys())
    
    for obj_id, obj in connector_types.items():
        try:
            repo.save("connector_type", obj)
        except ValidationError as e:
            logger.error("Validation error for connector_type '%s': %s", obj_id, e)
            raise


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import library from a hierarchical Excel workbook.",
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
    import_library_workbook(args.library_root, args.workbook)


if __name__ == "__main__":
    main()
