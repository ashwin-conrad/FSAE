# Documentation Alignment Report

**Date:** January 20, 2026  
**Package:** racecar-wiring-tool v0.1.0  
**Scope:** Full alignment of `./docs` to current codebase state

---

## Executive Summary

The documentation partially reflects an **older Draw.io-centric workflow** from a previous iteration of the tool. The current codebase implements a **JSON-first architecture** with:

- Hierarchical library system (device types, connector types, enums)
- Project-local library overrides
- Multiple Excel export/import workflows (device-types, device-instances, netlist, unified library, unified all-in-one)
- Draw.io export/import for views
- View generation from netlists with topology filtering
- Schema validation and snapshot capabilities
- Interactive and command-line interfaces

**Gap Summary:**
- Docs describe obsolete Draw.io-first workflow with `parse_drawio.py`, `sync_json_to_excel.py`, `apply_json_to_drawio.py`
- Current CLI has 15+ commands not documented
- Library system architecture (project-local library, library sync) not covered
- Schema structure documented for old harness_data.json format
- New JSON schemas (device_type, connector_type, device_instance, net, view, view_node, view_edge) not documented

---

## Current Codebase Structure

### 1. Core Modules

| Module | Path | Purpose | Documented? |
|--------|------|---------|-------------|
| **CLI** | `tools/cli.py` | Main CLI with 15 commands | ❌ Partially |
| **Data Access** | `data_access/` | Repository pattern for JSON CRUD | ❌ No |
| ↳ `_base_repo.py` | Base repository with schema validation | ❌ No |
| ↳ `library_repo.py` | Library data access (device types, connector types, enums) | ❌ No |
| ↳ `project_repo.py` | Project data access with library resolution | ❌ No |
| ↳ `layout_repo.py` | Layout/style configuration | ❌ No |
| **Excel Tools** | `tools/excel/` | Excel import/export | ⚠️ Outdated |
| ↳ `export_device_types.py` | Library → Excel | ❌ No |
| ↳ `import_device_types.py` | Excel → Library | ❌ No |
| ↳ `export_instances.py` | Project instances → Excel | ❌ No |
| ↳ `import_instances.py` | Excel → Project instances | ❌ No |
| ↳ `export_netlist.py` | Project netlist → Excel | ❌ No |
| ↳ `import_netlist.py` | Excel → Project netlist | ❌ No |
| ↳ `export_library.py` | Hierarchical library → Excel | ❌ No |
| ↳ `import_library.py` | Excel → Hierarchical library | ❌ No |
| ↳ `export_all.py` | Unified workbook export | ❌ No |
| ↳ `import_all.py` | Unified workbook import | ❌ No |
| **Draw.io Tools** | `tools/drawio/` | Draw.io integration | ⚠️ Outdated |
| ↳ `export_drawio.py` | View → Draw.io diagram | ❌ No |
| ↳ `import_drawio.py` | Draw.io → View (layout sync) | ❌ No |
| ↳ `generate_view.py` | Generate view from netlist with filters | ❌ No |
| **Validation** | `tools/validation/` | Schema enforcement | ❌ No |
| ↳ `schema_enforcer.py` | JSON Schema validation | ❌ No |
| **Config** | `config/` | Path and settings management | ❌ No |
| ↳ `paths.py` | Dynamic path resolution | ❌ No |
| ↳ `paths.json` | Path mappings | ❌ No |
| ↳ `diagram_layout.json` | Layout configuration | ❌ No |
| ↳ `diagram_styles.json` | Style configuration | ❌ No |

### 2. CLI Commands (15 total)

| Command | Purpose | Documented? |
|---------|---------|-------------|
| `interactive` | Launch interactive menu-driven CLI | ❌ No |
| `export-excel` | Export domain to Excel (device-types, device-instances, netlist) | ⚠️ Partial |
| `import-excel` | Import domain from Excel | ⚠️ Partial |
| `export-drawio` | Export view to Draw.io diagram | ❌ No |
| `import-drawio` | Import Draw.io layout updates to view | ❌ No |
| `validate` | Validate all JSON against schemas | ❌ No |
| `snapshot` | Create timestamped snapshot of library + projects | ❌ No |
| `export-all-excel` | Export all Excel domains to directory | ❌ No |
| `init` | Initialize new project directory with library copy | ❌ No |
| `generate-view` | Generate view from netlist with topology filters | ❌ No |
| `export-library` | Export hierarchical library workbook | ❌ No |
| `import-library` | Import hierarchical library workbook | ❌ No |
| `library-sync` | Sync main library to project library | ❌ No |
| `export-all` | Export unified workbook (library + project) | ❌ No |
| `import-all` | Import unified workbook | ❌ No |

