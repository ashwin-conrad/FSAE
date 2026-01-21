# Module Reference

Architecture and API documentation for `racecar-wiring-tool` Python modules.

**Package:** `racecar_wiring_tool`  
**Location:** `src/racecar_wiring_tool/`

---

## Module Overview

```
racecar_wiring_tool/
├── tools/
│   ├── cli.py                      # Main CLI entry point
│   ├── excel/                      # Excel import/export
│   ├── drawio/                     # Draw.io import/export
│   └── validation/                 # Schema validation
├── data_access/                    # Repository pattern (JSON CRUD)
├── config/                         # Configuration management
├── library/                        # Library data and schemas
├── projects/                       # Project schemas
└── drawio/                         # Draw.io templates and schemas
```

---

## 1. Data Access Layer

### 1.1 `data_access._base_repo.BaseJsonRepository`

**Location:** `src/racecar_wiring_tool/data_access/_base_repo.py`

**Purpose:** Base class for JSON file repositories with schema validation.

#### Type Aliases

```python
JsonDict = Dict[str, Any]  # JSON object type
```

#### Constructor

```python
def __init__(
    self,
    root_dir: Path | str,
    schema_dir: Path | str,
    *,
    validate_on_load: bool = True,
    validate_on_save: bool = True,
) -> None
```

**Parameters:**
- `root_dir`: Root directory for JSON files
- `schema_dir`: Directory containing JSON schemas
- `validate_on_load`: Validate JSON against schema on load
- `validate_on_save`: Validate JSON against schema on save

#### Methods

##### `get(object_type: str, object_id: str) -> JsonDict`

Load a JSON object by type and ID.

**Returns:** Parsed JSON as dictionary

**Raises:** `FileNotFoundError` if object doesn't exist

##### `list(object_type: str) -> Dict[str, JsonDict]`

List all objects of a given type.

**Returns:** Dictionary keyed by object ID

##### `save(object_type: str, obj: JsonDict) -> Path`

Save a JSON object (deterministic, atomic write).

**Returns:** Path to saved file

**Raises:** `ValidationError` if schema validation fails

##### `_object_path(object_type: str, object_id: str) -> Path`

Get file path for an object.

**Returns:** `{root_dir}/{object_type}s/{object_id}.json`

---

### 1.2 `data_access.library_repo.LibraryRepository`

**Location:** `src/racecar_wiring_tool/data_access/library_repo.py`

**Purpose:** Repository for library-level reference data (device types, connector types, enums).

**Inherits:** `BaseJsonRepository`

#### Constructor

```python
def __init__(
    self,
    root_dir: Path | str | None = None,
    schema_dir: Path | str | None = None,
    *,
    enums_dir: Path | str | None = None,
    validate_on_load: bool = True,
    validate_on_save: bool = True,
    validate_enum_schema: bool = True,
) -> None
```

**Defaults:** Resolved from `config/paths.json`

#### Device Type Methods

##### `get_device_type(device_type_id: str) -> JsonDict`

Return a device type by ID.

##### `list_device_types() -> Dict[str, JsonDict]`

Return all device types keyed by ID.

##### `create_device_type(obj: JsonDict) -> Path`

Create a new device type (append-only).

**Raises:** `FileExistsError` if ID already exists

##### `update_device_type(obj: JsonDict) -> Path`

Update an existing device type.

**Raises:** `FileNotFoundError` if ID doesn't exist

##### `delete_device_type(device_type_id: str) -> None`

**Not implemented** - Device types are append-only.

#### Enum Methods

##### `list_enums() -> List[str]`

Return available enum names (file stems).

##### `get_enum(name: str) -> JsonDict`

Load an enum JSON file by name (without extension).

##### `save_enum(name: str, payload: JsonDict) -> Path`

Save an enum JSON file deterministically.

**Validates:** Enum payloads are valid Draft 7 JSON schemas

---

### 1.3 `data_access.project_repo.ProjectRepository`

**Location:** `src/racecar_wiring_tool/data_access/project_repo.py`

**Purpose:** Repository for project-level data (device instances, nets, views) with project-local library resolution.

**Inherits:** `BaseJsonRepository`

#### Constructor

