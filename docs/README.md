# RaceCarWiringTool Documentation

> **Complete guide to the JSON-first wiring harness design system**

This directory contains comprehensive documentation for `racecar-wiring-tool`, a Python package that manages race car wiring harness data as structured JSON with round-trip support for Excel and Draw.io.

---

## Quick Start

Get up and running in 5 commands:

```bash
# 1. Install package
pip install -e .

# 2. Initialize new project
racecar-wiring init UA-29

# 3. Export library to Excel (view/edit device types)
racecar-wiring export-library library.xlsx

# 4. Create device instances and nets
racecar-wiring export-all UA-29 project.xlsx
# Edit project.xlsx in Excel, then:
racecar-wiring import-all UA-29 project.xlsx --apply

# 5. Generate wiring diagram
racecar-wiring generate-view UA-29 --type harness-overview
racecar-wiring export-drawio --view harness-overview-01 diagram.drawio
```

See [Overview Guide](overview/index.md) for detailed walkthrough with diagrams.

---

## Documentation Map

### 📘 Overview

**[overview/index.md](overview/index.md)** (587 lines)
- **Purpose:** Start here for zero-to-result workflow with Mermaid diagrams
- **Contents:**
  - System architecture diagram
  - Round-trip workflows (Library→Excel, Project→Excel, Netlist→View→Draw.io)
  - 6-step quick start guide with examples
  - Data flow sequence diagrams
- **Audience:** New users, onboarding, high-level understanding

**[overview/cli-ui-guide.md](overview/cli-ui-guide.md)** (short)
- **Purpose:** Quick guide to the terminal CLI and interactive UI
- **Contents:**
  - All CLI commands at a glance
  - Root entry point UI usage
  - Typical end-to-end workflow
- **Audience:** New users, CLI runners

---

### 📗 Reference

**[reference/cli.md](reference/cli.md)** (1,050+ lines)
- **Purpose:** Complete CLI command reference with examples
- **Contents:**
  - All 15 commands documented (`export-excel`, `import-excel`, `export-library`, `import-library`, `export-drawio`, `import-drawio`, `generate-view`, `validate`, `snapshot`, `init`, `library-sync`, `export-all`, `import-all`, `export-all-excel`, `interactive`)
  - Common tasks (10 step-by-step recipes)
  - Exit codes and error handling
- **Audience:** Daily users, CLI reference, task automation

**[reference/modules.md](reference/modules.md)** (663 lines)
- **Purpose:** Module architecture and Python APIs
- **Contents:**
  - Repository pattern (`BaseJsonRepository`)
  - Data access layer (`LibraryRepository`, `ProjectRepository`)
  - Excel tools (10 modules: `ExcelGenerator`, `LibraryImporter`, `DeviceInstanceImporter`, etc.)
  - Draw.io tools (3 modules: `DrawIoExporter`, `DrawIoImporter`, `DrawIoTemplateGenerator`)
  - Validation system
- **Audience:** Developers, code contributors, integration engineers

**[reference/inputs.md](reference/inputs.md)** (462 lines)
- **Purpose:** JSON schemas, enums, configuration files, library structure
- **Contents:**
  - 9 JSON schemas (device types, connector types, device instances, nets, views, etc.)
  - 6 enum files (device class, voltage domain, signal role, safety critical, electrical class, subclass)
  - Configuration files (`paths.json`, `diagram_layout.json`, `diagram_styles.json`)
  - ID conventions (prefix rules: A:, D:, P:, WP:, E:; sanitization; validation regex)
  - Library structure (two-tier resolution: project-local → main library)
- **Audience:** Schema authors, data modelers, validators

**[reference/outputs.md](reference/outputs.md)** (436 lines)
- **Purpose:** Excel workbooks, Draw.io diagrams, snapshots, validation reports
- **Contents:**
  - 5 Excel workbook types (device instances, nets, library, unified, full project)
  - Excel sheet schemas (columns, types, validations, dropdowns)
  - Draw.io round-trip workflow (export → edit → import → re-export)
  - Snapshot system (versioned backups)
  - Validation reports (JSON format)
- **Audience:** Excel users, diagram editors, QA engineers

