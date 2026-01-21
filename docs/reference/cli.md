# CLI Command Reference

Complete reference for all `racecar-wiring` CLI commands.

**Entry Point:** `racecar-wiring` (defined in pyproject.toml: `racecar_wiring_tool.tools.cli:main`)

---

## Table of Contents

1. [interactive](#interactive) - Interactive menu-driven CLI
2. [init](#init) - Initialize new project
3. [export-excel](#export-excel) - Export domain to Excel
4. [import-excel](#import-excel) - Import domain from Excel
5. [export-library](#export-library) - Export hierarchical library workbook
6. [import-library](#import-library) - Import hierarchical library workbook
7. [export-all](#export-all) - Export unified workbook (library + project)
8. [import-all](#import-all) - Import unified workbook
9. [export-all-excel](#export-all-excel) - Export all Excel domains to directory
10. [export-drawio](#export-drawio) - Export view to Draw.io
11. [import-drawio](#import-drawio) - Import Draw.io layout to view
12. [generate-view](#generate-view) - Generate view from netlist
13. [library-sync](#library-sync) - Sync main library to project library
14. [validate](#validate) - Validate JSON against schemas
15. [snapshot](#snapshot) - Create timestamped snapshot

---

## interactive

Launch interactive menu-driven CLI.

### Usage

```bash
racecar-wiring interactive
```

### Description

Provides a menu-driven interface for users who prefer guided workflows. Prompts for library root, project root, and action selection.

### Interactive Menu Options

- **export-excel** - Export Excel workbook
- **import-excel** - Import Excel workbook
- **export-all-excel** - Export all Excel workbooks (test harness)
- **export-drawio** - Export draw.io diagram
- **import-drawio** - Import draw.io diagram
- **validate** - Validate JSON data
- **snapshot** - Create snapshot
- **roots** - Change library/project roots
- **exit** - Exit interactive mode

### Example Session

```bash
$ racecar-wiring interactive
RaceCarWiringTool Interactive CLI
Library root [library]: library
Project root [projects]: projects

Select an action:
  1. Export Excel workbook
  2. Import Excel workbook
  3. Export all Excel workbooks (test harness)
  4. Export draw.io diagram
  5. Import draw.io diagram
  6. Validate JSON data
  7. Create snapshot
  8. Change library/project roots
  9. Exit
> 1

Select Excel domain:
  1. Device types (library)
  2. Device instances (project)
  3. Netlist (project)
> 1

Output .xlsx path [device_types.xlsx]: library.xlsx
Done: library.xlsx
```

---

## init

Initialize a new project directory structure.

### Usage

```bash
racecar-wiring init PROJECT_NAME [--project-root PATH] [--force]
```

### Arguments

- `PROJECT_NAME` - Name of the project to create (required)

### Options

- `--project-root PATH` - Root directory where project will be created (default: from config/paths.json)
- `--force` - Overwrite existing project directory if it exists

### Description

Creates a new project directory with:
- Standard subdirectories (device_instances, nets, views, schemas)
- Project-local library (copied from main library)
- Project schemas
- Draw.io template
- `.gitkeep` files in empty directories

### Example

```bash
# Create new project UA-28
racecar-wiring init UA-28

# Result:
# projects/UA-28/
#   ├── device_instances/
#   ├── nets/
#   ├── views/
#   ├── schemas/
#   ├── library/
#   │   ├── device_types/
#   │   ├── connector_types/
#   │   ├── enums/
#   │   ├── schemas/
#   │   └── library.xlsx
#   └── UA-28.drawio

# Overwrite existing project
racecar-wiring init UA-28 --force
```

### Output

```
Initializing project 'UA-28' at projects/UA-28...
  ✓ Copied project schemas from schemas
  ✓ Copied draw.io template as UA-28.drawio
  ✓ Copied 15 device types to project library
  ✓ Copied 6 enum files to project library
  ✓ Copied library schemas to project
  Generating library.xlsx workbook...
  ✓ Created library.xlsx with device types, connector types, and enums
  ✓ Created directory structure
  ✓ Project initialized successfully at projects/UA-28

Next steps:
  - Edit library in Excel: projects/UA-28/library/library.xlsx
  - Add device instances to: projects/UA-28/device_instances
  - Add nets to: projects/UA-28/nets
  - Add views to: projects/UA-28/views
  - Generate diagrams: racecar-wiring generate-view UA-28 --type harness-overview
```

---

## export-excel

Export JSON data to an Excel workbook (domain-specific).

### Usage

```bash
racecar-wiring export-excel DOMAIN OUTPUT [--library-root PATH] [--project-root PATH]
```

### Arguments

- `DOMAIN` - Domain to export: `device-types`, `device-instances`, `netlist` (required)
- `OUTPUT` - Path to the output .xlsx file (required)

### Options

- `--library-root PATH` - Root directory for library JSON data (default: from config/paths.json)
- `--project-root PATH` - Root directory for project JSON data (default: from config/paths.json)

### Domain Aliases

- `device-types`: device-type, device_types, device_type
- `device-instances`: device-instance, device_instances, device_instance
- `netlist`: net, nets

### Examples

```bash
# Export library device types
racecar-wiring export-excel device-types device_types.xlsx

# Export project device instances
racecar-wiring export-excel device-instances instances.xlsx --project-root ./projects/UA-28

# Export netlist
racecar-wiring export-excel netlist netlist.xlsx --project-root ./projects/UA-28
```

### Scope Resolution

- `device-types` → Uses `--library-root`
- `device-instances` → Uses `--project-root`
- `netlist` → Uses `--project-root`

---

## import-excel

Import JSON data from an Excel workbook (domain-specific).

### Usage

```bash
racecar-wiring import-excel DOMAIN WORKBOOK --apply [--library-root PATH] [--project-root PATH]
```

### Arguments

- `DOMAIN` - Domain to import: `device-types`, `device-instances`, `netlist` (required)
- `WORKBOOK` - Path to the input .xlsx file (required)

### Options

- `--apply` - **Required flag** to confirm destructive operation
- `--library-root PATH` - Root directory for library JSON data
- `--project-root PATH` - Root directory for project JSON data

### Description

**⚠️ Destructive operation:** Overwrites existing JSON files. Requires `--apply` flag.

Parses Excel workbook and writes JSON files to appropriate directories based on domain.

### Examples

```bash
# Import device types (--apply required)
racecar-wiring import-excel device-types device_types.xlsx --apply

# Import device instances
racecar-wiring import-excel device-instances instances.xlsx --apply --project-root ./projects/UA-28

# Import netlist
racecar-wiring import-excel netlist netlist.xlsx --apply --project-root ./projects/UA-28
```

### Error Handling

```bash
# Forgot --apply flag
$ racecar-wiring import-excel device-types device_types.xlsx
Error: import-excel is destructive; re-run with --apply to proceed.
```

---

## export-library

Export library (device types, connector types, enums) to hierarchical Excel workbook.

### Usage

```bash
racecar-wiring export-library OUTPUT [--library-root PATH] [--project PROJECT_NAME]
```

### Arguments

- `OUTPUT` - Path to the output .xlsx file (required)

### Options

- `--library-root PATH` - Library root directory (main library or project library path)
- `--project PROJECT_NAME` - Project name (exports project-local library instead of main library)

### Description

Exports entire library structure to a single hierarchical Excel workbook:
- Device types with nested ports and pins
- Connector types
- Enums

### Examples

```bash
# Export main library
racecar-wiring export-library library.xlsx

# Export project-local library
racecar-wiring export-library --project UA-28 ua28-library.xlsx

# Export specific library root
racecar-wiring export-library --library-root ./custom-library library.xlsx
```

### Workbook Structure

- **DeviceTypes** sheet - Device type metadata
- **Ports** sheet - Port definitions (nested under device types)
- **Pins** sheet - Pin definitions (nested under ports)
- **ConnectorTypes** sheet - Connector type definitions
- **Enums** sheets - One sheet per enum file (class, subclass, voltage_domain, etc.)

---

## import-library

Import library from hierarchical Excel workbook with additive port/pin merging.

### Usage

```bash
racecar-wiring import-library WORKBOOK --apply [--library-root PATH] [--project PROJECT_NAME]
```

### Arguments

- `WORKBOOK` - Path to the input .xlsx file (required)

### Options

- `--apply` - **Required flag** to confirm destructive operation
- `--library-root PATH` - Library root directory
- `--project PROJECT_NAME` - Project name (imports to project-local library instead of main library)

### Description

**⚠️ Destructive operation:** Requires `--apply` flag.

Imports library from Excel with **additive port/pin merging**:
- New ports/pins are added to device types
- Existing ports/pins are updated
- Ports/pins not in Excel are preserved (not deleted)

### Examples

```bash
# Import to main library
racecar-wiring import-library library.xlsx --apply

# Import to project-local library
racecar-wiring import-library --project UA-28 ua28-library.xlsx --apply
```

### Output

```
Imported library to library from library.xlsx
```

---

## export-all

Export unified workbook (library + project data) for a project.

### Usage

```bash
racecar-wiring export-all PROJECT OUTPUT
```

### Arguments

- `PROJECT` - Project name to export (required)
- `OUTPUT` - Path to the output .xlsx file (required)

### Description

Exports everything in a single Excel workbook:
- Library (device types, connector types, enums)
- Device instances
- Nets

Useful for:
- Sharing complete project data
- Bulk data migration
- Excel-first workflows

### Example

```bash
# Export unified workbook for UA-28
racecar-wiring export-all UA-28 UA-28-complete.xlsx
```

---

## import-all

Import unified workbook (library + project data) for a project.

### Usage

```bash
racecar-wiring import-all PROJECT WORKBOOK --apply
```

### Arguments

- `PROJECT` - Project name to import to (required)
- `WORKBOOK` - Path to the input .xlsx file (required)

### Options

- `--apply` - **Required flag** to confirm destructive operation

### Description

**⚠️ Destructive operation:** Requires `--apply` flag.

Imports all data from unified workbook:
- Library updates
- Device instances
- Nets

### Example

```bash
# Import unified workbook
racecar-wiring import-all UA-28 UA-28-complete.xlsx --apply
```

---

## export-all-excel

Export all Excel domains to a directory (test harness).

### Usage

```bash
racecar-wiring export-all-excel [--output-dir PATH] [--library-root PATH] [--project-root PATH]
```

### Options

- `--output-dir PATH` - Directory for exported workbooks (default: `exports/YYYYMMDD_HHMMSS`)
- `--library-root PATH` - Root directory for library JSON data
- `--project-root PATH` - Root directory for project JSON data

### Description

Exports all domains to separate workbooks in a timestamped directory:
- `device_types.xlsx`
- `device_instances.xlsx`
- `netlist.xlsx`

Useful for:
- Bulk export for backup
- Testing export functionality
- Generating multiple workbooks at once

### Example

```bash
# Export all domains with default timestamped directory
racecar-wiring export-all-excel --project-root ./projects/UA-28

# Result:
# exports/20260120_143000/
#   ├── device_types.xlsx
#   ├── device_instances.xlsx
#   └── netlist.xlsx

# Export to specific directory
racecar-wiring export-all-excel --output-dir ./backup --project-root ./projects/UA-28
```

---

## export-drawio

Export a project view to a draw.io diagram.

### Usage

```bash
racecar-wiring export-drawio --view VIEW_ID OUTPUT [--project-root PATH]
```

### Arguments

- `OUTPUT` - Path to the output .drawio file (required)

### Options

- `--view VIEW_ID` - **Required:** View identifier to export
- `--project-root PATH` - Root directory for project JSON data

### Description

Exports a view (nodes and edges) to a draw.io diagram file. The diagram includes:
- Device nodes
- Port nodes
- Waypoint nodes
- Edges (wire connections)
- Layout (positions from view JSON)

### Example

```bash
# Export view to draw.io
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/UA-28 diagram.drawio

# Open diagram.drawio in draw.io desktop app for visual editing
```

---

## import-drawio

Import layout updates from a draw.io diagram into a view.

### Usage

```bash
racecar-wiring import-drawio --view VIEW_ID DIAGRAM --apply [--allow-structural-changes] [--project-root PATH]
```

### Arguments

- `DIAGRAM` - Path to the input .drawio file (required)

### Options

- `--view VIEW_ID` - **Required:** View identifier to update
- `--apply` - **Required flag** to confirm destructive operation
- `--allow-structural-changes` - Allow structural updates when draw.io differs from JSON
- `--project-root PATH` - Root directory for project JSON data

### Description

**⚠️ Destructive operation:** Requires `--apply` flag.

Imports layout changes from draw.io back to view JSON:
- Updates node positions (x, y coordinates)
- Optionally allows structural changes (add/remove nodes/edges)

**Default behavior:** Layout-only synchronization (positions only)  
**With `--allow-structural-changes`:** Structural changes allowed (add/remove nodes/edges)

### Examples

```bash
# Import layout changes only
racecar-wiring import-drawio --view harness-overview-01 diagram.drawio --apply --project-root ./projects/UA-28

# Allow structural changes (add/remove nodes/edges)
racecar-wiring import-drawio --view harness-overview-01 diagram.drawio --apply --allow-structural-changes --project-root ./projects/UA-28
```

---

## generate-view

Generate a view from project netlist with topology filtering.

### Usage

```bash
racecar-wiring generate-view PROJECT_NAME --type VIEW_TYPE [--output VIEW_ID] [--no-save]
```

### Arguments

- `PROJECT_NAME` - Name of the project (folder name in projects directory) (required)

### Options

- `--type VIEW_TYPE` - **Required:** View type: `harness-overview`, `power-distribution`, `can-bus`, `sensor-cluster`
- `--output VIEW_ID` - Custom view ID (default: auto-generated from type)
- `--no-save` - Generate view without saving to disk (for testing)

### Description

Generates a view from project netlist with automatic topology filtering based on view type.

### View Types

| View Type | Filter Criteria | Typical Use |
|-----------|-----------------|-------------|
| `harness-overview` | All devices and nets | Full harness diagram |
| `power-distribution` | Power and ground nets only | Power tree analysis |
| `can-bus` | CAN nets and devices | CAN network topology |
| `sensor-cluster` | Sensor devices and signal nets | Sensor wiring diagram |

### Examples

```bash
# Generate harness overview (auto-save)
racecar-wiring generate-view UA-28 --type harness-overview

# Generate power distribution with custom view ID
racecar-wiring generate-view UA-28 --type power-distribution --output power-dist-v2

# Generate CAN bus view without saving (test mode)
racecar-wiring generate-view UA-28 --type can-bus --no-save
```

### Output

```
Generating harness-overview view for project 'UA-28'...
✓ View generated and saved: harness-overview-01
  - 45 nodes created
  - 67 edges created
  - 12 devices, 28 ports, 5 waypoints

Next steps:
  - Export to draw.io: racecar-wiring export-drawio --view harness-overview-01 output.drawio
```

---

## library-sync

Sync library files from main library to project library (selective or all).

### Usage

```bash
racecar-wiring library-sync PROJECT [--all] [--device-type ID] [--connector-type ID] [--enum NAME] [--templates] [--views]
```

### Arguments

- `PROJECT` - Project name to sync library files to (required)

### Options (mutually exclusive)

- `--all` - Sync all library files (skips modified project files)
- `--device-type ID` - Sync specific device type by ID
- `--connector-type ID` - Sync specific connector type by ID
- `--enum NAME` - Sync specific enum file by name
- `--templates` - Sync template files
- `--views` - Sync view templates

### Description

Syncs library files from main library to project-local library.

**Hash-based conflict detection:**
- Compares file hashes (SHA256)
- Skips files modified in project library (prevents overwriting customizations)
- Only syncs unmodified or new files

### Examples

```bash
# Sync all library files (skip modified)
racecar-wiring library-sync UA-28 --all

# Sync specific device type
racecar-wiring library-sync UA-28 --device-type ecu-primary

# Sync specific enum
racecar-wiring library-sync UA-28 --enum voltage_domain_enums
```

### Output

```
Syncing all library files from main library to project 'UA-28'...
  Skipped modified file: sensor-temperature.json
  Skipped modified file: class_enums.json
✓ Synced 18 files, skipped 2 modified files
✓ Regenerated library.xlsx
```

---

## validate

Validate JSON data against schemas.

### Usage

```bash
racecar-wiring validate [--mode MODE] [--library-root PATH] [--project-root PATH] [--library-schema-dir PATH] [--project-schema-dir PATH]
```

### Options

- `--mode MODE` - Validation mode: `strict` (exit non-zero on errors) or `warn` (log only) (default: `strict`)
- `--library-root PATH` - Root directory for library JSON data
- `--project-root PATH` - Root directory for project JSON data
- `--library-schema-dir PATH` - Override library schema directory
- `--project-schema-dir PATH` - Override project schema directory

### Description

Validates all JSON files against their schemas:
- Library: device types, connector types
- Project: device instances, nets, views

### Validation Modes

- **`strict`**: Exit with code 1 if validation errors found (CI/CD pipelines)
- **`warn`**: Log errors but exit with code 0 (development)

### Examples

```bash
# Validate in strict mode (exit non-zero on errors)
racecar-wiring validate --mode strict

# Validate in warn mode (log only)
racecar-wiring validate --mode warn --project-root ./projects/UA-28

# Validate with custom schema directories
racecar-wiring validate --library-schema-dir ./custom-schemas/library --project-schema-dir ./custom-schemas/project
```

### Output (Success)

```
Validation complete.
```

### Output (Errors - Strict Mode)

```
Error: Validation failed
  - device_instances/ecu1.json: 'device_type_id' is a required property
  - nets/can-h.json: Additional properties are not allowed ('invalid_field' was unexpected)
Exit code: 1
```

---

## snapshot

Create a snapshot of JSON data.

### Usage

```bash
racecar-wiring snapshot --tag TAG [--output-root PATH] [--library-root PATH] [--project-root PATH] [--overwrite]
```

### Options

- `--tag TAG` - **Required:** Snapshot tag name
- `--output-root PATH` - Root directory for snapshots (default: `snapshots`)
- `--library-root PATH` - Root directory for library JSON data
- `--project-root PATH` - Root directory for project JSON data
- `--overwrite` - Allow overwriting an existing snapshot tag

### Description

Creates a timestamped snapshot of library and project data for backup/versioning.

Snapshot includes:
- Library data (device types, connector types, enums)
- All projects
- Metadata (timestamp, source paths)

Excludes:
- Schemas
- Enums (from projects)
- `__pycache__`

### Examples

```bash
# Create snapshot with tag
racecar-wiring snapshot --tag v1.0-baseline

# Create snapshot with custom output directory
racecar-wiring snapshot --tag v1.1-release --output-root ./backups

# Overwrite existing snapshot
racecar-wiring snapshot --tag v1.0-baseline --overwrite
```

### Snapshot Structure

```
snapshots/v1.0-baseline/
├── snapshot.json       # Metadata
├── library/            # Library data (device types, connector types, enums)
└── projects/           # All projects (device instances, nets, views, project libraries)
```

### Metadata File (snapshot.json)

```json
{
  "created_at": "2026-01-20T14:30:00.000000+00:00",
  "library_root": "C:\\path\\to\\library",
  "project_root": "C:\\path\\to\\projects",
  "tag": "v1.0-baseline"
}
```

### Error Handling

```bash
# Tag already exists
$ racecar-wiring snapshot --tag v1.0-baseline
Error: Snapshot 'v1.0-baseline' already exists at snapshots/v1.0-baseline. Use --overwrite to replace.
```

---

## Common Tasks

This section provides step-by-step recipes for common workflows.

### Task 1: Add a New Device Type to Library

```bash
# 1. Export library to Excel
racecar-wiring export-library library.xlsx

# 2. Open library.xlsx in Excel
# - Add row to DeviceTypes sheet with new device type
# - Add rows to Ports sheet for device's ports
# - Add rows to Pins sheet for port pins
# - Set device_class from dropdown (controller, sensor, actuator, etc.)

# 3. Import changes back to library
racecar-wiring import-library library.xlsx --apply

# 4. Verify device type was created
ls library/data/device_types/*.json
```

**Excel Editing Tips:**
- Use dropdown menus for enum fields (device_class, safety_critical, etc.)
- Port IDs: Use simple names like `pwr`, `can-port`, `sensor-out`
- Pin IDs: Use descriptive names like `vbat`, `gnd`, `can-h`, `can-l`
- Leave optional fields blank if not needed

---

### Task 2: Create a New Project from Scratch

```bash
# 1. Initialize new project
racecar-wiring init UA-29 --project-root ./projects

# Result:
# projects/UA-29/
#   ├── device_instances/
#   ├── nets/
#   ├── views/
#   ├── library/        # Project-local library (copy of main library)
#   └── UA-29.drawio    # Draw.io template

# 2. Verify project structure
ls projects/UA-29

# 3. Start editing project library
racecar-wiring export-library --project UA-29 library.xlsx

# 4. Add device instances
racecar-wiring export-excel device-instances --project-root ./projects/UA-29 instances.xlsx
# Edit instances.xlsx, then:
racecar-wiring import-excel device-instances instances.xlsx --apply --project-root ./projects/UA-29

# 5. Add nets (wire connections)
racecar-wiring export-excel netlist --project-root ./projects/UA-29 netlist.xlsx
# Edit netlist.xlsx, then:
racecar-wiring import-excel netlist netlist.xlsx --apply --project-root ./projects/UA-29

# 6. Generate diagram view
racecar-wiring generate-view UA-29 --type harness-overview

# 7. Export to Draw.io for visual editing
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/UA-29 UA-29-diagram.drawio
```

---

### Task 3: Generate and Edit a Wiring Diagram

```bash
# 1. Generate view from netlist with topology filtering
racecar-wiring generate-view PROJECT_NAME --type harness-overview

# View types:
# - harness-overview: All devices and nets
# - power-distribution: Power and ground nets only
# - can-bus: CAN nets and devices only
# - sensor-cluster: Sensor devices and signal nets

# 2. Export view to Draw.io
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/PROJECT_NAME diagram.drawio

# 3. Open diagram.drawio in Draw.io desktop app
# - Arrange nodes visually (drag devices, ports, waypoints)
# - Route edges (wires) manually
# - Add annotations, labels, titles
# - Save file

# 4. Import layout changes back to view
racecar-wiring import-drawio --view harness-overview-01 diagram.drawio --apply --project-root ./projects/PROJECT_NAME

# 5. Re-export updated diagram (if needed)
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/PROJECT_NAME diagram-v2.drawio
```

**Tip:** Use `--no-save` flag to test view generation without saving:
```bash
racecar-wiring generate-view PROJECT_NAME --type power-distribution --no-save
```

---

### Task 4: Update Main Library and Sync to Projects

```bash
# 1. Export main library
racecar-wiring export-library library.xlsx

# 2. Edit library.xlsx (add/modify device types, connector types, enums)

# 3. Import changes to main library
racecar-wiring import-library library.xlsx --apply

# 4. Sync changes to project libraries
racecar-wiring library-sync UA-27 --all
racecar-wiring library-sync UA-28 --all
racecar-wiring library-sync UA-29 --all

# Hash-based conflict detection:
# - Files modified in project library are skipped (preserves local customizations)
# - Only unmodified or new files are synced
```

**Selective sync:**
```bash
# Sync specific device type
racecar-wiring library-sync UA-28 --device-type ecu-primary

# Sync specific enum
racecar-wiring library-sync UA-28 --enum voltage_domain_enums
```

---

### Task 5: Add Device Instances to Existing Project

```bash
# 1. Export current device instances
racecar-wiring export-excel device-instances --project-root ./projects/UA-28 instances.xlsx

# 2. Open instances.xlsx in Excel
# - Add new rows for new device instances
# - Set device_type_id (choose from library)
# - Set reference designators (U1, J3, etc.)
# - Set locations (x, y, zone)

# 3. Import updated instances
racecar-wiring import-excel device-instances instances.xlsx --apply --project-root ./projects/UA-28

# 4. Verify new instances created
ls projects/UA-28/device_instances/*.json
```

---

### Task 6: Add Wire Connections (Nets)

```bash
# 1. Export current netlist
racecar-wiring export-excel netlist --project-root ./projects/UA-28 netlist.xlsx

# 2. Open netlist.xlsx in Excel
# - Add new rows for new nets
# - Set net ID (e.g., can-h, 12v-main, gnd)
# - Set connections (comma-separated: device_id.port_id.pin_id)
# - Set wire properties (gauge, color, length)

# 3. Import updated netlist
racecar-wiring import-excel netlist netlist.xlsx --apply --project-root ./projects/UA-28

# 4. Regenerate view to include new connections
racecar-wiring generate-view UA-28 --type harness-overview --output harness-overview-02
```

**Connection format:**
```
ecu1.can-port.can-h, sensor-fl.can-port.can-h, sensor-fr.can-port.can-h
```

---

### Task 7: Validate All Data Before Committing

```bash
# 1. Validate all JSON files against schemas
racecar-wiring validate --mode strict

# If validation passes (exit code 0), safe to commit:
git add library/ projects/
git commit -m "Added new device types and updated UA-28 netlist"

# If validation fails (exit code 1), fix errors first:
# - Check error messages for specific files and issues
# - Fix JSON files or re-import from Excel
# - Re-validate until clean
```

**Validation modes:**
- `strict`: Exit non-zero on errors (use in CI/CD)
- `warn`: Log errors but continue (use in development)

---

### Task 8: Create a Snapshot Backup

```bash
# 1. Create snapshot with descriptive tag
racecar-wiring snapshot --tag v1.0-baseline

# Result:
# snapshots/v1.0-baseline/
#   ├── snapshot.json   # Metadata (timestamp, paths)
#   ├── library/        # Copy of library data
#   └── projects/       # Copy of all projects

# 2. Create snapshot before major changes
racecar-wiring snapshot --tag pre-library-update

# 3. Create timestamped snapshots
racecar-wiring snapshot --tag $(date +%Y%m%d-%H%M%S)

# 4. Overwrite existing snapshot
racecar-wiring snapshot --tag v1.0-baseline --overwrite
```

**Restore from snapshot (manual):**
```bash
# Copy library data back
cp -r snapshots/v1.0-baseline/library/* library/

# Copy project data back
cp -r snapshots/v1.0-baseline/projects/* projects/
```

---

### Task 9: Export Complete Project Data (Unified Workbook)

```bash
# 1. Export library + project data to single workbook
racecar-wiring export-all UA-28 UA-28-complete.xlsx

# Result: Excel workbook with all sheets:
# - DeviceTypes (from library)
# - Ports (from library)
# - Pins (from library)
# - ConnectorTypes (from library)
# - DeviceInstances (from project)
# - Nets (from project)
# - Enums (from library)

# 2. Share with team or import to another system

# 3. Import unified workbook
racecar-wiring import-all UA-28 UA-28-complete.xlsx --apply
```

**Use cases:**
- Sharing complete project data
- Bulk data migration
- Excel-first workflows (edit everything in one file)

---

### Task 10: Work with Project-Local Library

```bash
# 1. Export project library (not main library)
racecar-wiring export-library --project UA-28 ua28-library.xlsx

# 2. Edit project library (add project-specific device types)

# 3. Import to project library
racecar-wiring import-library --project UA-28 ua28-library.xlsx --apply

# Result: Changes go to projects/UA-28/library/, not main library

# 4. Device type resolution order:
# - First: projects/UA-28/library/device_types/
# - Fallback: library/data/device_types/

# Project library overrides main library for same IDs
```

**When to use project library:**
- Project-specific device variants
- Custom connector types not in main library
- Temporary device types (prototypes)

---

## Exit Codes

All commands follow standard exit code conventions:

- **0** - Success
- **1** - Error (validation failure, file not found, etc.)
- **2** - Invalid usage (missing required arguments, etc.)

---

## Common Options

Most commands support these common options:

- `--library-root PATH` - Override default library root from config/paths.json
- `--project-root PATH` - Override default project root from config/paths.json
- `--apply` - Required flag for destructive operations (import-*, library-sync)

---

## Configuration

Default paths are resolved from `config/paths.json`:

```json
{
  "library_root": "library",
  "library_schema_dir": "library/schemas",
  "library_enums_dir": "library/enums",
  "library_data_dir": "library/data",
  "project_root": "projects",
  "project_schema_dir": "projects/schemas",
  "drawio_schema_dir": "drawio/schemas",
  "drawio_templates_dir": "drawio/templates"
}
```

Paths are resolved relative to package root (`src/racecar_wiring_tool/`).

---

## See Also

- [Module Reference](modules.md) - Module architecture and APIs
- [Input Formats](inputs.md) - JSON schemas and configurations
- [Output Formats](outputs.md) - Excel and Draw.io structures
- [Overview](../overview/index.md) - Workflows and quick start guide
