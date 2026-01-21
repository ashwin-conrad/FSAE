# CLI and Interactive UI Guide

This guide covers two ways to use the package:
- Terminal commands (`racecar-wiring <command>`)
- Interactive UI from the repo root (`python racecar_wiring_ui.py`)

Both paths expose the same command set and workflows.

## Option 1: Terminal Commands

Install the package in editable mode from the repo root:

```bash
pip install -e .
```

Run a command:

```bash
racecar-wiring <command> [options]
```

Command list:
- `init` create a new project folder structure
- `export-library` export library workbook
- `import-library` import library workbook (requires `--apply`)
- `export-all` export unified workbook for a project
- `import-all` import unified workbook (requires `--apply`)
- `export-excel` export a single domain workbook
- `import-excel` import a single domain workbook (requires `--apply`)
- `export-all-excel` export all domain workbooks (test harness)
- `export-views` export view positions to Excel
- `generate-view` build a view from a project netlist
- `export-drawio` export a view to draw.io
- `import-drawio` import layout updates (requires `--apply`)
- `library-sync` sync main library content to a project library
- `add-connector` create a connector type via prompts
- `validate` validate JSON data against schemas
- `snapshot` create a versioned snapshot
- `interactive` launch the interactive UI

Full command details and examples live in `docs/reference/cli.md`.

## Option 2: Interactive UI (Repo Root)

From the repository root, run:

```bash
python racecar_wiring_ui.py
```

The UI provides guided prompts for all commands and required options. You can also
launch it from an installed package with:

```bash
racecar-wiring interactive
```

## Typical Workflow

1) Create a project
```bash
racecar-wiring init MY_PROJECT
```

2) Edit library and project data
```bash
racecar-wiring export-library library.xlsx
racecar-wiring export-all MY_PROJECT project.xlsx
racecar-wiring import-all MY_PROJECT project.xlsx --apply
```

3) Generate and round-trip a diagram
```bash
racecar-wiring generate-view MY_PROJECT --type harness-overview
racecar-wiring export-drawio --view <view-id> diagram.drawio
racecar-wiring import-drawio --view <view-id> diagram.drawio --apply
```

4) Validate and snapshot
```bash
racecar-wiring validate --mode strict
racecar-wiring snapshot --tag baseline
```
