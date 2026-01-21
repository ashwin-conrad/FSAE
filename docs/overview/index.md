# RaceCarWiringTool Overview

**Version:** 0.1.0  
**Last Updated:** January 20, 2026

---

## What is RaceCarWiringTool?

RaceCarWiringTool is a **JSON-first** data management system for race car wiring harness design. It provides:

- **Library management** for reusable device types, connector types, and enums
- **Project management** for device instances, nets (wire connections), and views (diagrams)
- **Excel integration** for user-friendly tabular editing
- **Draw.io integration** for visual diagram creation and layout
- **Schema validation** to ensure data integrity
- **Project-local library overrides** for project-specific customizations

**Source of Truth:** JSON files stored in structured directories, validated by JSON schemas.

---

## Architecture Overview

```mermaid
graph TB
    subgraph "Library (Reusable Definitions)"
        LIB_DT[Device Types<br/>connector types, port/pin definitions]
        LIB_CT[Connector Types<br/>physical connectors]
        LIB_ENUM[Enums<br/>class, voltage domain, etc.]
    end
    
    subgraph "Project (Specific Implementation)"
        PROJ_DI[Device Instances<br/>actual devices in harness]
        PROJ_NET[Nets<br/>wire connections]
        PROJ_VIEW[Views<br/>diagram layouts]
        PROJ_LIB[Project Library<br/>local overrides]
    end
    
    subgraph "User Interfaces"
        EXCEL[Excel Workbooks<br/>tabular editing]
        DRAWIO[Draw.io Diagrams<br/>visual layout]
    end
    
    subgraph "Tooling"
        CLI[CLI Commands<br/>15 operations]
        VALIDATE[Schema Validator<br/>data integrity]
    end
    
    LIB_DT --> PROJ_DI
    LIB_CT --> PROJ_DI
    PROJ_DI --> PROJ_NET
    PROJ_NET --> PROJ_VIEW
    PROJ_LIB -.override.-> LIB_DT
    
    PROJ_DI <--> EXCEL
    PROJ_NET <--> EXCEL
    LIB_DT <--> EXCEL
    
    PROJ_VIEW <--> DRAWIO
    
    CLI --> EXCEL
    CLI --> DRAWIO
    CLI --> VALIDATE
    
    VALIDATE --> LIB_DT
    VALIDATE --> PROJ_DI
    VALIDATE --> PROJ_NET
    VALIDATE --> PROJ_VIEW
```

---

## Round-Trip Data Flow

The tool supports multiple round-trip workflows depending on user needs:

### 1. Library → Excel → Library

**Purpose:** Define reusable device types and connector types in Excel

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Library as Library JSON
    participant Excel as library.xlsx
    
    User->>CLI: racecar-wiring export-library library.xlsx
    CLI->>Library: Read device types, connector types, enums
    CLI->>Excel: Generate hierarchical workbook
    Excel-->>User: Edit in Excel (add ports, pins, properties)
    
    User->>CLI: racecar-wiring import-library library.xlsx --apply
    CLI->>Excel: Parse workbook
    CLI->>Library: Update device types, connector types
    CLI-->>User: Library updated
```

**Commands:**
```bash
# Export library to Excel
racecar-wiring export-library library.xlsx

# Edit library.xlsx in Excel

# Import changes back to library
racecar-wiring import-library library.xlsx --apply
```

---

### 2. Project Data → Excel → Project Data

**Purpose:** Manage device instances and nets (wire connections) in Excel

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Project as Project JSON
    participant Excel as Workbooks
    
    User->>CLI: racecar-wiring export-excel device-instances output.xlsx
    CLI->>Project: Read device_instances/*.json
    CLI->>Excel: Generate workbook
    Excel-->>User: Edit instances
    
    User->>CLI: racecar-wiring import-excel device-instances output.xlsx --apply
    CLI->>Excel: Parse workbook
    CLI->>Project: Update device_instances/*.json
    
    User->>CLI: racecar-wiring export-excel netlist netlist.xlsx
    CLI->>Project: Read nets/*.json
    CLI->>Excel: Generate netlist workbook
    Excel-->>User: Edit connections
    
    User->>CLI: racecar-wiring import-excel netlist netlist.xlsx --apply
    CLI->>Excel: Parse workbook
    CLI->>Project: Update nets/*.json
```