### 3. Input Files & Configurations

| Type | Path | Purpose | Documented? |
|------|------|---------|-------------|
| **JSON Schemas** | `library/schemas/*.schema.json` | Device type, connector type, port type, pin type | ⚠️ Outdated |
| **JSON Schemas** | `projects/schemas/*.schema.json` | Device instance, net, view, view_node, view_edge | ❌ No |
| **Enums** | `library/enums/*.json` | Class, subclass, electrical_class, safety_critical, signal_role, voltage_domain | ❌ No |
| **Library Data** | `library/data/device_types/*.json` | Device type definitions | ❌ No |
| **Library Data** | `library/data/connector_types/*.json` | Connector type definitions | ❌ No |
| **Project Data** | `projects/<name>/device_instances/*.json` | Device instances | ❌ No |
| **Project Data** | `projects/<name>/nets/*.json` | Net definitions (wire connections) | ❌ No |
| **Project Data** | `projects/<name>/views/*.json` | View definitions (diagram nodes/edges) | ❌ No |
| **Project Library** | `projects/<name>/library/` | Project-local library overrides | ❌ No |
| **Config** | `config/paths.json` | Path mappings | ❌ No |
| **Config** | `config/diagram_layout.json` | Layout parameters | ❌ No |
| **Config** | `config/diagram_styles.json` | Visual style definitions | ❌ No |
| **Templates** | `drawio/templates/template.drawio` | Base Draw.io template | ❌ No |

### 4. Output Files

| Output | Generated By | Purpose | Documented? |
|--------|--------------|---------|-------------|
| `*.xlsx` | `export-excel`, `export-library`, `export-all` | Excel workbooks for editing | ⚠️ Partial |
| `*.drawio` | `export-drawio` | Draw.io diagrams | ⚠️ Partial |
| `snapshots/<tag>/` | `snapshot` | Timestamped backups | ❌ No |
| Updated JSON | `import-*` commands | Modified library/project data | ❌ No |
| Validation report | `validate` | Schema compliance errors | ❌ No |

---

## Documentation Gaps

### Critical Gaps

1. **No JSON schema reference for current structures**
   - Device type schema (ports, pins, properties)
   - Connector type schema
   - Device instance schema
   - Net schema (connections, wire properties)
   - View schema (nodes, edges, layout)

2. **Library system architecture missing**
   - Two-tier library (main + project-local)
   - Library resolution order
   - Library sync workflow
   - Enum management

3. **CLI command reference outdated**
   - Missing 10+ commands
   - No examples for new workflows
   - No interactive CLI documentation

4. **No round-trip workflow for current architecture**
   - JSON → Excel → JSON flow
   - JSON → Draw.io → JSON flow
   - View generation from netlist

### Minor Gaps

5. Data access layer (repository pattern) undocumented
6. Configuration system (paths.json, diagram configs) not explained
7. Schema validation workflow not covered
8. Project initialization workflow missing
9. Snapshot/backup strategy not documented

---

## Proposed Documentation Tree

```
docs/
├── README.md                          # How docs are organized, SoT declaration
│
├── overview/
│   └── index.md                       # Round-trip flow with Mermaid + zero-to-result
│
├── reference/
│   ├── cli.md                         # All 15 CLI commands with examples
│   ├── modules.md                     # Module architecture and APIs
│   ├── inputs.md                      # Schemas, enums, configs, library structure
│   └── outputs.md                     # Excel, Draw.io, snapshots, validation reports
│
├── _review/
│   └── gaps-and-questions.md          # Alignment checklist (this review)
│
├── user_guide/                        # KEEP existing, mark as legacy/archive
│   ├── 01_Overview.md                 # ⚠️ LEGACY - describes old workflow
│   ├── 02_Getting_Started.md
│   ├── 03_Workflow_Guide.md
│   └── 04_Tool_Reference.md           # ⚠️ LEGACY - missing 10+ commands
│
├── technical/                         # KEEP existing, mark as legacy/archive
│   ├── 05_JSON_Schema.md              # ⚠️ LEGACY - harness_data.json format
│   ├── 06_Excel_Schema.md
│   ├── 07_ID_Conventions.md
│   ├── 09_Troubleshooting.md
│   └── 10_Code_Architecture.md        # ⚠️ LEGACY - parse_drawio.py, etc.
│
├── migration/                         # KEEP as-is (historical)
│   └── 08_Bootstrap_Guide.md
│
├── Prompting/                         # KEEP as-is (development guidance)
│   ├── ImplementationPromptGuide.md
│   ├── PromptingTips.md
│   └── prompt_templates/
│
├── PRD.md                             # KEEP (placeholder)
└── Wiring_Harness_Drawing_Standards.md  # KEEP (standards reference)
```