```python
def __init__(
    self,
    root_dir: Path | str | None = None,
    schema_dir: Path | str | None = None,
    *,
    validate_on_load: bool = True,
    validate_on_save: bool = True,
    library_repo: LibraryRepository | None = None,
) -> None
```

**Features:**
- Two-tier library resolution (project library → main library)
- Automatic fallback to main library

#### Device Instance Methods

##### `get_device_instance(instance_id: str) -> JsonDict`
##### `list_device_instances() -> Dict[str, JsonDict]`
##### `create_device_instance(obj: JsonDict) -> Path`
##### `update_device_instance(obj: JsonDict) -> Path`

#### Net Methods

##### `get_net(net_id: str) -> JsonDict`
##### `list_nets() -> Dict[str, JsonDict]`
##### `create_net(obj: JsonDict) -> Path`
##### `update_net(obj: JsonDict) -> Path`

#### View Methods

##### `get_view(view_id: str) -> JsonDict`
##### `list_views() -> Dict[str, JsonDict]`
##### `create_view(obj: JsonDict) -> Path`
##### `update_view(obj: JsonDict) -> Path`

#### Library Resolution Methods

##### `get_device_type(device_type_id: str) -> JsonDict`

Resolve device type from project library first, then fallback to main library.

##### `list_device_types() -> Dict[str, JsonDict]`

List all device types (project library overrides main library types with same ID).

##### `get_connector_type(connector_type_id: str) -> JsonDict`
##### `list_connector_types() -> Dict[str, JsonDict]`

Similar resolution for connector types.

---

### 1.4 `data_access.layout_repo.LayoutRepository`

**Location:** `src/racecar_wiring_tool/data_access/layout_repo.py`

**Purpose:** Repository for layout and style configurations.

*Note: Implementation details to be documented after code review.*

---

## 2. Configuration Management

### 2.1 `config.paths`

**Location:** `src/racecar_wiring_tool/config/paths.py`

**Purpose:** Dynamic path resolution from `config/paths.json`.

#### PathConfig Dataclass

```python
@dataclass(frozen=True)
class PathConfig:
    library_root: Path
    library_schema_dir: Path
    library_enums_dir: Path
    library_data_dir: Path
    project_root: Path
    project_schema_dir: Path
    drawio_schema_dir: Path
    drawio_templates_dir: Path
```

#### Functions

##### `path_config() -> PathConfig`

Return cached PathConfig instance (loaded from `config/paths.json`).

##### `package_root() -> Path`

Return package root directory.

##### Default Path Functions

```python
def default_library_root() -> Path
def default_library_schema_dir() -> Path
def default_library_enums_dir() -> Path
def default_library_data_dir() -> Path
def default_project_root() -> Path
def default_project_schema_dir() -> Path
def default_drawio_schema_dir() -> Path
def default_drawio_templates_dir() -> Path
```

All paths resolved relative to package root.

---

## 3. Excel Tools

### 3.1 Export Modules

**Location:** `src/racecar_wiring_tool/tools/excel/`

#### `export_device_types(library_root: Path, output: Path) -> None`

Export device types to Excel workbook.

**File:** `export_device_types.py`

#### `export_instances(project_root: Path, output: Path) -> None`

Export device instances to Excel workbook.

**File:** `export_instances.py`

#### `export_netlist(project_root: Path, output: Path) -> None`

Export nets to Excel workbook.

**File:** `export_netlist.py`

#### `export_library_workbook(library_root: Path, output: Path) -> None`

Export hierarchical library (device types, connector types, enums) to Excel workbook.

**File:** `export_library.py`

#### `export_all_unified(project_name: str, output: Path) -> None`

Export unified workbook (library + project data) for a project.

**File:** `export_all.py`

---

### 3.2 Import Modules

**Location:** `src/racecar_wiring_tool/tools/excel/`

#### `import_device_types(library_root: Path, workbook: Path) -> None`

Import device types from Excel workbook.

**File:** `import_device_types.py`

#### `import_instances(project_root: Path, workbook: Path) -> None`

Import device instances from Excel workbook.

**File:** `import_instances.py`

#### `import_netlist(project_root: Path, workbook: Path) -> None`

Import nets from Excel workbook.

**File:** `import_netlist.py`

#### `import_library_workbook(library_root: Path, workbook: Path) -> None`

Import hierarchical library from Excel workbook with additive port/pin merging.