**Commands:**
```bash
# Export device instances
racecar-wiring export-excel device-instances instances.xlsx

# Export netlist
racecar-wiring export-excel netlist netlist.xlsx

# Edit in Excel

# Import changes
racecar-wiring import-excel device-instances instances.xlsx --apply
racecar-wiring import-excel netlist netlist.xlsx --apply
```

---

### 3. Netlist → View → Draw.io → View

**Purpose:** Generate diagrams from netlist data and edit layout visually

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Project as Project JSON
    participant View as views/*.json
    participant DrawIO as diagram.drawio
    
    User->>CLI: racecar-wiring generate-view PROJECT --type harness-overview
    CLI->>Project: Read nets/*.json, device_instances/*.json
    CLI->>View: Generate view with topology filter
    CLI-->>User: View created
    
    User->>CLI: racecar-wiring export-drawio --view VIEW_ID output.drawio
    CLI->>View: Read view JSON
    CLI->>DrawIO: Generate draw.io diagram
    DrawIO-->>User: Edit layout in draw.io (move nodes, route edges)
    
    User->>CLI: racecar-wiring import-drawio --view VIEW_ID diagram.drawio --apply
    CLI->>DrawIO: Parse diagram (extract positions)
    CLI->>View: Update view node positions
    CLI-->>User: Layout synchronized
```

**Commands:**
```bash
# Generate view from netlist with topology filtering
racecar-wiring generate-view UA-27 --type harness-overview

# Export view to draw.io for visual editing
racecar-wiring export-drawio --view harness-overview-01 output.drawio

# Edit layout in draw.io (move nodes, route edges)

# Import layout changes back to view
racecar-wiring import-drawio --view harness-overview-01 output.drawio --apply
```

---

## Zero-to-Result Quick Start

### Step 1: Initialize a New Project

```bash
# Create project directory with library copy
racecar-wiring init UA-28 --project-root ./projects

# Result:
# projects/UA-28/
#   ├── device_instances/
#   ├── nets/
#   ├── views/
#   ├── schemas/
#   ├── library/           # Project-local library (copied from main)
#   │   ├── device_types/
#   │   ├── connector_types/
#   │   ├── enums/
#   │   └── library.xlsx
#   └── UA-28.drawio       # Draw.io template
```

---

### Step 2: Define Device Types (Library)

```bash
# Export library to Excel
racecar-wiring export-library --project UA-28 library.xlsx

# Edit library.xlsx in Excel:
# - Add device types (ECU, sensor, actuator, etc.)
# - Set port_count (1-20)
# - Fill "Pins in port 1" through "Pins in port N" columns
# - Advanced: Edit Ports/Pins sheets for connector types, signal metadata

# Import changes back
racecar-wiring import-library --project UA-28 library.xlsx --apply
```

**Excel Structure (Schema-Driven):**
- **DeviceTypes** sheet: One-stop device definition with 20 per-port pin columns
  - Base columns: `id`, `label`, `device_class`, `subclass`, `safety_critical`, `port_count`
  - Repeater columns: `Pins in port 1` through `Pins in port 20` (stable template)
  - Property/extension columns: `prop:*`, `ext:*`
- **Ports** sheet: Advanced overrides for connector types, electrical metadata
- **Pins** sheet: Advanced overrides for pin-level signal roles, electrical classes
- **ConnectorTypes** sheet: Physical connector BOM metadata
- **Enums** sheet (hidden): Dropdown reference data (auto-refreshed on export)

**One-Stop Workflow (DeviceTypes Only):**
1. Set device metadata (`id`, `label`, `device_class`)
2. Set `port_count` (e.g., 3 for a 3-port device)
3. Fill `Pins in port 1`, `Pins in port 2`, `Pins in port 3` (blank = 0)
4. Import → Ports/Pins auto-created with hierarchical IDs (`P_Device_1`, `X_Device_1_2`)

**Advanced Workflow (Ports/Pins Sheets):**
1. Export after DeviceTypes import → Ports/Pins sheets populated
2. Edit connector types per port (`connector_type_id` column)
3. Edit pin electrical metadata (`signal_role`, `electrical_class`)
4. Import → Additive merge (never deletes existing ports/pins, warns on conflicts)

**New Sync Commands:**
```bash
# Interactive main library sync
racecar-wiring sync-main-library
# Prompts: JSON→Excel or Excel→JSON
# Default: <library_root>/library.xlsx

# Interactive project library sync
racecar-wiring sync-project-library
# Lists projects → select → prompts direction
# Default: <project>/library/library.xlsx
```

---

### Step 3: Create Device Instances

```bash
# Export device instances template
racecar-wiring export-excel device-instances --project-root ./projects/UA-28 instances.xlsx

# Edit instances.xlsx in Excel:
# - Add instances: ECU1, SENSOR_FL, SENSOR_FR, etc.
# - Set device_type_id for each instance
# - Set reference designators (U1, J1, etc.)
# - Set physical locations (x, y, zone)

# Import instances
racecar-wiring import-excel device-instances --project-root ./projects/UA-28 instances.xlsx --apply
```

---

### Step 4: Define Nets (Wire Connections)

```bash
# Export netlist template
racecar-wiring export-excel netlist --project-root ./projects/UA-28 netlist.xlsx

# Edit netlist.xlsx in Excel:
# - Define nets: CAN_H, CAN_L, 12V_MAIN, GND, etc.
# - Add connections: device_id.port_id.pin_id
# - Set wire properties: gauge, color, length

# Import netlist
racecar-wiring import-excel netlist --project-root ./projects/UA-28 netlist.xlsx --apply
```

---

### Step 5: Generate and Export Diagram

```bash
# Generate view from netlist with topology filtering
racecar-wiring generate-view UA-28 --type harness-overview

# Export view to draw.io
racecar-wiring export-drawio --view harness-overview-01 --project-root ./projects/UA-28 UA-28-harness.drawio

# Open UA-28-harness.drawio in draw.io desktop app
# - Arrange nodes visually
# - Route edges (wires)
# - Add annotations

# Import layout changes back
racecar-wiring import-drawio --view harness-overview-01 --project-root ./projects/UA-28 UA-28-harness.drawio --apply
```

---

### Step 6: Validate and Snapshot

```bash
# Validate all JSON files against schemas
racecar-wiring validate --project-root ./projects/UA-28 --mode strict

# Create snapshot for backup
racecar-wiring snapshot --tag v1.0-baseline --project-root ./projects/UA-28
```

---

## Key Concepts

### JSON as Source of Truth

All data is stored in JSON files validated by JSON schemas. Excel and Draw.io are **projection layers** for editing, not primary storage.

**Library Structure:**
```
library/
├── data/
│   ├── device_types/
│   │   ├── ecu-primary.json
│   │   ├── sensor-temperature.json
│   │   └── ...
│   └── connector_types/
│       ├── conn-deutsch-dt04.json
│       └── ...
├── enums/
│   ├── class_enums.json
│   ├── voltage_domain_enums.json
│   └── ...
└── schemas/
    ├── device_type.schema.json
    ├── connector_type.schema.json
    └── ...
```

**Project Structure:**
```
projects/UA-28/
├── device_instances/
│   ├── ecu1.json
│   ├── sensor-fl.json
│   └── ...
├── nets/
│   ├── can-h.json
│   ├── 12v-main.json
│   └── ...
├── views/
│   ├── harness-overview-01.json
│   ├── power-distribution-01.json
│   └── ...
└── library/          # Project-local library (overrides main library)
    ├── device_types/
    ├── connector_types/
    └── enums/
```

---

### Project-Local Library

Projects can override main library definitions:

1. **Library resolution order:** Project library → Main library (fallback)
2. **Sync from main library:** `racecar-wiring library-sync UA-28 --all`
3. **Detect modifications:** Hash-based comparison (skip modified project files)

**Use cases:**
- Project-specific device variants
- Custom connector types
- Project-specific enums

---

### View Types and Topology Filtering

Views are generated from netlists with automatic topology filtering:

| View Type | Filter Criteria | Typical Use |
|-----------|-----------------|-------------|
| `harness-overview` | All devices and nets | Full harness diagram |
| `power-distribution` | Power and ground nets only | Power tree analysis |
| `can-bus` | CAN nets and devices | CAN network topology |
| `sensor-cluster` | Sensor devices and signal nets | Sensor wiring diagram |

**Generate view:**
```bash
racecar-wiring generate-view UA-28 --type power-distribution --output power-dist-01
```

---

### Validation and Integrity

**Schema validation enforces:**
- Required fields (id, device_type_id, etc.)
- Data types (string, number, boolean, array, object)
- Enum constraints (device_class, voltage_domain, etc.)
- References (device_type_id must exist in library)

**Validation modes:**
- `strict`: Exit non-zero on errors (CI/CD pipelines)
- `warn`: Log errors but continue (development)

```bash
# Validate all data
racecar-wiring validate --mode strict
```

---

### Interactive CLI

For users who prefer menu-driven workflows:

```bash
racecar-wiring interactive

# Prompts for:
# - Library root
# - Project root
# - Action (export, import, validate, etc.)
# - Domain (device-types, device-instances, netlist)
# - File paths
```

---

## Unified Workflows

### Export All (Single Workbook)

Export library + project data to a single Excel workbook:

```bash
racecar-wiring export-all UA-28 UA-28-complete.xlsx
```

**Workbook contains:**
- Library (device types, connector types, enums)
- Device instances
- Nets

---

### Import All (Single Workbook)

Import everything from a unified workbook:

```bash
racecar-wiring import-all UA-28 UA-28-complete.xlsx --apply
```

**Use cases:**
- Bulk data migration
- Sharing complete project data
- Excel-first workflows (for users who prefer Excel)

---

## Snapshots and Backups

Create timestamped snapshots for version control:

```bash
racecar-wiring snapshot --tag v1.0-baseline --output-root ./snapshots
```

**Snapshot structure:**
```
snapshots/v1.0-baseline/
├── snapshot.json       # Metadata (timestamp, source paths)
├── library/            # Copy of library data
└── projects/           # Copy of all projects
```

**Restore from snapshot:**
```bash
# Manually copy files from snapshot directory back to workspace
cp -r snapshots/v1.0-baseline/library/* library/
cp -r snapshots/v1.0-baseline/projects/* projects/
```

---

## Common Workflows

### 1. New Project from Scratch

```bash
# Initialize project
racecar-wiring init PROJECT_NAME

# Edit library
racecar-wiring export-library --project PROJECT_NAME library.xlsx
# ... edit in Excel ...
racecar-wiring import-library --project PROJECT_NAME library.xlsx --apply

# Add device instances
racecar-wiring export-excel device-instances instances.xlsx --project-root ./projects/PROJECT_NAME
# ... edit in Excel ...
racecar-wiring import-excel device-instances instances.xlsx --apply --project-root ./projects/PROJECT_NAME

# Add nets
racecar-wiring export-excel netlist netlist.xlsx --project-root ./projects/PROJECT_NAME
# ... edit in Excel ...
racecar-wiring import-excel netlist netlist.xlsx --apply --project-root ./projects/PROJECT_NAME

# Generate diagram
racecar-wiring generate-view PROJECT_NAME --type harness-overview
racecar-wiring export-drawio --view harness-overview-01 diagram.drawio --project-root ./projects/PROJECT_NAME
```

---

### 2. Update Library Definitions

```bash
# Export main library
racecar-wiring export-library library.xlsx

# Edit in Excel (add/modify device types)

# Import changes
racecar-wiring import-library library.xlsx --apply

# Sync to projects
racecar-wiring library-sync UA-28 --all
racecar-wiring library-sync UA-27 --all
```

---

### 3. Edit Diagram Layout

```bash
# Export view to draw.io
racecar-wiring export-drawio --view VIEW_ID diagram.drawio

# Edit in draw.io (move nodes, route edges)

# Import layout changes
racecar-wiring import-drawio --view VIEW_ID diagram.drawio --apply
```

---

### 4. Validate Before Commit

```bash
# Validate all data
racecar-wiring validate --mode strict

# If validation passes, commit changes
git add library/ projects/
git commit -m "Updated device instances and netlist"
```

---

## Next Steps

- **CLI Reference:** See [docs/reference/cli.md](../reference/cli.md) for all 15 commands
- **Module Reference:** See [docs/reference/modules.md](../reference/modules.md) for API documentation
- **Input Formats:** See [docs/reference/inputs.md](../reference/inputs.md) for JSON schemas and configs
- **Output Formats:** See [docs/reference/outputs.md](../reference/outputs.md) for Excel and Draw.io structures

---

## Legacy Documentation

⚠️ **Note:** The following docs describe an older Draw.io-first workflow and are kept for historical reference:

- `docs/user_guide/` - Old workflow with parse_drawio.py, sync_json_to_excel.py
- `docs/technical/` - Old harness_data.json schema and obsolete scripts

**Use the new reference documentation for current workflows.**