### Changes Summary

**NEW:**
- `docs/README.md` - Documentation map and SoT declaration
- `docs/overview/index.md` - Modern workflow with Mermaid diagrams
- `docs/reference/cli.md` - Complete CLI reference
- `docs/reference/modules.md` - Module architecture
- `docs/reference/inputs.md` - Schemas, configs, library structure
- `docs/reference/outputs.md` - Output formats and files
- `docs/_review/gaps-and-questions.md` - This alignment checklist

**UPDATED:**
- `docs/user_guide/*.md` - Add legacy notices at top
- `docs/technical/*.md` - Add legacy notices at top

**KEPT AS-IS:**
- `docs/migration/` - Historical reference
- `docs/Prompting/` - Development guidance
- `docs/PRD.md` - Product requirements
- `docs/Wiring_Harness_Drawing_Standards.md` - Standards

---

## Verification Checklist

### Code → Docs Alignment

- [ ] All 15 CLI commands documented in `reference/cli.md`
- [ ] All modules in `src/racecar_wiring_tool/` covered in `reference/modules.md`
- [ ] All JSON schemas documented in `reference/inputs.md`
- [ ] All enum files documented in `reference/inputs.md`
- [ ] All config files documented in `reference/inputs.md`
- [ ] All output formats documented in `reference/outputs.md`
- [ ] Round-trip workflow reflects current architecture in `overview/index.md`
- [ ] Library system (main + project-local) explained in `reference/inputs.md`
- [ ] Data access layer (repositories) explained in `reference/modules.md`

### Claims Validation

From existing docs:
- ❌ `parse_drawio.py` → Not found in codebase (obsolete)
- ❌ `sync_json_to_excel.py` → Not found in codebase (obsolete)
- ❌ `sync_excel_to_json.py` → Not found in codebase (obsolete)
- ❌ `apply_json_to_drawio.py` → Not found in codebase (obsolete)
- ❌ `validate_harness.py` → Not found (replaced by `schema_enforcer.py`)
- ❌ `harness_data.json` as SoT → Not found (replaced by separate JSON files per entity)
- ❌ `master_harness.xlsx` → Not found (replaced by domain-specific workbooks)
- ✅ Excel import/export → Present (but different domains/structure)
- ✅ Draw.io export/import → Present (for views, not full harness)
- ✅ Schema validation → Present (`SchemaEnforcer`)

---

## Recommendations

1. **Immediate Actions:**
   - Create new reference documentation reflecting current architecture
   - Add "LEGACY" warnings to outdated user_guide and technical docs
   - Document all 15 CLI commands with working examples

2. **Archive Strategy:**
   - Keep existing docs in `user_guide/` and `technical/` for historical reference
   - Add clear deprecation notices at the top of each file
   - Link to new documentation from old files

3. **Source of Truth:**
   - Update `docs/README.md` to declare JSON schemas as SoT for data structures
   - Update `docs/README.md` to declare code as SoT for behavior
   - Update `docs/README.md` to explain doc organization and versioning

4. **Testing Documentation:**
   - Verify all CLI examples work against current code
   - Validate all schema references point to existing files
   - Check all file paths in examples are correct

---

## Metrics

- **Modules in codebase:** 38 Python files
- **CLI commands:** 15
- **JSON schemas:** 9 (4 library + 5 project)
- **Enum files:** 6
- **Excel tools:** 10 (5 export, 5 import)
- **Draw.io tools:** 3
- **Documented commands (current):** ~3-5 (outdated)
- **Documentation coverage:** ~30% (outdated)
- **Target coverage:** 100% (current architecture)

---

## Next Steps

See `docs/_review/gaps-and-questions.md` for detailed alignment checklist.
