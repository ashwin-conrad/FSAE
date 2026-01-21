from __future__ import annotations

import argparse
import hashlib
import json
import logging
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from shutil import copytree
from typing import Callable, Dict, Sequence, Tuple

from .drawio.export_drawio import export_drawio
from .drawio.import_drawio import import_drawio
from .excel.export_device_types import export_device_types
from .excel.export_instances import export_instances
from .excel.export_netlist import export_netlist
from .excel.export_library import export_library_workbook
from .excel.export_all import export_all_unified
from .excel.export_views import export_views
from .excel.import_device_types import import_device_types
from .excel.import_instances import import_instances
from .excel.import_netlist import import_netlist
from .excel.import_library import import_library_workbook
from .excel.import_all import import_all_unified
from .validation.schema_enforcer import SchemaEnforcer
from ..config.paths import default_library_root, default_project_root, path_config



@dataclass(frozen=True)
class ExcelHandler:
    scope: str
    exporter: Callable[[Path, Path], None]
    importer: Callable[[Path, Path], None]


EXCEL_HANDLERS: Dict[str, ExcelHandler] = {
    "device-types": ExcelHandler(
        scope="library",
        exporter=export_device_types,
        importer=import_device_types,
    ),
    "device-instances": ExcelHandler(
        scope="project",
        exporter=export_instances,
        importer=import_instances,
    ),
    "netlist": ExcelHandler(
        scope="project",
        exporter=export_netlist,
        importer=import_netlist,
    ),
}

DOMAIN_ALIASES = {
    "device-type": "device-types",
    "device_types": "device-types",
    "device_type": "device-types",
    "device-types": "device-types",
    "device-instance": "device-instances",
    "device_instances": "device-instances",
    "device_instance": "device-instances",
    "device-instances": "device-instances",
    "net": "netlist",
    "nets": "netlist",
    "netlist": "netlist",
}


def _normalize_domain(domain: str) -> str:
    key = domain.strip().lower().replace("_", "-")
    return DOMAIN_ALIASES.get(key, key)


