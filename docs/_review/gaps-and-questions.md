# Documentation Gaps and Questions Checklist

**Date:** January 20, 2026  
**Purpose:** Single checklist of mismatches and unknowns between code and documentation

---

## 🔴 Critical Mismatches (Code ≠ Docs)

### Obsolete Scripts Referenced in Docs

- [ ] **`parse_drawio.py`** - Documented in user_guide/01_Overview.md, technical/10_Code_Architecture.md
  - ❌ **Not found in codebase**
  - ✅ **Replacement:** View generation uses `generate_view.py`, import uses `import_drawio.py`
  - **Action:** Add legacy notice, document current draw.io workflow

- [ ] **`sync_json_to_excel.py`** - Documented in user_guide/01_Overview.md, user_guide/04_Tool_Reference.md
  - ❌ **Not found in codebase**
  - ✅ **Replacement:** Domain-specific exporters (`export_device_types.py`, `export_instances.py`, `export_netlist.py`, `export_library.py`, `export_all.py`)
  - **Action:** Document current Excel export workflow

- [ ] **`sync_excel_to_json.py`** - Documented in user_guide/01_Overview.md, user_guide/04_Tool_Reference.md
  - ❌ **Not found in codebase**
  - ✅ **Replacement:** Domain-specific importers (`import_device_types.py`, `import_instances.py`, `import_netlist.py`, `import_library.py`, `import_all.py`)
  - **Action:** Document current Excel import workflow with `--apply` flag

- [ ] **`apply_json_to_drawio.py`** - Documented in user_guide/01_Overview.md, user_guide/04_Tool_Reference.md
  - ❌ **Not found in codebase**
  - ✅ **Replacement:** `export_drawio.py` exports views to draw.io
  - **Action:** Document view → draw.io export workflow

- [ ] **`validate_harness.py`** - Documented in technical/10_Code_Architecture.md
  - ❌ **Not found in codebase**
  - ✅ **Replacement:** `validation/schema_enforcer.py` + CLI `validate` command
  - **Action:** Document schema validation workflow

### Data Model Mismatch

- [ ] **`harness_data.json`** - Documented as "source of truth" in user_guide/01_Overview.md, technical/05_JSON_Schema.md
  - ❌ **Not found in codebase** (not used as single file)
  - ✅ **Replacement:** Separate JSON files per entity type:
    - `library/data/device_types/<id>.json`
    - `library/data/connector_types/<id>.json`
    - `projects/<name>/device_instances/<id>.json`
    - `projects/<name>/nets/<id>.json`
    - `projects/<name>/views/<id>.json`
  - **Action:** Document current JSON file structure and organization

- [ ] **`positions.json`** - Documented in technical/05_JSON_Schema.md
  - ❌ **Not found as separate file**
  - ✅ **Replacement:** Position data embedded in `view_node` objects within view JSON files
  - **Action:** Document view schema with embedded layout data

- [ ] **`master_harness.xlsx`** - Documented in user_guide/01_Overview.md
  - ❌ **Not found in codebase** (not generated as single file)
  - ✅ **Replacement:** Domain-specific workbooks:
    - `device_types.xlsx`
    - `device_instances.xlsx`
    - `netlist.xlsx`
    - `library.xlsx` (hierarchical library workbook)
    - Unified workbooks via `export-all`
  - **Action:** Document Excel workbook structure for each domain

### Workflow Mismatch

- [ ] **Draw.io-first workflow** - Documented in user_guide/01_Overview.md sections "Phase 2: Initial Authoring", "Phase 3: Parse & Export"
  - ❌ **Workflow no longer starts with Draw.io**
  - ✅ **Current workflow:** JSON-first (create library, create instances, create nets, generate views, export to draw.io)
  - **Action:** Document JSON-first workflow with optional draw.io visualization