**File:** `import_library.py`

#### `import_all_unified(project_name: str, workbook: Path) -> None`

Import unified workbook (library + project data) for a project.

**File:** `import_all.py`

---

### 3.3 Common Excel Utilities

**Location:** `src/racecar_wiring_tool/tools/excel/common.py`

*Note: Implementation details to be documented after code review.*

---

## 4. Draw.io Tools

### 4.1 `drawio.export_drawio`

**Location:** `src/racecar_wiring_tool/tools/drawio/export_drawio.py`

#### `export_drawio(project_root: Path, view_id: str, output: Path) -> None`

Export a project view to a draw.io diagram.

**Parameters:**
- `project_root`: Project root directory
- `view_id`: View identifier to export
- `output`: Output .drawio file path

---

### 4.2 `drawio.import_drawio`

**Location:** `src/racecar_wiring_tool/tools/drawio/import_drawio.py`

#### `import_drawio(project_root: Path, diagram: Path, view_id: str, *, allow_structural_changes: bool = False) -> None`

Import layout updates from a draw.io diagram into a view.

**Parameters:**
- `project_root`: Project root directory
- `diagram`: Input .drawio file path
- `view_id`: View identifier to update
- `allow_structural_changes`: Allow structural updates (add/remove nodes/edges)

---

### 4.3 `drawio.generate_view`

**Location:** `src/racecar_wiring_tool/tools/drawio/generate_view.py`

#### `generate_view_from_config(project_name: str, view_type_key: str, view_id: str | None = None, *, save: bool = True) -> JsonDict`

Generate a view from project netlist with topology filtering.

**Parameters:**
- `project_name`: Project name (folder in projects directory)
- `view_type_key`: View type: `harness-overview`, `power-distribution`, `can-bus`, `sensor-cluster`
- `view_id`: Custom view ID (default: auto-generated)
- `save`: Save view to disk (default: True)

**Returns:** View JSON dictionary

**View Types:**
- `harness-overview`: All devices and nets
- `power-distribution`: Power and ground nets only
- `can-bus`: CAN nets and devices
- `sensor-cluster`: Sensor devices and signal nets

---

## 5. Validation

### 5.1 `validation.schema_enforcer.SchemaEnforcer`

**Location:** `src/racecar_wiring_tool/tools/validation/schema_enforcer.py`

**Purpose:** JSON Schema validation for library and project data.

#### Constructor

```python
def __init__(
    self,
    library_root: Path,
    project_root: Path,
    library_schema_dir: Path | None = None,
    project_schema_dir: Path | None = None,
) -> None
```

#### Methods

##### `validate_all(mode: str = "strict") -> List[ValidationIssue]`

Validate all JSON files against schemas.

**Parameters:**
- `mode`: `"strict"` (exit non-zero on errors) or `"warn"` (log only)

**Returns:** List of validation issues

---

## 6. CLI

### 6.1 `tools.cli`

**Location:** `src/racecar_wiring_tool/tools/cli.py`

**Purpose:** Main CLI entry point.

#### Entry Point

```python
def main(argv: list[str] | None = None) -> None
```

**Registered as:** `racecar-wiring` in `pyproject.toml`

#### Command Handlers

All CLI commands are implemented as handler functions:

```python
def _cmd_export_excel(args: argparse.Namespace) -> None
def _cmd_import_excel(args: argparse.Namespace) -> None
def _cmd_export_drawio(args: argparse.Namespace) -> None
def _cmd_import_drawio(args: argparse.Namespace) -> None
def _cmd_validate(args: argparse.Namespace) -> None
def _cmd_snapshot(args: argparse.Namespace) -> None
def _cmd_init(args: argparse.Namespace) -> None
def _cmd_generate_view(args: argparse.Namespace) -> None
def _cmd_export_library(args: argparse.Namespace) -> None
def _cmd_import_library(args: argparse.Namespace) -> None
def _cmd_library_sync(args: argparse.Namespace) -> None
def _cmd_export_all_unified(args: argparse.Namespace) -> None
def _cmd_import_all_unified(args: argparse.Namespace) -> None
def _cmd_interactive(args: argparse.Namespace) -> None
```

See [CLI Reference](cli.md) for detailed command documentation.

---

## 7. Library Structure