def _resolve_excel_handler(domain: str) -> ExcelHandler:
    normalized = _normalize_domain(domain)
    handler = EXCEL_HANDLERS.get(normalized)
    if handler is None:
        raise ValueError(
            f"Unknown Excel domain '{domain}'. Expected one of: {', '.join(EXCEL_HANDLERS)}"
        )
    return handler


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="RaceCarWiringTool command-line interface.",
    )
    subparsers = parser.add_subparsers(dest="command")

    interactive = subparsers.add_parser(
        "interactive",
        help="Launch the interactive CLI.",
    )
    interactive.set_defaults(func=_cmd_interactive)

    export_excel = subparsers.add_parser(
        "export-excel",
        help="Export JSON data to an Excel workbook.",
    )
    export_excel.add_argument("domain", help="Domain to export (device-types, device-instances, netlist).")
    export_excel.add_argument("output", type=Path, help="Path to the output .xlsx file.")
    export_excel.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    export_excel.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    export_excel.set_defaults(func=_cmd_export_excel)

    import_excel = subparsers.add_parser(
        "import-excel",
        help="Import JSON data from an Excel workbook.",
    )
    import_excel.add_argument("domain", help="Domain to import (device-types, device-instances, netlist).")
    import_excel.add_argument("workbook", type=Path, help="Path to the input .xlsx file.")
    import_excel.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to JSON data (required).",
    )
    import_excel.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    import_excel.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    import_excel.set_defaults(func=_cmd_import_excel)

    export_draw = subparsers.add_parser(
        "export-drawio",
        help="Export a project view to a draw.io diagram.",
    )
    export_draw.add_argument("--view", required=True, help="View identifier to export.")
    export_draw.add_argument("output", type=Path, help="Path to the output .drawio file.")
    export_draw.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    export_draw.set_defaults(func=_cmd_export_drawio)

    import_draw = subparsers.add_parser(
        "import-drawio",
        help="Import layout updates from a draw.io diagram into a view.",
    )
    import_draw.add_argument("--view", required=True, help="View identifier to update.")
    import_draw.add_argument("diagram", type=Path, help="Path to the input .drawio file.")
    import_draw.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to JSON data (required).",
    )
    import_draw.add_argument(
        "--allow-structural-changes",
        action="store_true",
        help="Allow structural updates when draw.io differs from JSON.",
    )
    import_draw.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    import_draw.set_defaults(func=_cmd_import_drawio)

    export_views = subparsers.add_parser(
        "export-views",
        help="Export view positions to Excel.",
    )
    export_views.add_argument("output", type=Path, help="Path to the output .xlsx file.")
    export_views.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    export_views.set_defaults(func=_cmd_export_views)

    validate = subparsers.add_parser(
        "validate",
        help="Validate JSON data against schemas.",
    )
    validate.add_argument(
        "--mode",
        choices=["strict", "warn"],
        default="strict",
        help="Validation mode (strict exits non-zero, warn logs only).",
    )
    validate.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    validate.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    validate.add_argument(
        "--library-schema-dir",
        type=Path,
        default=None,
        help="Override library schema directory.",
    )
    validate.add_argument(
        "--project-schema-dir",
        type=Path,
        default=None,
        help="Override project schema directory.",
    )
    validate.add_argument(
        "--validate-references",
        action="store_true",
        help="Enable referential integrity validation (checks for missing device_type_id, connector_type_id, etc.).",
    )
    validate.set_defaults(func=_cmd_validate)

    snapshot = subparsers.add_parser(
        "snapshot",
        help="Create a snapshot of JSON data.",
    )
    snapshot.add_argument("--tag", required=True, help="Snapshot tag name.")
    snapshot.add_argument(
        "--output-root",
        type=Path,
        default=Path("snapshots"),
        help="Root directory for snapshots.",
    )
    snapshot.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    snapshot.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    snapshot.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting an existing snapshot tag.",
    )
    snapshot.set_defaults(func=_cmd_snapshot)

    export_all = subparsers.add_parser(
        "export-all-excel",
        help="Export all Excel domains to a directory.",
    )
    export_all.add_argument(
        "--output-dir",
        type=Path,
        default=Path("exports") / datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"),
        help="Directory for exported workbooks.",
    )
    export_all.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Root directory for library JSON data.",
    )
    export_all.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory for project JSON data.",
    )
    export_all.set_defaults(func=_cmd_export_all_excel)

    init = subparsers.add_parser(
        "init",
        help="Initialize a new project directory structure.",
    )
    init.add_argument("project_name", help="Name of the project to create.")
    init.add_argument(
        "--project-root",
        type=Path,
        default=default_project_root(),
        help="Root directory where project will be created.",
    )
    init.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing project directory if it exists.",
    )
    init.set_defaults(func=_cmd_init)

    generate_view = subparsers.add_parser(
        "generate-view",
        help="Generate a view from project netlist with topology filtering.",
    )
    generate_view.add_argument(
        "project_name",
        help="Name of the project (folder name in projects directory).",
    )
    generate_view.add_argument(
        "--type",
        dest="view_type",
        required=True,
        help="View type: harness-overview, power-distribution, can-bus, sensor-cluster.",
    )
    generate_view.add_argument(
        "--output",
        dest="view_id",
        help="Custom view ID (default: auto-generated from type).",
    )
    generate_view.add_argument(
        "--no-save",
        action="store_true",
        help="Generate view without saving to disk (for testing).",
    )
    generate_view.set_defaults(func=_cmd_generate_view)

    export_library = subparsers.add_parser(
        "export-library",
        help="Export library (device types, connector types, enums) to hierarchical Excel workbook.",
    )
    export_library.add_argument(
        "--library-root",
        type=Path,
        help="Library root directory (main library or project library path).",
    )
    export_library.add_argument(
        "--project",
        help="Project name (exports project-local library instead of main library).",
    )
    export_library.add_argument(
        "output",
        type=Path,
        help="Path to the output .xlsx file.",
    )
    export_library.set_defaults(func=_cmd_export_library)

    import_library = subparsers.add_parser(
        "import-library",
        help="Import library from hierarchical Excel workbook with additive port/pin merging.",
    )
    import_library.add_argument(
        "--library-root",
        type=Path,
        help="Library root directory (main library or project library path).",
    )
    import_library.add_argument(
        "--project",
        help="Project name (imports to project-local library instead of main library).",
    )
    import_library.add_argument(
        "workbook",
        type=Path,
        help="Path to the input .xlsx file.",
    )
    import_library.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to JSON data (required).",
    )
    import_library.set_defaults(func=_cmd_import_library)

    sync_main_library = subparsers.add_parser(
        "sync-main-library",
        help="Interactive sync for main library: JSON→Excel or Excel→JSON.",
    )
    sync_main_library.set_defaults(func=_cmd_sync_main_library)

    sync_project_library = subparsers.add_parser(
        "sync-project-library",
        help="Interactive sync for project library: select project then direction.",
    )
    sync_project_library.set_defaults(func=_cmd_sync_project_library)

    library_sync = subparsers.add_parser(
        "library-sync",
        help="Sync library files from main library to project library (selective or all).",
    )
    library_sync.add_argument(
        "project",
        help="Project name to sync library files to.",
    )
    library_sync.add_argument(
        "--all",
        action="store_true",
        help="Sync all library files (skips modified project files).",
    )
    library_sync.add_argument(
        "--device-type",
        help="Sync specific device type by ID.",
    )
    library_sync.add_argument(
        "--connector-type",
        help="Sync specific connector type by ID.",
    )
    library_sync.add_argument(
        "--enum",
        help="Sync specific enum file by name.",
    )
    library_sync.add_argument(
        "--templates",
        action="store_true",
        help="Sync template files.",
    )
    library_sync.add_argument(
        "--views",
        action="store_true",
        help="Sync view templates.",
    )
    library_sync.set_defaults(func=_cmd_library_sync)

    add_connector = subparsers.add_parser(
        "add-connector",
        help="Interactively create a new connector type with guided prompts.",
    )
    add_connector.add_argument(
        "--id",
        help="Connector type ID (e.g., C:DT_06). If not provided, prompts interactively.",
    )
    add_connector.add_argument(
        "--label",
        help="Human-readable label for the connector.",
    )
    add_connector.add_argument(
        "--pin-count",
        type=int,
        help="Number of pins in the connector.",
    )
    add_connector.add_argument(
        "--gender",
        choices=["male", "female", "neutral"],
        help="Physical gender of the connector.",
    )
    add_connector.add_argument(
        "--manufacturer",
        help="Manufacturer name (e.g., TE Connectivity, Molex).",
    )
    add_connector.add_argument(
        "--part-number",
        help="Manufacturer part number.",
    )
    add_connector.add_argument(
        "--library-root",
        type=Path,
        default=default_library_root(),
        help="Library root directory where connector type will be saved.",
    )
    add_connector.set_defaults(func=_cmd_add_connector)

    export_all_unified = subparsers.add_parser(
        "export-all",
        help="Export unified workbook (library + project data) for a project.",
    )
    export_all_unified.add_argument(
        "project",
        help="Project name to export.",
    )
    export_all_unified.add_argument(
        "output",
        type=Path,
        help="Path to the output .xlsx file.",
    )
    export_all_unified.set_defaults(func=_cmd_export_all_unified)

    import_all_unified = subparsers.add_parser(
        "import-all",
        help="Import unified workbook (library + project data) for a project.",
    )
    import_all_unified.add_argument(
        "project",
        help="Project name to import to.",
    )
    import_all_unified.add_argument(
        "workbook",
        type=Path,
        help="Path to the input .xlsx file.",
    )
    import_all_unified.add_argument(
        "--apply",
        action="store_true",
        help="Apply changes to JSON data (required).",
    )
    import_all_unified.set_defaults(func=_cmd_import_all_unified)

    return parser


def _cmd_export_excel(args: argparse.Namespace) -> None:
    handler = _resolve_excel_handler(args.domain)
    root = args.library_root if handler.scope == "library" else args.project_root
    handler.exporter(root, args.output)


def _cmd_import_excel(args: argparse.Namespace) -> None:
    if not args.apply:
        raise SystemExit("import-excel is destructive; re-run with --apply to proceed.")
    handler = _resolve_excel_handler(args.domain)
    root = args.library_root if handler.scope == "library" else args.project_root
    handler.importer(root, args.workbook)


def _cmd_export_drawio(args: argparse.Namespace) -> None:
    _ensure_view_exists(args.project_root, args.view)
    export_drawio(args.project_root, args.view, args.output)


