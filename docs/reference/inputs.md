# Input Formats Reference

Documentation for all input files, schemas, enums, and configurations.

**Source of Truth:** JSON files validated by JSON schemas (Draft 7)

---

## Table of Contents

1. [JSON Schemas](#json-schemas)
2. [Library Structure](#library-structure)
3. [Project Structure](#project-structure)
4. [Enums](#enums)
5. [Configuration Files](#configuration-files)

---

## JSON Schemas

All JSON files are validated against JSON Schema Draft 7.

**Schema Location:**
- Library schemas: `src/racecar_wiring_tool/library/schemas/`
- Project schemas: `src/racecar_wiring_tool/projects/schemas/`

---

### Library Schemas

#### device_type.schema.json

**Purpose:** Define reusable device types with ports and pins.

**Key Properties:**
- `id` (string, required, readOnly): Immutable identifier
- `label` (string): Human-readable name
- `description` (string): Long-form description
- `device_class` (enum): Device classification (matches `class_enums.json`)
- `subclass` (enum): Optional subclass (matches `subclass_enums.json`)
- `safety_critical` (enum): Safety criticality (matches `safety_critical_enums.json`)
- `tags` (array of strings): Free-form tags
- `ports` (array of objects): Port definitions

**Port Properties:**
- `id` (string): Port identifier
- `label` (string): Human-readable name
- `connector_type_id` (string): Reference to connector type
- `gender` (enum): male, female, hermaphroditic
- `pins` (array of objects): Pin definitions

**Pin Properties:**
- `id` (string): Pin identifier
- `label` (string): Human-readable name
- `signal_role` (enum): Power, ground, signal, etc. (matches `signal_role_enums.json`)
- `voltage_domain` (enum): Voltage classification (matches `voltage_domain_enums.json`)
- `electrical_class` (enum): Electrical classification (matches `electrical_class_enums.json`)

**Example:**
```json
{
  "id": "ecu-primary",
  "label": "Primary ECU",
  "device_class": "controller",
  "ports": [
    {
      "id": "pwr",
      "label": "Power Connector",
      "connector_type_id": "conn-dt04-4p",
      "gender": "male",
      "pins": [
        {"id": "vbat", "label": "Battery +12V", "signal_role": "power"},
        {"id": "gnd", "label": "Ground", "signal_role": "ground"}
      ]
    }
  ]
}
```

---

#### connector_type.schema.json

**Purpose:** Define physical connector types.

**Key Properties:**
- `id` (string, required): Connector type identifier
- `label` (string): Human-readable name
- `manufacturer` (string): Connector manufacturer
- `part_number` (string): Manufacturer part number
- `pin_count` (number): Number of pins

---

#### port_type.schema.json

**Purpose:** Schema for port definitions (nested in device types).

---

#### pin_type.schema.json

**Purpose:** Schema for pin definitions (nested in ports).

---

### Project Schemas

#### device_instance.schema.json

**Purpose:** Define specific instances of device types in a project.

**Key Properties:**
- `id` (string, required, readOnly): Instance identifier
- `label` (string): Human-readable name
- `device_type_id` (string, required): Reference to library device type
- `reference_designator` (string): Schematic reference (e.g., U1, J3)
- `location` (object): Physical/logical location
  - `x`, `y`, `z` (number): Coordinates
  - `zone` (string): Named zone
- `properties` (object): Instance-level properties

**Example:**
```json
{
  "id": "ecu1",
  "label": "Main ECU",
  "device_type_id": "ecu-primary",
  "reference_designator": "U1",
  "location": {"x": 100, "y": 200, "zone": "engine-bay"}
}
```

---

#### net.schema.json

**Purpose:** Define wire connections (nets) between device pins.

**Key Properties:**
- `id` (string, required): Net identifier
- `label` (string): Human-readable name (e.g., "CAN_H", "12V_MAIN")
- `connections` (array): Pin connections
  - Format: `device_id.port_id.pin_id`
- `wire_properties` (object): Wire specifications
  - `gauge` (string): Wire gauge (e.g., "18 AWG")
  - `color` (string): Wire color
  - `length` (number): Wire length in mm

**Example:**
```json
{
  "id": "can-h",
  "label": "CAN High",
  "connections": [
    "ecu1.can-port.can-h",
    "sensor-fl.can-port.can-h",
    "sensor-fr.can-port.can-h"
  ],
  "wire_properties": {
    "gauge": "22 AWG",
    "color": "yellow",
    "length": 5000
  }
}
```

---

#### view.schema.json

**Purpose:** Define diagram views with nodes and edges.

**Key Properties:**
- `id` (string, required): View identifier
- `label` (string): Human-readable name
- `view_type` (string): View type (harness-overview, power-distribution, etc.)
- `nodes` (array): References to view_node JSON files
- `edges` (array): References to view_edge JSON files

---

#### view_node.schema.json

**Purpose:** Define diagram nodes (devices, ports, waypoints).

**Key Properties:**
- `id` (string, required): Node identifier
- `ref_type` (string): Reference type (device_instance, port, waypoint)
- `ref_id` (string): Reference to actual object ID
- `position` (object): Node position
  - `x`, `y` (number): Coordinates
- `style` (object): Visual style properties

---

#### view_edge.schema.json

**Purpose:** Define diagram edges (wire connections).

**Key Properties:**
- `id` (string, required): Edge identifier
- `source_node_id` (string): Source node ID
- `target_node_id` (string): Target node ID
- `net_id` (string): Reference to net definition
- `waypoints` (array): Routing waypoints
- `style` (object): Visual style properties

---

## Library Structure

**Location:** `src/racecar_wiring_tool/library/`

```
library/
├── data/
│   ├── device_types/
│   │   ├── <device-type-id>.json
│   │   └── ...
│   └── connector_types/
│       ├── <connector-type-id>.json
│       └── ...
├── enums/
│   ├── class_enums.json
│   ├── subclass_enums.json
│   ├── electrical_class_enums.json
│   ├── safety_critical_enums.json
│   ├── signal_role_enums.json
│   └── voltage_domain_enums.json
└── schemas/
    ├── device_type.schema.json
    ├── connector_type.schema.json
    ├── port_type.schema.json
    └── pin_type.schema.json
```

**File Naming Convention:**
- Device types: `<device-type-id>.json` (e.g., `ecu-primary.json`)
- Connector types: `<connector-type-id>.json` (e.g., `conn-dt04-4p.json`)

---

## Project Structure

**Location:** `src/racecar_wiring_tool/projects/<project-name>/`

```
projects/<project-name>/
├── device_instances/
│   ├── <instance-id>.json
│   └── ...
├── nets/
│   ├── <net-id>.json
│   └── ...
├── views/
│   ├── <view-id>.json
│   └── ...
├── schemas/                    # Project-specific schema overrides (optional)
│   └── ...
└── library/                    # Project-local library (overrides main library)
    ├── device_types/
    ├── connector_types/
    ├── enums/
    └── schemas/
```

**File Naming Convention:**
- Device instances: `<instance-id>.json` (e.g., `ecu1.json`)
- Nets: `<net-id>.json` (e.g., `can-h.json`)
- Views: `<view-id>.json` (e.g., `harness-overview-01.json`)

---

## Enums

**Location:** `src/racecar_wiring_tool/library/enums/`

Enums are JSON Schema definitions that define valid values for dropdowns.

### class_enums.json

**Purpose:** Device classifications.

**Valid Values:** (Example)
- `controller`
- `sensor`
- `actuator`
- `power-distribution`
- `connector`

### subclass_enums.json

**Purpose:** Device subclassifications (optional refinement of class).

**Valid Values:** (Example)
- `ecu`
- `bcm`
- `temperature-sensor`
- `pressure-sensor`

### electrical_class_enums.json

**Purpose:** Electrical classification for pins.

**Valid Values:** (Example)
- `digital`
- `analog`
- `power`
- `ground`
- `can`
- `lin`

### safety_critical_enums.json

**Purpose:** Safety criticality levels.

**Valid Values:** (Example)
- `asil-a`
- `asil-b`
- `asil-c`
- `asil-d`
- `qm` (Quality Managed, non-safety-critical)

### signal_role_enums.json

**Purpose:** Signal role classifications for pins.

**Valid Values:** (Example)
- `power`
- `ground`
- `signal`
- `can-h`
- `can-l`
- `sensor-input`
- `pwm-output`

### voltage_domain_enums.json

**Purpose:** Voltage domain classifications.

**Valid Values:** (Example)
- `12v`
- `5v`
- `3v3`
- `ground`
- `can-h`
- `can-l`

**Enum Schema Format:**

All enums are JSON Schema Draft 7 definitions:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "definitions": {
    "<enum-name>": {
      "type": "string",
      "enum": ["value1", "value2", "value3"]
    }
  }
}
```

---

## Configuration Files

**Location:** `src/racecar_wiring_tool/config/`

### paths.json

**Purpose:** Define path mappings for library, projects, schemas, templates.

**Format:**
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

**All paths are relative to package root:** `src/racecar_wiring_tool/`

### diagram_layout.json

**Purpose:** Layout configuration for diagram generation.

*Note: To be documented after reviewing file contents.*

### diagram_styles.json

**Purpose:** Visual style definitions for diagrams.

*Note: To be documented after reviewing file contents.*

### settings.json

**Purpose:** Global settings (currently empty).

*Note: To be documented if settings are added.*

---

## Draw.io Templates

**Location:** `src/racecar_wiring_tool/drawio/templates/`

### template.drawio

**Purpose:** Base Draw.io template for new projects.

Copied to project directory on `racecar-wiring init <project-name>`.

---

## Validation

All JSON files are validated on load/save using JSON Schema Draft 7.

**Validation Triggers:**
- `LibraryRepository` and `ProjectRepository` constructors (if `validate_on_load=True`)
- `save()` methods (if `validate_on_save=True`)
- `racecar-wiring validate` command

**Validation Modes:**
- `strict`: Exit non-zero on errors (CI/CD)
- `warn`: Log errors but continue (development)

---

## ID Conventions

### Current ID Format (Underscore-based Hierarchical)

**Design Philosophy:**
- IDs use underscores instead of colons to match filesystem filenames exactly
- Hierarchical structure embeds parent context (e.g., port IDs include device name)
- No sanitization needed - IDs map 1:1 to JSON filenames

**ID Patterns by Entity Type:**

| Entity Type | Format | Example | Description |
|------------|--------|---------|-------------|
| Device Type | `D_<slug>` | `D_ECU_PRIMARY` | Library device type |
| Connector Type | `C_<slug>` | `C_DT04_4P` | Library connector type |
| Port Type | `P_<device>_<num>` | `P_ECU_PRIMARY_1` | Port on device type |
| Pin Type | `X_<device>_<port>_<pin>` | `X_ECU_PRIMARY_1_2` | Pin on port |
| Device Instance | `D_<name>` | `D_ECU1` | Project device instance |
| Net (Wire) | `W_<signal>` | `W_CAN_H` | Project net/wire |
| View | `VIEW_<name>` | `VIEW_HARNESS_OVERVIEW_01` | Project view/diagram |

**Hierarchical Relationships:**
- Port IDs contain device slug: `P_ECU_PRIMARY_1` belongs to `D_ECU_PRIMARY`
- Pin IDs contain device and port: `X_ECU_PRIMARY_1_2` is pin 2 on port 1 of `D_ECU_PRIMARY`
- File storage: `D_ECU_PRIMARY.json` contains ports with IDs like `P_ECU_PRIMARY_1`

**Validation Regex:**
```regex
# Device Type
^D_[a-zA-Z0-9_-]+$

# Connector Type
^C_[a-zA-Z0-9_-]+$

# Port Type (hierarchical)
^P_[a-zA-Z0-9_-]+_[0-9]+$

# Pin Type (hierarchical)
^X_[a-zA-Z0-9_-]+_[0-9]+_[0-9]+$

# Device Instance
^D_[a-zA-Z0-9_-]+$

# Net (Wire)
^W_[a-zA-Z0-9_-]+$

# View
^VIEW_[a-zA-Z0-9_-]+$
```

**ID Generation Rules:**
- Device/Connector slugs: Alphanumeric, underscores, hyphens (user-provided)
- Port numbers: Sequential 1-based integers
- Pin numbers: Sequential 1-based integers within each port
- IDs are case-sensitive and immutable after creation

**Examples:**

```json
// Device Type: D_SENSOR_TEMP.json
{
  "id": "D_SENSOR_TEMP",
  "ports": [
    {
      "id": "P_SENSOR_TEMP_1",
      "pins": [
        {"id": "X_SENSOR_TEMP_1_1"},
        {"id": "X_SENSOR_TEMP_1_2"}
      ]
    }
  ]
}

// Device Instance: D_TEMP_SENSOR_FL.json
{
  "id": "D_TEMP_SENSOR_FL",
  "device_type_id": "D_SENSOR_TEMP"
}

// Net: W_SENSOR_DATA.json
{
  "id": "W_SENSOR_DATA",
  "connections": [
    {
      "device_instance_id": "D_TEMP_SENSOR_FL",
      "port_id": "P_SENSOR_TEMP_1",
      "pin_id": "X_SENSOR_TEMP_1_1"
    }
  ]
}
```

---

### Recommended Naming Patterns

- **Device type IDs:** `D_<CATEGORY>_<NAME>` (e.g., `D_ECU_PRIMARY`, `D_SENSOR_TEMPERATURE`)
- **Connector type IDs:** `C_<MANUFACTURER>_<PART>` (e.g., `C_DT04_4P`, `C_MOLEX_MINIFIT`)
- **Device instance IDs:** `D_<TYPE>_<LOCATION>` or `D_<TYPE><NUMBER>` (e.g., `D_ECU1`, `D_SENSOR_FL`)
- **Net IDs:** `W_<SIGNAL_NAME>` (e.g., `W_CAN_H`, `W_12V_MAIN`, `W_GND`)
- **View IDs:** `VIEW_<TYPE>_<NUMBER>` (e.g., `VIEW_HARNESS_OVERVIEW_01`, `VIEW_POWER_DIST_01`)

**ID Constraints:**
- Must be unique within their domain
- Alphanumeric plus underscores and hyphens
- Case-sensitive (recommend UPPERCASE for library, lowercase for instances)
- Port and pin IDs are auto-generated to enforce hierarchy

---

### Legacy ID Prefix Rules (Deprecated - For Reference Only)

**Note:** Prior to v0.2.0, the tool used colon-based prefixes (e.g., `D:ECU`, `P:1`, `X:2`). These have been replaced with underscore-based hierarchical IDs. Legacy data requires migration.

| Legacy Format | Current Format | Migration |
|---------------|----------------|-----------|
| `D:ECU` | `D_ECU` | Replace `:` with `_` |
| `P:1` | `P_<device>_1` | Add device context |
| `X:2` | `X_<device>_<port>_2` | Add device and port context |
| `C:DT04` | `C_DT04` | Replace `:` with `_` |
| `W:CAN_H` | `W_CAN_H` | Replace `:` with `_` |

**Migration Tool:** `racecar-wiring migrate-ids` (if available) will update legacy IDs and references.

# Waypoint
^WP:[A-Z0-9_]+:\d+$

# Edge
^E:[A-Z0-9_]+_[A-Z0-9_]+:\d+$
```

#### Duplicate Name Handling (Legacy)

If a name already exists, append sequential index:
- Existing: `D:ACC`
- New device also named "ACC" → `D:ACC_1`
- Another device named "ACC" → `D:ACC_2`

---

## See Also

- [CLI Reference](cli.md) - All CLI commands
- [Module Reference](modules.md) - Module architecture and APIs
- [Output Formats](outputs.md) - Excel and Draw.io structures
- [Overview](../overview/index.md) - Workflows and quick start