### 7.1 `library/`

**Location:** `src/racecar_wiring_tool/library/`

**Purpose:** Main library data and schemas (reusable definitions).

#### Directory Structure

```
library/
├── data/
│   ├── device_types/           # Device type JSON files
│   │   ├── ecu-primary.json
│   │   └── ...
│   └── connector_types/        # Connector type JSON files
│       └── ...
├── enums/                      # Enum JSON files (valid values)
│   ├── class_enums.json
│   ├── subclass_enums.json
│   ├── electrical_class_enums.json
│   ├── safety_critical_enums.json
│   ├── signal_role_enums.json
│   └── voltage_domain_enums.json
└── schemas/                    # JSON schemas for library data
    ├── device_type.schema.json
    ├── connector_type.schema.json
    ├── port_type.schema.json
    └── pin_type.schema.json
```

---

### 7.2 `projects/`

**Location:** `src/racecar_wiring_tool/projects/`

**Purpose:** Project-specific data and schemas.

#### Directory Structure

```
projects/
├── schemas/                    # JSON schemas for project data
│   ├── device_instance.schema.json
│   ├── net.schema.json
│   ├── view.schema.json
│   ├── view_node.schema.json
│   └── view_edge.schema.json
└── <project-name>/             # Individual projects
    ├── device_instances/       # Device instance JSON files
    ├── nets/                   # Net JSON files
    ├── views/                  # View JSON files
    └── library/                # Project-local library (overrides)
        ├── device_types/
        ├── connector_types/
        ├── enums/
        └── schemas/
```

---

### 7.3 `drawio/`

**Location:** `src/racecar_wiring_tool/drawio/`

**Purpose:** Draw.io templates and schemas.

#### Directory Structure

```
drawio/
├── schemas/
│   └── drawio_mapping.schema.json
└── templates/
    └── template.drawio
```

---

## 8. Design Patterns

### 8.1 Repository Pattern

All data access uses the repository pattern:
- **Separation of concerns:** Data access logic separated from business logic
- **Schema validation:** Automatic validation on load/save
- **Atomic writes:** Temporary file + rename for safe writes
- **Deterministic output:** Sorted JSON keys, consistent formatting

### 8.2 Two-Tier Library Resolution

Projects can override main library definitions:
1. Check project-local library first
2. Fallback to main library if not found

**Benefits:**
- Project-specific customizations
- Isolation of project changes
- Easy sync from main library

### 8.3 Destructive Operation Protection

Destructive operations (import, sync) require `--apply` flag:
- Prevents accidental data loss
- Explicit user confirmation
- Clear error messages if flag is missing

---

## 9. Extension Points

### 9.1 Adding New Excel Domains

1. Create exporter in `tools/excel/export_<domain>.py`
2. Create importer in `tools/excel/import_<domain>.py`
3. Add to `EXCEL_HANDLERS` in `cli.py`
4. Add domain aliases to `DOMAIN_ALIASES`

### 9.2 Adding New View Types

1. Add view type to `generate_view.py`
2. Implement topology filter logic
3. Update `generate-view` command help text

### 9.3 Adding New Validation Rules

1. Update JSON schemas in `library/schemas/` or `projects/schemas/`
2. Re-run validation with `racecar-wiring validate`

---

## 10. Code Quality

### 10.1 Type Hints

All modules use Python 3.9+ type hints:
- `from __future__ import annotations` for forward references
- `Path | str` union types
- `JsonDict = Dict[str, Any]` type alias

### 10.2 Error Handling

- **FileNotFoundError:** Object doesn't exist
- **FileExistsError:** Object already exists (create-only operations)
- **ValueError:** Invalid input (unknown domain, invalid ID, etc.)
- **SystemExit:** CLI errors (missing --apply flag, validation failure, etc.)

### 10.3 Atomic File Writes

All JSON writes use atomic pattern:
1. Write to temporary file (`.tmp` suffix)
2. Replace original file with `tmp_path.replace(path)`
3. Ensures no corrupted files on crash

---

## See Also

- [CLI Reference](cli.md) - All CLI commands
- [Input Formats](inputs.md) - JSON schemas and configurations
- [Output Formats](outputs.md) - Excel and Draw.io structures
- [Overview](../overview/index.md) - Workflows and quick start