def _cmd_import_drawio(args: argparse.Namespace) -> None:
    if not args.apply:
        raise SystemExit("import-drawio is destructive; re-run with --apply to proceed.")
    _ensure_view_exists(args.project_root, args.view)
    import_drawio(
        args.project_root,
        args.diagram,
        args.view,
        allow_structural_changes=args.allow_structural_changes,
    )


def _cmd_export_views(args: argparse.Namespace) -> None:
    export_views(args.project_root, args.output)


def _cmd_validate(args: argparse.Namespace) -> None:
    enforcer = SchemaEnforcer(
        library_root=args.library_root,
        project_root=args.project_root,
        library_schema_dir=args.library_schema_dir,
        project_schema_dir=args.project_schema_dir,
    )
    issues = enforcer.validate_all(mode=args.mode, validate_references=args.validate_references)
    if issues and args.mode == "strict":
        raise SystemExit(1)


def _ensure_view_exists(project_root: Path, view_id: str) -> None:
    view_dir = Path(project_root) / "views"
    expected = view_dir / f"{view_id.replace(':', '_')}.json"
    if expected.exists():
        return

    available: list[str] = []
    if view_dir.exists():
        for path in sorted(view_dir.glob("*.json")):
            view_name: str | None = None
            try:
                with path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    view_name = data.get("id")
            except Exception:
                view_name = None
            available.append(view_name if isinstance(view_name, str) and view_name else path.stem)

    message = f"View '{view_id}' not found at {expected}."
    if available:
        message += f" Available views: {', '.join(available)}"
    raise SystemExit(message)


def _cmd_snapshot(args: argparse.Namespace) -> None:
    snapshot_root = args.output_root / args.tag
    if snapshot_root.exists():
        if not args.overwrite:
            raise SystemExit(
                f"Snapshot '{args.tag}' already exists at {snapshot_root}. Use --overwrite to replace."
            )
        shutil.rmtree(snapshot_root)

    snapshot_root.mkdir(parents=True, exist_ok=True)
    metadata = {
        "tag": args.tag,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "library_root": str(Path(args.library_root).resolve()),
        "project_root": str(Path(args.project_root).resolve()),
    }
    with (snapshot_root / "snapshot.json").open("w", encoding="utf-8", newline="\n") as f:
        json.dump(metadata, f, indent=2, sort_keys=True)

    _copy_tree(args.library_root, snapshot_root / "library")
    _copy_tree(args.project_root, snapshot_root / "projects")


def _copy_tree(source: Path, destination: Path) -> None:
    source = Path(source)
    if not source.exists():
        return
    shutil.copytree(
        source,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("schemas", "enums", "__pycache__"),
    )


def _cmd_init(args: argparse.Namespace) -> None:
    """Initialize a new project directory structure."""
    project_root = args.project_root
    project_name = args.project_name
    force = args.force

    # Create project directory path
    project_path = project_root / project_name

    # Check if project already exists
    if project_path.exists():
        if not force:
            print(f"Error: Project '{project_name}' already exists at {project_path}")
            print("Use --force to overwrite.")
            sys.exit(1)
        else:
            print(f"Warning: Overwriting existing project at {project_path}")
            shutil.rmtree(project_path)

    # Create project directory structure
    print(f"Initializing project '{project_name}' at {project_path}...")
    project_path.mkdir(parents=True, exist_ok=True)

    # Create subdirectories
    (project_path / "device_instances").mkdir(exist_ok=True)
    (project_path / "nets").mkdir(exist_ok=True)
    (project_path / "views").mkdir(exist_ok=True)
    (project_path / "schemas").mkdir(exist_ok=True)

    # Copy schema files from package
    source_schema_dir = path_config().project_schema_dir
    dest_schema_dir = project_path / "schemas"

    if source_schema_dir.exists():
        for schema_file in source_schema_dir.glob("*.json"):
            shutil.copy2(schema_file, dest_schema_dir / schema_file.name)
        print(f"  ✓ Copied project schemas from {source_schema_dir.name}")
    else:
        print(f"  Warning: Source schema directory not found at {source_schema_dir}")

    # Copy draw.io template
    template_source = path_config().drawio_templates_dir / "template.drawio"
    template_dest = project_path / f"{project_name}.drawio"
    
    if template_source.exists():
        shutil.copy2(template_source, template_dest)
        print(f"  ✓ Copied draw.io template as {project_name}.drawio")
    else:
        print(f"  Warning: Template file not found at {template_source}")

    # Create project-local library structure
    library_path = project_path / "library"
    library_path.mkdir(exist_ok=True)
    (library_path / "device_types").mkdir(exist_ok=True)
    (library_path / "connector_types").mkdir(exist_ok=True)
    (library_path / "enums").mkdir(exist_ok=True)
    (library_path / "views").mkdir(exist_ok=True)
    (library_path / "templates").mkdir(exist_ok=True)
    (library_path / "schemas").mkdir(exist_ok=True)
    (library_path / "drawio").mkdir(exist_ok=True)

    # Copy main library to project library
    main_library_root = path_config().library_root
    main_library_data = path_config().library_data_dir
    main_library_enums = path_config().library_enums_dir
    main_library_schemas = path_config().library_schema_dir

    # Copy device types
    if (main_library_data / "device_types").exists():
        for device_type_file in (main_library_data / "device_types").glob("*.json"):
            shutil.copy2(device_type_file, library_path / "device_types" / device_type_file.name)
        device_count = len(list((library_path / "device_types").glob("*.json")))
        print(f"  ✓ Copied {device_count} device types to project library")

    # Copy connector types (if any exist in main library)
    if (main_library_data / "connector_types").exists():
        for connector_file in (main_library_data / "connector_types").glob("*.json"):
            shutil.copy2(connector_file, library_path / "connector_types" / connector_file.name)
        connector_count = len(list((library_path / "connector_types").glob("*.json")))
        if connector_count > 0:
            print(f"  ✓ Copied {connector_count} connector types to project library")

    # Copy enums
    if main_library_enums.exists():
        for enum_file in main_library_enums.glob("*.json"):
            shutil.copy2(enum_file, library_path / "enums" / enum_file.name)
        enum_count = len(list((library_path / "enums").glob("*.json")))
        print(f"  ✓ Copied {enum_count} enum files to project library")

    # Copy library schemas
    if main_library_schemas.exists():
        for schema_file in main_library_schemas.glob("*.json"):
            shutil.copy2(schema_file, library_path / "schemas" / schema_file.name)
        print(f"  ✓ Copied library schemas to project")

    # Copy draw.io assets (templates, schemas, config) into project library
    drawio_source = main_library_root / "drawio"
    drawio_dest = library_path / "drawio"
    if drawio_source.exists():
        shutil.copytree(drawio_source, drawio_dest, dirs_exist_ok=True)
        print("  Copied draw.io assets to project library")

    # Create .gitkeep files in empty directories
    for subdir in ["device_instances", "nets", "views"]:
        gitkeep = project_path / subdir / ".gitkeep"
        gitkeep.touch()
    
    for subdir in ["views", "templates"]:
        gitkeep = library_path / subdir / ".gitkeep"
        gitkeep.touch()

    # Generate library.xlsx for project library
    print(f"  Generating library.xlsx workbook...")
    try:
        from .excel.export_library import export_library_workbook
        library_wb_path = library_path / "library.xlsx"
        export_library_workbook(library_path, library_wb_path)
        print(f"  ✓ Created library.xlsx with device types, connector types, and enums")
    except Exception as e:
        print(f"  Warning: Could not generate library.xlsx: {e}")

    print(f"  ✓ Created directory structure")
    print(f"  ✓ Project initialized successfully at {project_path}")
    print(f"\nNext steps:")
    print(f"  - Edit library in Excel: {library_path / 'library.xlsx'}")
    print(f"  - Add device instances to: {project_path / 'device_instances'}")
    print(f"  - Add nets to: {project_path / 'nets'}")
    print(f"  - Add views to: {project_path / 'views'}")
    print(f"  - Generate diagrams: racecar-wiring generate-view {project_name} --type harness-overview")