- [ ] **"11 validation checks"** - Documented in technical/10_Code_Architecture.md
  - ❓ **Unknown:** What are the 11 checks? Are they still relevant?
  - ✅ **Current validation:** JSON Schema validation via `schema_enforcer.py`
  - **Action:** Document schema validation (what schemas validate what files)

---

## 🟡 Undocumented Features (Code ✓, Docs ✗)

### CLI Commands Missing from Docs

- [ ] **`interactive`** - Interactive menu-driven CLI
  - **Found in:** cli.py line 1056
  - **Action:** Document interactive mode with screenshots/examples

- [ ] **`init`** - Initialize new project with library copy
  - **Found in:** cli.py line 543
  - **Action:** Document project initialization workflow

- [ ] **`generate-view`** - Generate view from netlist with topology filters
  - **Found in:** cli.py line 590
  - **Action:** Document view generation (view types: harness-overview, power-distribution, can-bus, sensor-cluster)

- [ ] **`export-library`** - Export hierarchical library workbook
  - **Found in:** cli.py line 665
  - **Action:** Document library export (main library vs project library)

- [ ] **`import-library`** - Import hierarchical library workbook
  - **Found in:** cli.py line 681
  - **Action:** Document library import with additive port/pin merging

- [ ] **`library-sync`** - Sync main library to project library
  - **Found in:** cli.py line 700
  - **Action:** Document library sync (selective, all, hash-based conflict detection)

- [ ] **`export-all`** - Export unified workbook (library + project)
  - **Found in:** cli.py line 400
  - **Action:** Document unified workbook export

- [ ] **`import-all`** - Import unified workbook
  - **Found in:** cli.py line 412
  - **Action:** Document unified workbook import

- [ ] **`snapshot`** - Create timestamped snapshot
  - **Found in:** cli.py line 248
  - **Action:** Document snapshot workflow (tags, overwrite, output structure)

- [ ] **`validate`** - Validate JSON against schemas
  - **Found in:** cli.py line 466
  - **Action:** Document validation modes (strict, warn), schema directories

- [ ] **`export-all-excel`** - Export all Excel domains to directory
  - **Found in:** cli.py line 618
  - **Action:** Document bulk export (for testing/backup)

### Library System Architecture

- [ ] **Two-tier library system** - Main library + project-local library
  - **Found in:** data_access/project_repo.py lines 40-52
  - **Resolution order:** Project library → Main library (fallback)
  - **Action:** Document library resolution, when to use project-local library

- [ ] **Library sync with hash-based conflict detection**
  - **Found in:** cli.py lines 829-844
  - **Action:** Document how library sync detects modifications