**[reference/troubleshooting.md](reference/troubleshooting.md)** (~300 lines)
- **Purpose:** Common errors and solutions
- **Contents:**
  - Schema validation errors (`Required property`, `Invalid enum value`, `Type mismatch`)
  - Excel import errors (`Missing required columns`, `Invalid data type`, `Duplicate IDs`)
  - File system errors (`File not found`, `Invalid path`, `Permission denied`)
  - Draw.io import errors (`Invalid XML`, `Missing mxGraphModel`, `Unknown element`)
  - CLI errors (`Unknown command`, `Invalid option`, `Missing argument`)
- **Audience:** Troubleshooters, error resolvers, support engineers

---

### 📙 Analysis & Review

**[docs-alignment-report.md](docs-alignment-report.md)**
- **Purpose:** Gap analysis documenting code vs docs mismatches (completed consolidation summary)
- **Contents:**
  - Codebase inventory (38 Python files, 15 CLI commands, 9 schemas, 6 enums)
  - Legacy content identified (~40% of docs described obsolete Draw.io-first workflow)
  - Current architecture (JSON-first, repository pattern)
  - Consolidation plan (delete legacy, enhance current)
- **Audience:** Project maintainers, documentation authors

**[_review/gaps-and-questions.md](_review/gaps-and-questions.md)**
- **Purpose:** Checklist of 95 mismatches and unknowns (tracking document)
- **Contents:**
  - 🔴 Critical gaps (obsolete scripts referenced in docs but not in code)
  - 🟡 Undocumented features (15 CLI commands vs 5 documented scripts)
  - 🔵 Unknown unknowns (features discovered in code, not in docs)
- **Audience:** Code reviewers, QA engineers

---

### 📕 Package Specs

**[PRD.md](PRD.md)**
- **Purpose:** Product Requirements Document (original specifications)
- **Contents:**
  - Project goals and scope
  - User stories (electrical engineers, system integrators)
  - Data model requirements (devices, nets, views)
  - Tool requirements (CLI, validation, Excel/Draw.io round-trip)
- **Audience:** Product owners, project managers, stakeholders

**[Wiring_Harness_Drawing_Standards.md](Wiring_Harness_Drawing_Standards.md)**
- **Purpose:** Drawing conventions and standards
- **Contents:**
  - Symbol libraries (connectors, devices, wires)
  - Layout rules (spacing, grouping, labeling)
  - Color coding (voltage domains, signal types)
  - Annotation guidelines (reference designators, wire gauges, pin numbers)
- **Audience:** Diagram creators, electrical engineers, draftspersons

---

## Documentation Structure

```
docs/
├── README.md (you are here)
├── docs-alignment-report.md (gap analysis, consolidation summary)
├── PRD.md (product requirements)
├── Wiring_Harness_Drawing_Standards.md (drawing conventions)
├── overview/
│   └── index.md (quick start + Mermaid diagrams)
├── reference/
│   ├── cli.md (all 15 commands + common tasks)
│   ├── modules.md (architecture + Python APIs)
│   ├── inputs.md (schemas, enums, configs, library)
│   ├── outputs.md (Excel, Draw.io, snapshots)
│   └── troubleshooting.md (errors + solutions)
└── _review/
    └── gaps-and-questions.md (95-item checklist)
```

**Total:** 13 active documentation files (~4,500 lines)

**Deprecated:** Legacy folders deleted during consolidation (~6,150 lines removed):
- `user_guide/` (obsolete Draw.io-first workflow)
- `technical/` (non-existent scripts)
- `migration/` (one-time bootstrap guide)
- `Prompting/` (AI development guidance)

---

## How to Navigate

### "I want to..."