def _cmd_generate_view(args: argparse.Namespace) -> None:
    """Generate a view from project netlist with topology filtering."""
    from .drawio.generate_view import generate_view_from_config
    
    project_name = args.project_name
    view_type = args.view_type
    view_id = args.view_id
    save = not args.no_save
    
    print(f"Generating {view_type} view for project '{project_name}'...")
    
    try:
        view = generate_view_from_config(
            project_name=project_name,
            view_type_key=view_type,
            view_id=view_id,
            save=save
        )
        
        if save:
            print(f"✓ View generated and saved: {view['id']}")
            print(f"  - {len(view.get('nodes', []))} nodes created")
            print(f"  - {len(view.get('edges', []))} edges created")
            
            # Count node types
            devices = sum(1 for n in view.get('nodes', []) if n.get('ref_type') == 'device_instance')
            ports = sum(1 for n in view.get('nodes', []) if n.get('ref_type') == 'port')
            waypoints = sum(1 for n in view.get('nodes', []) if n.get('ref_type') == 'waypoint')
            
            print(f"  - {devices} devices, {ports} ports, {waypoints} waypoints")
            print(f"\nNext steps:")
            print(f"  - Export to draw.io: racecar-wiring export-drawio --view-id {view['id']} output.drawio")
        else:
            print(f"✓ View generated (not saved): {view['id']}")
            print(f"  - {len(view.get('nodes', []))} nodes")
            print(f"  - {len(view.get('edges', []))} edges")
            
    except Exception as e:
        print(f"Error generating view: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def _cmd_export_all_excel(args: argparse.Namespace) -> None:
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    export_device_types(args.library_root, output_dir / "device_types.xlsx")
    export_instances(args.project_root, output_dir / "device_instances.xlsx")
    export_netlist(args.project_root, output_dir / "netlist.xlsx")


def _cmd_export_library(args: argparse.Namespace) -> None:
    """Export library to hierarchical Excel workbook."""
    if args.project:
        # Export project-local library
        project_path = default_project_root() / args.project
        library_root = project_path / "library" / "data"
        if not library_root.exists():
            print(f"Error: Project '{args.project}' does not have a library directory")
            sys.exit(1)
    elif args.library_root:
        # If library_root is provided, use it directly (should point to data dir)
        library_root = args.library_root
        # If it doesn't end with 'data', append it
        if library_root.name != "data":
            library_root = library_root / "data"
    else:
        # Default: use default library root data directory
        library_root = default_library_root() / "data"
    
    export_library_workbook(library_root, args.output)
    print(f"Exported library from {library_root} to {args.output}")


def _cmd_import_library(args: argparse.Namespace) -> None:
    """Import library from hierarchical Excel workbook."""
    if not args.apply:
        raise SystemExit("import-library is destructive; re-run with --apply to proceed.")
    
    if args.project:
        # Import to project-local library
        project_path = default_project_root() / args.project
        library_root = project_path / "library" / "data"
        if not library_root.exists():
            print(f"Error: Project '{args.project}' does not have a library directory")
            sys.exit(1)
    elif args.library_root:
        # If library_root is provided, use it directly (should point to data dir)
        library_root = args.library_root
        # If it doesn't end with 'data', append it
        if library_root.name != "data":
            library_root = library_root / "data"
    else:
        # Default: use default library root data directory
        library_root = default_library_root() / "data"
    
    import_library_workbook(library_root, args.workbook)
    print(f"Imported library to {library_root} from {args.workbook}")


def _cmd_sync_main_library(args: argparse.Namespace) -> None:
    """Interactive sync for main library: JSON→Excel or Excel→JSON."""
    library_root = default_library_root()
    default_workbook = library_root / "library.xlsx"
    
    print(f"\n=== Sync Main Library ===")
    print(f"Library root: {library_root}")
    print(f"Default workbook: {default_workbook}")
    print()
    
    # Prompt for direction
    print("Select sync direction:")
    print("  1) JSON → Excel (export library to Excel)")
    print("  2) Excel → JSON (import library from Excel)")
    
    while True:
        choice = input("Enter choice (1 or 2): ").strip()
        if choice in ["1", "2"]:
            break
        print("Invalid choice. Please enter 1 or 2.")
    
    if choice == "1":
        # Export JSON to Excel
        print(f"\nExporting library to {default_workbook}...")
        export_library_workbook(library_root, default_workbook)
        print(f"✓ Exported library from {library_root} to {default_workbook}")
    else:
        # Import Excel to JSON
        if not default_workbook.exists():
            print(f"Error: Workbook not found at {default_workbook}")
            print("Run export first or specify a different workbook path.")
            sys.exit(1)
        
        print(f"\nImporting library from {default_workbook}...")
        print("WARNING: This will modify JSON files in the library.")
        confirm = input("Continue? (yes/no): ").strip().lower()
        if confirm not in ["yes", "y"]:
            print("Cancelled.")
            sys.exit(0)
        
        import_library_workbook(library_root, default_workbook)
        print(f"✓ Imported library to {library_root} from {default_workbook}")


def _cmd_sync_project_library(args: argparse.Namespace) -> None:
    """Interactive sync for project library: select project then direction."""
    project_root = default_project_root()
    
    # List available projects
    if not project_root.exists():
        print(f"Error: Project root directory not found: {project_root}")
        sys.exit(1)
    
    projects = [d.name for d in project_root.iterdir() if d.is_dir()]
    if not projects:
        print(f"No projects found in {project_root}")
        sys.exit(1)
    
    print(f"\n=== Sync Project Library ===")
    print(f"Available projects:")
    for idx, project_name in enumerate(sorted(projects), start=1):
        print(f"  {idx}) {project_name}")
    
    # Prompt for project selection
    while True:
        try:
            choice_str = input(f"\nSelect project (1-{len(projects)}): ").strip()
            choice_num = int(choice_str)
            if 1 <= choice_num <= len(projects):
                selected_project = sorted(projects)[choice_num - 1]
                break
            print(f"Invalid choice. Please enter a number between 1 and {len(projects)}.")
        except ValueError:
            print("Invalid input. Please enter a number.")
    
    # Resolve library and workbook paths
    project_path = project_root / selected_project
    library_root = project_path / "library"
    default_workbook = library_root / "library.xlsx"
    
    if not library_root.exists():
        print(f"Error: Project '{selected_project}' does not have a library directory")
        sys.exit(1)
    
    print(f"\nProject: {selected_project}")
    print(f"Library root: {library_root}")
    print(f"Default workbook: {default_workbook}")
    print()
    
    # Prompt for direction
    print("Select sync direction:")
    print("  1) JSON → Excel (export library to Excel)")
    print("  2) Excel → JSON (import library from Excel)")
    
    while True:
        choice = input("Enter choice (1 or 2): ").strip()
        if choice in ["1", "2"]:
            break
        print("Invalid choice. Please enter 1 or 2.")
    
    if choice == "1":
        # Export JSON to Excel
        print(f"\nExporting project library to {default_workbook}...")
        export_library_workbook(library_root, default_workbook)
        print(f"✓ Exported library from {library_root} to {default_workbook}")
    else:
        # Import Excel to JSON
        if not default_workbook.exists():
            print(f"Error: Workbook not found at {default_workbook}")
            print("Run export first or specify a different workbook path.")
            sys.exit(1)
        
        print(f"\nImporting project library from {default_workbook}...")
        print("WARNING: This will modify JSON files in the project library.")
        confirm = input("Continue? (yes/no): ").strip().lower()
        if confirm not in ["yes", "y"]:
            print("Cancelled.")
            sys.exit(0)
        
        import_library_workbook(library_root, default_workbook)
        print(f"✓ Imported library to {library_root} from {default_workbook}")


def _cmd_library_sync(args: argparse.Namespace) -> None:
    """Sync library files from main library to project library."""
    project_path = default_project_root() / args.project
    project_library_path = project_path / "library"
    
    if not project_library_path.exists():
        print(f"Error: Project '{args.project}' does not have a library directory")
        sys.exit(1)
    
    main_library_data = path_config().library_data_dir
    main_library_enums = path_config().library_enums_dir
    
    synced_count = 0
    skipped_count = 0
    
    if args.all:
        # Sync all library files, skip modified
        print(f"Syncing all library files from main library to project '{args.project}'...")
        
        # Sync device types
        for device_type_file in (main_library_data / "device_types").glob("*.json"):
            dest_file = project_library_path / "device_types" / device_type_file.name
            if _should_sync_file(device_type_file, dest_file):
                shutil.copy2(device_type_file, dest_file)
                synced_count += 1
            else:
                print(f"  Skipped modified file: {device_type_file.name}")
                skipped_count += 1
        
        # Sync connector types
        connector_src = main_library_data / "connector_types"
        if connector_src.exists():
            for connector_file in connector_src.glob("*.json"):
                dest_file = project_library_path / "connector_types" / connector_file.name
                if _should_sync_file(connector_file, dest_file):
                    shutil.copy2(connector_file, dest_file)
                    synced_count += 1
                else:
                    print(f"  Skipped modified file: {connector_file.name}")
                    skipped_count += 1
        
        # Sync enums
        for enum_file in main_library_enums.glob("*.json"):
            dest_file = project_library_path / "enums" / enum_file.name
            if _should_sync_file(enum_file, dest_file):
                shutil.copy2(enum_file, dest_file)
                synced_count += 1
            else:
                print(f"  Skipped modified file: {enum_file.name}")
                skipped_count += 1
        
        print(f"✓ Synced {synced_count} files, skipped {skipped_count} modified files")
        
        # Regenerate library.xlsx
        try:
            library_wb_path = project_library_path / "library.xlsx"
            export_library_workbook(project_library_path, library_wb_path)
            print(f"✓ Regenerated library.xlsx")
        except Exception as e:
            print(f"Warning: Could not regenerate library.xlsx: {e}")
    
    elif args.device_type:
        # Sync specific device type
        device_type_file = main_library_data / "device_types" / f"{args.device_type}.json"
        if not device_type_file.exists():
            print(f"Error: Device type '{args.device_type}' not found in main library")
            sys.exit(1)
        
        dest_file = project_library_path / "device_types" / f"{args.device_type}.json"
        shutil.copy2(device_type_file, dest_file)
        print(f"✓ Synced device type '{args.device_type}'")
        synced_count = 1
    
    elif args.connector_type:
        # Sync specific connector type
        connector_file = main_library_data / "connector_types" / f"{args.connector_type}.json"
        if not connector_file.exists():
            print(f"Error: Connector type '{args.connector_type}' not found in main library")
            sys.exit(1)
        
        dest_file = project_library_path / "connector_types" / f"{args.connector_type}.json"
        shutil.copy2(connector_file, dest_file)
        print(f"✓ Synced connector type '{args.connector_type}'")
        synced_count = 1
    
    elif args.enum:
        # Sync specific enum
        enum_file = main_library_enums / f"{args.enum}.json"
        if not enum_file.exists():
            print(f"Error: Enum '{args.enum}' not found in main library")
            sys.exit(1)
        
        dest_file = project_library_path / "enums" / f"{args.enum}.json"
        shutil.copy2(enum_file, dest_file)
        print(f"✓ Synced enum '{args.enum}'")
        synced_count = 1
    
    elif args.templates:
        template_source = default_library_root / "drawio" / "templates"
        template_dest = project_library_path / "drawio" / "templates"
        synced_count, skipped_count = _sync_directory(
            template_source,
            template_dest,
            "template files",
        )
    
    elif args.views:
        view_source = default_library_root / "views"
        view_dest = project_library_path / "views"
        synced_count, skipped_count = _sync_directory(
            view_source,
            view_dest,
            "view templates",
        )
    
    else:
        print("Error: Must specify --all, --device-type, --connector-type, --enum, --templates, or --views")
        sys.exit(1)


def _should_sync_file(source_file: Path, dest_file: Path) -> bool:
    """
    Check if file should be synced. Skip if destination is newer/modified.
    Uses file hash comparison to detect modifications.
    """
    if not dest_file.exists():
        return True
    
    # Compare file hashes
    source_hash = _file_hash(source_file)
    dest_hash = _file_hash(dest_file)
    
    # If hashes match, file hasn't been modified locally
    if source_hash == dest_hash:
        return True
    
    # If hashes differ, destination has been modified locally - skip
    return False


def _file_hash(file_path: Path) -> str:
    """Compute SHA256 hash of file."""
    sha256 = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def _sync_directory(source_dir: Path, dest_dir: Path, label: str) -> Tuple[int, int]:
    if not source_dir.exists():
        print(f"Warning: Source directory for {label} not found at {source_dir}")
        return 0, 0
    
    dest_dir.mkdir(parents=True, exist_ok=True)
    synced = 0
    skipped = 0
    
    for source_file in source_dir.glob("*"):
        if not source_file.is_file():
            continue
        dest_file = dest_dir / source_file.name
        if _should_sync_file(source_file, dest_file):
            shutil.copy2(source_file, dest_file)
            synced += 1
        else:
            print(f"  Skipped modified file: {source_file.name}")
            skipped += 1
    
    print(f"Synced {synced} {label}, skipped {skipped} modified files")
    return synced, skipped


def _cmd_add_device_type(args: argparse.Namespace) -> None:
    """Interactively create a new device type with ports and pins."""
    from ..data_access.library_repo import LibraryRepository
    from ..tools.utilities.id_helpers import ensure_device_type_id
    
    # Required: Device ID
    device_id = args.id
    if not device_id:
        device_id = input("Device ID (e.g., D_TEMP_SENSOR): ").strip()
    device_id = ensure_device_type_id(device_id)
    
    # Extract device slug for port/pin ID generation (remove D_ prefix)
    device_slug = device_id[2:] if device_id.startswith("D_") else device_id
    
    # Required: Label
    label = args.label
    if not label:
        label = input("Label (e.g., Temperature Sensor): ").strip()
    
    # Number of ports
    num_ports = args.num_ports
    if num_ports is None:
        while True:
            num_str = input("Number of ports: ").strip()
            if num_str.isdigit() and int(num_str) > 0:
                num_ports = int(num_str)
                break
            print("Enter a positive number.")
    
    # Build ports with pins
    ports = []
    for port_num in range(1, num_ports + 1):
        print(f"\n--- Port {port_num} ---")
        port_label = input(f"Port {port_num} label: ").strip()
        
        # Number of pins for this port
        while True:
            pins_str = input(f"Number of pins in port {port_num}: ").strip()
            if pins_str.isdigit() and int(pins_str) > 0:
                num_pins = int(pins_str)
                break
            print("Enter a positive number.")
        
        # Build pins for this port
        pins = []
        for pin_num in range(1, num_pins + 1):
            pin_label = input(f"  Pin {pin_num} label: ").strip()
            pins.append({
                "id": f"X_{device_slug}_{port_num}_{pin_num}",
                "label": pin_label,
                "index": pin_num,
                "role": "other",
                "properties": {},
                "extensions": {}
            })
        
        # Build port
        ports.append({
            "id": f"P_{device_slug}_{port_num}",
            "label": port_label,
            "direction": "other",  # Default direction
            "pins": pins,
            "properties": {},
            "extensions": {}
        })
    
    # Build device type JSON
    device_data = {
        "id": device_id,
        "label": label,
        "device_class": "UNKNOWN",  # Default device class
        "ports": ports,
        "properties": {},
        "extensions": {}
    }
    
    # Save to library (with validation disabled to avoid HTTP 404 on enum schema refs)
    library_repo = LibraryRepository(
        root_dir=args.library_root / "data",
        validate_on_save=False,  # Disable validation to avoid HTTP 404 errors
    )
    try:
        library_repo.create_device_type(device_data)
        print(f"\n✓ Created device type '{device_id}' with {num_ports} port(s)")
        print(f"  Location: {args.library_root / 'data' / 'device_types'}")
    except FileExistsError:
        print(f"\n✗ Error: Device type '{device_id}' already exists")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: Failed to create device type: {e}")
        sys.exit(1)


def _cmd_add_connector(args: argparse.Namespace) -> None:
    """Interactively create a new connector type."""
    from ..data_access.library_repo import LibraryRepository
    from ..tools.utilities.id_helpers import ensure_connector_type_id
    
    # Gather connector information interactively or from args
    connector_id = args.id
    if not connector_id:
        connector_id = input("Connector ID (e.g., C:DT_06): ").strip()
    connector_id = ensure_connector_type_id(connector_id)
    
    label = args.label
    if not label:
        label = input("Label (e.g., Deutsch DT 6-pin): ").strip()
    
    pin_count = args.pin_count
    if not pin_count:
        pin_count_str = input("Pin count: ").strip()
        pin_count = int(pin_count_str)
    
    gender = args.gender
    if not gender:
        gender = input("Gender (male/female/neutral): ").strip().lower()
        if gender not in ["male", "female", "neutral"]:
            print(f"Invalid gender '{gender}'. Must be male, female, or neutral.")
            sys.exit(1)
    
    part_number = args.part_number or input("Part number (optional, press Enter to skip): ").strip() or None
    
    # Build connector type JSON
    connector_data = {
        "id": connector_id,
        "label": label,
        "pin_count": pin_count,
        "gender": gender,
    }
    
    if part_number:
        connector_data["part_number"] = part_number
    
    # Save to library (with validation disabled to avoid HTTP 404 on schema refs)
    library_repo = LibraryRepository(
        root_dir=args.library_root / "data",
        validate_on_save=False,  # Disable validation to avoid HTTP 404 errors
    )
    try:
        library_repo.save("connector_type", connector_data)
        print(f"\n✓ Created connector type '{connector_id}'")
        print(f"  Location: {args.library_root / 'data' / 'connector_types'}")
    except Exception as e:
        print(f"\n✗ Error: Failed to create connector type: {e}")
        sys.exit(1)


def _cmd_export_all_unified(args: argparse.Namespace) -> None:
    """Export unified workbook (library + project data)."""
    export_all_unified(args.project, args.output)


def _cmd_import_all_unified(args: argparse.Namespace) -> None:
    """Import unified workbook (library + project data)."""
    if not args.apply:
        raise SystemExit("import-all is destructive; re-run with --apply to proceed.")
    import_all_unified(args.project, args.workbook)


def _cmd_interactive(_: argparse.Namespace) -> None:
    print("RaceCarWiringTool Interactive CLI")
    library_root = _prompt_path("Library root", default_library_root())
    project_root = _prompt_path("Project root", default_project_root())

    while True:
        action = _prompt_choice(
            "Select an action",
            [
                ("init", "Initialize new project"),
                ("export-library", "Export library workbook"),
                ("import-library", "Import library workbook"),
                ("export-all", "Export unified workbook (library + project)"),
                ("import-all", "Import unified workbook (library + project)"),
                ("export-excel", "Export Excel workbook"),
                ("import-excel", "Import Excel workbook"),
                ("export-all-excel", "Export all Excel workbooks (test harness)"),
                ("export-views", "Export view positions to Excel"),
                ("generate-view", "Generate view from netlist"),
                ("export-drawio", "Export draw.io diagram"),
                ("import-drawio", "Import draw.io diagram"),
                ("library-sync", "Sync main library to project library"),
                ("add-connector", "Add connector type"),
                ("add-device-type", "Add device type"),
                ("validate", "Validate JSON data"),
                ("snapshot", "Create snapshot"),
                ("roots", "Change library/project roots"),
                ("exit", "Exit"),
            ],
        )

        if action == "exit":
            return
        if action == "roots":
            library_root = _prompt_path("Library root", library_root)
            project_root = _prompt_path("Project root", project_root)
            continue
        if action == "init":
            project_name = _prompt_text("Project name")
            init_root = _prompt_path("Project root", project_root)
            force = _prompt_yes_no("Overwrite if project exists?")
            _cmd_init(
                argparse.Namespace(
                    project_name=project_name,
                    project_root=init_root,
                    force=force,
                )
            )
            _print_done(init_root / project_name)
        elif action == "export-library":
            library_scope = _prompt_choice(
                "Library source",
                [
                    ("main", "Main library (default)"),
                    ("project", "Project library"),
                    ("custom", "Custom library root"),
                ],
            )
            project = None
            library_override = None
            if library_scope == "project":
                project = _prompt_text("Project name")
            elif library_scope == "custom":
                library_override = _prompt_path("Library root", library_root)
            output = _prompt_path("Output .xlsx path", Path.cwd() / "library.xlsx")
            _cmd_export_library(
                argparse.Namespace(
                    library_root=library_override,
                    project=project,
                    output=output,
                )
            )
            _print_done(output)
        elif action == "import-library":
            library_scope = _prompt_choice(
                "Library destination",
                [
                    ("main", "Main library (default)"),
                    ("project", "Project library"),
                    ("custom", "Custom library root"),
                ],
            )
            project = None
            library_override = None
            if library_scope == "project":
                project = _prompt_text("Project name")
            elif library_scope == "custom":
                library_override = _prompt_path("Library root", library_root)
            workbook = _prompt_path("Workbook .xlsx path", None)
            if not _prompt_yes_no("Apply changes to JSON data?"):
                print("Import canceled.")
                continue
            _cmd_import_library(
                argparse.Namespace(
                    library_root=library_override,
                    project=project,
                    workbook=workbook,
                    apply=True,
                )
            )
            _print_done(workbook)
        elif action == "export-all":
            project = _prompt_text("Project name")
            output = _prompt_path(
                "Output .xlsx path",
                Path.cwd() / f"{project}_unified.xlsx",
            )
            _cmd_export_all_unified(
                argparse.Namespace(
                    project=project,
                    output=output,
                )
            )
            _print_done(output)
        elif action == "import-all":
            project = _prompt_text("Project name")
            workbook = _prompt_path("Workbook .xlsx path", None)
            if not _prompt_yes_no("Apply changes to JSON data?"):
                print("Import canceled.")
                continue
            _cmd_import_all_unified(
                argparse.Namespace(
                    project=project,
                    workbook=workbook,
                    apply=True,
                )
            )
            _print_done(workbook)
        elif action == "export-excel":
            domain = _prompt_domain()
            output = _prompt_path(
                "Output .xlsx path",
                Path.cwd() / f"{_normalize_domain(domain).replace('-', '_')}.xlsx",
            )
            _cmd_export_excel(
                argparse.Namespace(
                    domain=domain,
                    output=output,
                    library_root=library_root,
                    project_root=project_root,
                )
            )
            _print_done(output)
        elif action == "import-excel":
            domain = _prompt_domain()
            workbook = _prompt_path("Workbook .xlsx path", None)
            if not _prompt_yes_no("Apply changes to JSON data?"):
                print("Import canceled.")
                continue
            _cmd_import_excel(
                argparse.Namespace(
                    domain=domain,
                    workbook=workbook,
                    apply=True,
                    library_root=library_root,
                    project_root=project_root,
                )
            )
            _print_done(workbook)
        elif action == "export-all-excel":
            output_dir = _prompt_path(
                "Output directory",
                Path.cwd() / "exports" / datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"),
            )
            _cmd_export_all_excel(
                argparse.Namespace(
                    output_dir=output_dir,
                    library_root=library_root,
                    project_root=project_root,
                )
            )
            _print_done(output_dir)
        elif action == "export-views":
            output = _prompt_path("Output .xlsx path", Path.cwd() / "views.xlsx")
            _cmd_export_views(
                argparse.Namespace(
                    output=output,
                    project_root=project_root,
                )
            )
            _print_done(output)
        elif action == "generate-view":
            project_name = _prompt_text("Project name")
            view_type_choice = _prompt_choice(
                "View type",
                [
                    ("harness-overview", "Harness overview"),
                    ("power-distribution", "Power distribution"),
                    ("can-bus", "CAN bus"),
                    ("sensor-cluster", "Sensor cluster"),
                    ("custom", "Custom"),
                ],
            )
            if view_type_choice == "custom":
                view_type = _prompt_text("Custom view type")
            else:
                view_type = view_type_choice
            view_id = _prompt_optional_text("View id")
            save = _prompt_yes_no("Save view to disk?")
            _cmd_generate_view(
                argparse.Namespace(
                    project_name=project_name,
                    view_type=view_type,
                    view_id=view_id,
                    no_save=not save,
                )
            )
        elif action == "export-drawio":
            view = _prompt_text("View id")
            output = _prompt_path("Output .drawio path", Path.cwd() / f"{view}.drawio")
            _cmd_export_drawio(
                argparse.Namespace(
                    view=view,
                    output=output,
                    project_root=project_root,
                )
            )
            _print_done(output)
        elif action == "import-drawio":
            view = _prompt_text("View id")
            diagram = _prompt_path("Input .drawio path", None)
            allow_structural = _prompt_yes_no("Allow structural changes?")
            if not _prompt_yes_no("Apply changes to JSON data?"):
                print("Import canceled.")
                continue
            _cmd_import_drawio(
                argparse.Namespace(
                    view=view,
                    diagram=diagram,
                    apply=True,
                    allow_structural_changes=allow_structural,
                    project_root=project_root,
                )
            )
            _print_done(diagram)
        elif action == "library-sync":
            project = _prompt_text("Project name")
            sync_mode = _prompt_choice(
                "Sync mode",
                [
                    ("all", "All library files"),
                    ("device-type", "Specific device type"),
                    ("connector-type", "Specific connector type"),
                    ("enum", "Specific enum"),
                    ("templates", "Template files"),
                    ("views", "View templates"),
                ],
            )
            device_type = None
            connector_type = None
            enum_name = None
            if sync_mode == "device-type":
                device_type = _prompt_text("Device type id")
            elif sync_mode == "connector-type":
                connector_type = _prompt_text("Connector type id")
            elif sync_mode == "enum":
                enum_name = _prompt_text("Enum name")
            _cmd_library_sync(
                argparse.Namespace(
                    project=project,
                    all=sync_mode == "all",
                    device_type=device_type,
                    connector_type=connector_type,
                    enum=enum_name,
                    templates=sync_mode == "templates",
                    views=sync_mode == "views",
                )
            )
        elif action == "add-connector":
            connector_id = _prompt_optional_text("Connector ID (e.g., C:DT_06)")
            label = _prompt_optional_text("Label")
            pin_count = _prompt_optional_int("Pin count")
            gender = _prompt_optional_text("Gender (male/female/neutral)")
            part_number = _prompt_optional_text("Part number")
            _cmd_add_connector(
                argparse.Namespace(
                    id=connector_id,
                    label=label,
                    pin_count=pin_count,
                    gender=gender,
                    part_number=part_number,
                    library_root=library_root,
                )
            )
        elif action == "add-device-type":
            device_id = _prompt_optional_text("Device ID (e.g., D_TEMP_SENSOR)")
            label = _prompt_optional_text("Label")
            num_ports = _prompt_optional_int("Number of ports")
            _cmd_add_device_type(
                argparse.Namespace(
                    id=device_id,
                    label=label,
                    num_ports=num_ports,
                    library_root=library_root,
                )
            )
        elif action == "validate":
            mode = _prompt_choice("Validation mode", [("strict", "Strict"), ("warn", "Warn")])
            validate_references = _prompt_yes_no("Validate references?")
            _cmd_validate(
                argparse.Namespace(
                    mode=mode,
                    library_root=library_root,
                    project_root=project_root,
                    library_schema_dir=None,
                    project_schema_dir=None,
                    validate_references=validate_references,
                )
            )
            print("Validation complete.")
        elif action == "snapshot":
            tag = _prompt_text("Snapshot tag")
            output_root = _prompt_path("Snapshot output root", Path.cwd() / "snapshots")
            overwrite = _prompt_yes_no("Overwrite if tag exists?")
            _cmd_snapshot(
                argparse.Namespace(
                    tag=tag,
                    output_root=output_root,
                    library_root=library_root,
                    project_root=project_root,
                    overwrite=overwrite,
                )
            )
            _print_done(output_root / tag)


def _prompt_choice(prompt: str, options: Sequence[Tuple[str, str]]) -> str:
    print()
    print(prompt + ":")
    for idx, (_, label) in enumerate(options, start=1):
        print(f"  {idx}. {label}")
    while True:
        choice = input("> ").strip()
        if not choice:
            continue
        if choice.isdigit():
            index = int(choice)
            if 1 <= index <= len(options):
                return options[index - 1][0]
        matches = [key for key, label in options if choice.lower() in {key, label.lower()}]
        if matches:
            return matches[0]
        print("Invalid choice. Enter a number from the list.")


def _prompt_domain() -> str:
    return _prompt_choice(
        "Select Excel domain",
        [
            ("device-types", "Device types (library)"),
            ("device-instances", "Device instances (project)"),
            ("netlist", "Netlist (project)"),
        ],
    )


def _prompt_text(prompt: str) -> str:
    while True:
        value = input(f"{prompt}: ").strip()
        if value:
            return value
        print("Value is required.")


def _prompt_optional_text(prompt: str) -> str | None:
    value = input(f"{prompt} (optional, press Enter to skip): ").strip()
    return value or None


def _prompt_optional_int(prompt: str) -> int | None:
    while True:
        value = input(f"{prompt} (optional, press Enter to skip): ").strip()
        if not value:
            return None
        if value.isdigit():
            return int(value)
        print("Enter a whole number or leave blank.")


def _prompt_path(prompt: str, default: Path | None) -> Path:
    if default is not None:
        raw = input(f"{prompt} [{default}]: ").strip()
        value = raw or str(default)
    else:
        value = _prompt_text(prompt)
    return Path(value).expanduser()


def _prompt_yes_no(prompt: str) -> bool:
    while True:
        value = input(f"{prompt} [y/n]: ").strip().lower()
        if value in {"y", "yes"}:
            return True
        if value in {"n", "no"}:
            return False
        print("Please enter y or n.")


def _print_done(path: Path) -> None:
    print(f"Done: {Path(path).resolve()}")


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO)
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command is None:
            _cmd_interactive(args)
            return
        args.func(args)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
