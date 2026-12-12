# printlab

A template for generating 3D-printable models: you describe a part, Claude Code writes a [CadQuery](https://cadquery.readthedocs.io/) script, builds it and checks the result.

## Setup on a new machine

You need [git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) and [Claude Code](https://claude.com/claude-code) with a subscription.

```sh
git clone <repo-url> 3dprint
cd 3dprint
uv sync
claude
```

`uv sync` downloads the right Python and the libraries. Then just describe what you need.

Optional, for viewing models interactively: download [CQ-editor](https://github.com/CadQuery/CQ-editor/releases), open a script from `results/cad_scripts/` and enable auto-reload in the editor preferences.

## Commands

| Command | What it does |
|---|---|
| `uv run new <name>` | new script in `results/cad_scripts/` from the template |
| `uv run build results/cad_scripts/<name>.py` | STL to `results/stl_files/`, STEP to `results/model_files/`, dimensioned preview to `results/previews/`, geometry checks |
| `uv run ruff check` / `uv run ruff format` | lint and format the code |

## Directory layout

| Directory | Contents |
|---|---|
| `config/` | printer and filament parameters |
| `src/` | tool code (`printlab/`) and the model template (`templates/`) |
| `input/` | your photos and sketches |
| `results/` | `cad_scripts/`, `stl_files/`, `model_files/`, `previews/`, `g_code/` |

## Manual edits in CAD

Open the `.step` files from `results/model_files/` in FreeCAD, Fusion, SolidWorks and so on. They carry no feature history, and the next `build` overwrites them, so save a manually edited model under a different name.

## Configuration

Printer, nozzle, filament and clearances: `config/printer.yaml`.

## Photos and sketches

Drop a file into `input/` and mention its name in the conversation. Add caliper measurements.

## What goes into git

Only the template. Models, model scripts, STL, g-code and photos are ignored, so **the repository holds no copy of them**. Back them up separately if they matter.