| Task | Go To |
|------|-------|
| **Learn the system from scratch** | [overview/index.md](overview/index.md) → Start with architecture diagram + 6-step guide |
| **Run a specific command** | [reference/cli.md](reference/cli.md) → Find command in alphabetical list |
| **Follow a step-by-step recipe** | [reference/cli.md](reference/cli.md#common-tasks) → 10 task recipes (add device type, create project, generate diagram, etc.) |
| **Understand the Python modules** | [reference/modules.md](reference/modules.md) → Repository pattern + API reference |
| **Know what JSON schemas exist** | [reference/inputs.md](reference/inputs.md) → 9 schemas + examples |
| **Edit Excel workbooks correctly** | [reference/outputs.md](reference/outputs.md) → Excel sheet schemas + column specs |
| **Fix an error message** | [reference/troubleshooting.md](reference/troubleshooting.md) → Error categories + solutions |
| **Contribute code** | [reference/modules.md](reference/modules.md) → Architecture + coding patterns |
| **Understand ID naming rules** | [reference/inputs.md](reference/inputs.md#id-conventions) → Prefix rules (A:, D:, P:, WP:, E:) + sanitization |
| **Review project requirements** | [PRD.md](PRD.md) → Original product specs + user stories |
| **Check drawing standards** | [Wiring_Harness_Drawing_Standards.md](Wiring_Harness_Drawing_Standards.md) → Symbol libraries + layout rules |
| **See what's missing or wrong** | [_review/gaps-and-questions.md](_review/gaps-and-questions.md) → 95-item gap checklist |

---

## Source of Truth Hierarchy

1. **Code** (`src/racecar_wiring_tool/`) → Authoritative implementation
2. **JSON Schemas** (`library/schemas/`, `projects/schemas/`) → Data contracts
3. **Reference Docs** (`docs/reference/`) → API and CLI specs
4. **Overview Docs** (`docs/overview/`) → Workflow guides
5. **PRD** (`docs/PRD.md`) → Original requirements

If documentation conflicts with code, **code wins**. Use [docs-alignment-report.md](docs-alignment-report.md) to track known gaps.

---

## Maintenance Guidelines

### Adding New Features

1. **Implement code** in `src/racecar_wiring_tool/`
2. **Update CLI reference** in [reference/cli.md](reference/cli.md) if command added/changed
3. **Update module reference** in [reference/modules.md](reference/modules.md) if new class/method
4. **Update schema reference** in [reference/inputs.md](reference/inputs.md) if schema added/changed
5. **Update output reference** in [reference/outputs.md](reference/outputs.md) if Excel/Draw.io format changed
6. **Add common task recipe** in [reference/cli.md](reference/cli.md#common-tasks) if workflow enabled
7. **Update troubleshooting** in [reference/troubleshooting.md](reference/troubleshooting.md) if new error types

### Fixing Documentation Bugs

1. **Verify against code** using `grep_search` or `semantic_search`
2. **Update reference docs** to match implementation
3. **Add gap to** [_review/gaps-and-questions.md](_review/gaps-and-questions.md) if systemic issue
4. **Mark resolved** in [docs-alignment-report.md](docs-alignment-report.md) when fixed

### Documentation Review Checklist

- [ ] All CLI commands in [reference/cli.md](reference/cli.md) match `racecar-wiring --help`
- [ ] All schemas in [reference/inputs.md](reference/inputs.md) match `*.schema.json` files
- [ ] All Python modules in [reference/modules.md](reference/modules.md) match `src/` structure
- [ ] All Excel sheets in [reference/outputs.md](reference/outputs.md) match `ExcelGenerator` classes
- [ ] All common tasks in [reference/cli.md](reference/cli.md#common-tasks) execute successfully
- [ ] All Mermaid diagrams in [overview/index.md](overview/index.md) render correctly
- [ ] All cross-references link to existing files
- [ ] No references to deleted legacy files (`user_guide/`, `technical/`, `migration/`, `Prompting/`)

---

## For AI Agents

When using this documentation as context:

- **Start with** [overview/index.md](overview/index.md) for system understanding
- **Reference** [reference/cli.md](reference/cli.md) for command usage
- **Consult** [reference/modules.md](reference/modules.md) for code architecture
- **Validate** [reference/inputs.md](reference/inputs.md) for schema compliance
- **Check** [reference/troubleshooting.md](reference/troubleshooting.md) for error resolution
- **Trust code over docs** when conflicts arise
- **Use** [_review/gaps-and-questions.md](_review/gaps-and-questions.md) to identify known unknowns

**Key architectural facts:**
- JSON-first (NOT Draw.io-first) — JSON files are source of truth
- Repository pattern for data access (`BaseJsonRepository` → `LibraryRepository`, `ProjectRepository`)
- Two-tier library resolution (project-local overrides main library)
- Excel and Draw.io are "projection layers" (views of JSON data)
- 15 CLI commands (`racecar-wiring <command>`)
- 9 JSON schemas (4 library, 5 project)
- 6 enum files (device class, voltage domain, signal role, safety critical, electrical class, subclass)

---

## Contact & Support

- **Issues:** See [reference/troubleshooting.md](reference/troubleshooting.md)
- **Contributing:** See [reference/modules.md](reference/modules.md) for architecture
- **Questions:** Check [_review/gaps-and-questions.md](_review/gaps-and-questions.md) for known gaps

---

**Last Updated:** 2025-05-30 (Post-consolidation — deleted ~6,150 lines of legacy docs, created ~4,500 lines of current docs)