- [ ] **Enum management**
  - **Found in:** library/enums/*.json (6 files)
  - **Files:** class_enums, subclass_enums, electrical_class_enums, safety_critical_enums, signal_role_enums, voltage_domain_enums
  - **Action:** Document each enum type and valid values

### Data Access Layer

- [ ] **Repository pattern** - BaseJsonRepository, LibraryRepository, ProjectRepository
  - **Found in:** data_access/
  - **Features:** Schema validation on load/save, CRUD operations, enum handling
  - **Action:** Document repository API for programmatic access

- [ ] **Schema validation** - SchemaEnforcer
  - **Found in:** tools/validation/schema_enforcer.py
  - **Features:** Validates all JSON files against schemas, strict/warn modes
  - **Action:** Document validation behavior and error reporting

### Configuration System

- [ ] **Dynamic path resolution** - paths.json
  - **Found in:** config/paths.py + config/paths.json
  - **Paths:** library_root, library_schema_dir, library_enums_dir, library_data_dir, project_root, project_schema_dir, drawio_schema_dir, drawio_templates_dir
  - **Action:** Document path configuration and how to override

- [ ] **Diagram layout configuration**
  - **Found in:** config/diagram_layout.json
  - **Action:** Document layout parameters (if file is not empty)

- [ ] **Diagram style configuration**
  - **Found in:** config/diagram_styles.json
  - **Action:** Document style definitions (if file is not empty)

### Draw.io Integration

- [ ] **View export to draw.io**
  - **Found in:** tools/drawio/export_drawio.py
  - **Action:** Document export process (view → draw.io diagram)

- [ ] **Draw.io import (layout sync)**
  - **Found in:** tools/drawio/import_drawio.py
  - **Features:** Layout updates, structural changes flag
  - **Action:** Document import process (draw.io → view layout updates)

- [ ] **View generation from netlist**
  - **Found in:** tools/drawio/generate_view.py
  - **Features:** Topology filtering by view type
  - **Action:** Document view types and filtering rules

### JSON Schemas (Current)

- [ ] **Device type schema** - library/schemas/device_type.schema.json
  - **Properties:** id, label, description, device_class, subclass, safety_critical, tags, ports
  - **Action:** Document full schema with examples

- [ ] **Connector type schema** - library/schemas/connector_type.schema.json
  - **Action:** Document schema with examples

- [ ] **Port type schema** - library/schemas/port_type.schema.json
  - **Action:** Document schema with examples

- [ ] **Pin type schema** - library/schemas/pin_type.schema.json
  - **Action:** Document schema with examples

- [ ] **Device instance schema** - projects/schemas/device_instance.schema.json
  - **Properties:** id, label, device_type_id, reference_designator, location, properties
  - **Action:** Document full schema with examples

- [ ] **Net schema** - projects/schemas/net.schema.json
  - **Action:** Document schema (wire connections, net properties)

- [ ] **View schema** - projects/schemas/view.schema.json
  - **Action:** Document schema (view metadata, node/edge references)

- [ ] **View node schema** - projects/schemas/view_node.schema.json
  - **Action:** Document schema (node type, ref_type, position, style)

- [ ] **View edge schema** - projects/schemas/view_edge.schema.json
  - **Action:** Document schema (edge connections, routing, style)

---

## 🔵 Unknowns / Questions

### Configuration Files (Empty or Unknown)

- [ ] **config/settings.json** - Empty in codebase
  - **Question:** Is this used? What should it contain?
  - **Action:** Document or remove

- [ ] **config/diagram_layout.json** - Not yet read
  - **Question:** What layout parameters does it define?
  - **Action:** Read file and document structure

- [ ] **config/diagram_styles.json** - Not yet read
  - **Question:** What styles does it define?
  - **Action:** Read file and document structure

### Excel Workbook Structures

- [ ] **Device types workbook** - Generated by export_device_types.py
  - **Question:** What sheets/columns does it have?
  - **Action:** Generate sample workbook and document structure

- [ ] **Device instances workbook** - Generated by export_instances.py
  - **Question:** What sheets/columns does it have?
  - **Action:** Generate sample workbook and document structure

- [ ] **Netlist workbook** - Generated by export_netlist.py
  - **Question:** What sheets/columns does it have?
  - **Action:** Generate sample workbook and document structure

- [ ] **Library workbook** - Generated by export_library.py
  - **Question:** Hierarchical structure - what sheets/columns?
  - **Action:** Generate sample workbook and document structure

- [ ] **Unified workbook** - Generated by export_all.py
  - **Question:** What's included? All domains in one file?
  - **Action:** Generate sample workbook and document structure

### View Types and Topology Filtering

- [ ] **View types** - harness-overview, power-distribution, can-bus, sensor-cluster
  - **Question:** What filtering rules apply to each view type?
  - **Question:** What nodes/edges are included/excluded?
  - **Action:** Document filtering logic in generate_view.py

### Library Data Files

- [ ] **Existing device types** - library/data/device_types/
  - **Question:** What device types exist in the current library?
  - **Action:** List and document available device types

- [ ] **Existing connector types** - library/data/connector_types/
  - **Question:** What connector types exist?
  - **Action:** List and document available connector types

### ID Conventions

- [ ] **ID format rules** - Mentioned in docs/technical/07_ID_Conventions.md
  - **Question:** Are ID rules enforced by code? Where?
  - **Question:** What prefixes are used? (A:, D:, P:, WP:, E: mentioned in old docs)
  - **Action:** Verify ID conventions in code and document current rules

### Draw.io Template

- [ ] **template.drawio** - drawio/templates/template.drawio
  - **Question:** What layers/structure does it have?
  - **Action:** Document template structure and usage

---

## 📋 Alignment Checklist Progress

### Documentation Files Status

- [ ] `docs/README.md` - ✅ To be created
- [ ] `docs/overview/index.md` - ✅ To be created
- [ ] `docs/reference/cli.md` - ✅ To be created
- [ ] `docs/reference/modules.md` - ✅ To be created
- [ ] `docs/reference/inputs.md` - ✅ To be created
- [ ] `docs/reference/outputs.md` - ✅ To be created
- [ ] `docs/user_guide/01_Overview.md` - ⚠️ Add legacy notice
- [ ] `docs/user_guide/02_Getting_Started.md` - ⚠️ Add legacy notice
- [ ] `docs/user_guide/03_Workflow_Guide.md` - ⚠️ Add legacy notice
- [ ] `docs/user_guide/04_Tool_Reference.md` - ⚠️ Add legacy notice
- [ ] `docs/technical/05_JSON_Schema.md` - ⚠️ Add legacy notice
- [ ] `docs/technical/06_Excel_Schema.md` - ⚠️ Add legacy notice
- [ ] `docs/technical/07_ID_Conventions.md` - ⚠️ Add legacy notice
- [ ] `docs/technical/09_Troubleshooting.md` - ⚠️ Add legacy notice
- [ ] `docs/technical/10_Code_Architecture.md` - ⚠️ Add legacy notice

### Coverage Checklist

**CLI Commands (15 total):**
- [ ] interactive
- [ ] export-excel
- [ ] import-excel
- [ ] export-drawio
- [ ] import-drawio
- [ ] validate
- [ ] snapshot
- [ ] export-all-excel
- [ ] init
- [ ] generate-view
- [ ] export-library
- [ ] import-library
- [ ] library-sync
- [ ] export-all
- [ ] import-all

**Core Modules:**
- [ ] data_access._base_repo
- [ ] data_access.library_repo
- [ ] data_access.project_repo
- [ ] data_access.layout_repo
- [ ] tools.cli (main entry point)
- [ ] tools.excel (10 modules)
- [ ] tools.drawio (3 modules)
- [ ] tools.validation.schema_enforcer
- [ ] config.paths

**JSON Schemas:**
- [ ] device_type.schema.json
- [ ] connector_type.schema.json
- [ ] port_type.schema.json
- [ ] pin_type.schema.json
- [ ] device_instance.schema.json
- [ ] net.schema.json
- [ ] view.schema.json
- [ ] view_node.schema.json
- [ ] view_edge.schema.json

**Enums:**
- [ ] class_enums.json
- [ ] subclass_enums.json
- [ ] electrical_class_enums.json
- [ ] safety_critical_enums.json
- [ ] signal_role_enums.json
- [ ] voltage_domain_enums.json

**Workflows:**
- [ ] Project initialization (init)
- [ ] Library management (export-library, import-library, library-sync)
- [ ] Device instance management (export-excel, import-excel for device-instances)
- [ ] Netlist management (export-excel, import-excel for netlist)
- [ ] View generation (generate-view)
- [ ] Draw.io round-trip (export-drawio, import-drawio)
- [ ] Validation (validate)
- [ ] Snapshots (snapshot)
- [ ] Unified workflows (export-all, import-all)

---

## ✅ Resolution Tracking

**Mark items as resolved when:**
1. Documented in new reference docs
2. Legacy notices added to old docs
3. Examples tested and verified
4. Unknowns investigated and clarified

**Current Progress:**
- Total items: ~95
- Resolved: 0
- In progress: 0
- Not started: ~95
