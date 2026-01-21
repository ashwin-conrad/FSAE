from __future__ import annotations

import argparse
import copy
import logging
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import load_workbook

from ...data_access.project_repo import ProjectRepository
from ...config.paths import default_project_root
from .import_library import (
    _import_device_types_sheet,
    _merge_ports_sheet,
    _merge_pins_sheet,
    _import_connector_types_sheet,
    _save_device_types,
    _save_connector_types,
)
from .import_instances import import_instances
from .import_netlist import import_netlist
from .common import (
    DEVICE_INSTANCES_SHEET,
    NETS_SHEET,
    CONNECTIONS_SHEET,
)


logger = logging.getLogger(__name__)


def import_all_unified(project_name: str, workbook_path: Path) -> None:
    """
    Import unified workbook containing both library and project data.
    
    Implements additive-only merging for library ports/pins.
    Fully replaces device instances and nets.
    """
    project_root = default_project_root()
    project_path = project_root / project_name
    
    if not project_path.exists():
        raise ValueError(f"Project '{project_name}' does not exist at {project_path}")
    
    project_library_path = project_path / "library"
    if not project_library_path.exists():
        raise ValueError(f"Project '{project_name}' does not have a library directory")
    
    repo = ProjectRepository(root_dir=project_path)
    library_repo = repo.project_library_repo
    
    if library_repo is None:
        raise ValueError(f"Project '{project_name}' library repository not initialized")
    
    wb = load_workbook(workbook_path, data_only=True)
    
    # Import library data
    print("Importing library data...")
    connector_types = _import_connector_types_sheet(library_repo, wb)
    device_types = _import_device_types_sheet(library_repo, wb, connector_types)
    _merge_ports_sheet(library_repo, wb, device_types)
    _merge_pins_sheet(library_repo, wb, device_types)
    _save_device_types(library_repo, device_types)
    _save_connector_types(library_repo, connector_types)
    print(f"  ✓ Imported {len(device_types)} device types")
    print(f"  ✓ Imported {len(connector_types)} connector types")
    
    # Import project data using existing importers
    print("Importing project data...")
    
    # Extract device instances sheet to temp file
    if DEVICE_INSTANCES_SHEET in wb.sheetnames:
        temp_instances_wb_path = workbook_path.parent / f"_temp_instances_{workbook_path.stem}.xlsx"
        try:
            from openpyxl import Workbook as TempWorkbook
            temp_wb = TempWorkbook()
            temp_wb.remove(temp_wb.active)
            
            # Copy DeviceInstances sheet
            source_ws = wb[DEVICE_INSTANCES_SHEET]
            dest_ws = temp_wb.create_sheet(DEVICE_INSTANCES_SHEET)
            for row in source_ws.iter_rows(values_only=True):
                dest_ws.append(row)
            
            temp_wb.save(temp_instances_wb_path)
            
            # Import using existing importer
            import_instances(project_path, temp_instances_wb_path)
            print(f"  ✓ Imported device instances")
        finally:
            if temp_instances_wb_path.exists():
                temp_instances_wb_path.unlink()
    
    # Extract netlist sheets to temp file
    if NETS_SHEET in wb.sheetnames and CONNECTIONS_SHEET in wb.sheetnames:
        temp_netlist_wb_path = workbook_path.parent / f"_temp_netlist_{workbook_path.stem}.xlsx"
        try:
            from openpyxl import Workbook as TempWorkbook
            temp_wb = TempWorkbook()
            temp_wb.remove(temp_wb.active)
            
            # Copy Nets sheet
            source_ws = wb[NETS_SHEET]
            dest_ws = temp_wb.create_sheet(NETS_SHEET)
            for row in source_ws.iter_rows(values_only=True):
                dest_ws.append(row)
            
            # Copy Connections sheet
            source_ws = wb[CONNECTIONS_SHEET]
            dest_ws = temp_wb.create_sheet(CONNECTIONS_SHEET)
            for row in source_ws.iter_rows(values_only=True):
                dest_ws.append(row)
            
            temp_wb.save(temp_netlist_wb_path)
            
            # Import using existing importer
            import_netlist(project_path, temp_netlist_wb_path)
            print(f"  ✓ Imported nets and connections")
        finally:
            if temp_netlist_wb_path.exists():
                temp_netlist_wb_path.unlink()
    
    print(f"✓ Imported unified workbook for project '{project_name}' from {workbook_path}")


def main(argv: List[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Import unified workbook (library + project data) for a project.",
    )
    parser.add_argument(
        "project",
        help="Project name to import to.",
    )
    parser.add_argument(
        "workbook",
        type=Path,
        help="Path to the input .xlsx file.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to JSON data (required).",
    )

    args = parser.parse_args(argv)
    
    if not args.apply:
        raise SystemExit("import-all is destructive; re-run with --apply to proceed.")
    
    logging.basicConfig(level=logging.INFO)
    import_all_unified(args.project, args.workbook)


if __name__ == "__main__":
    main()
