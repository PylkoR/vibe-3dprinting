"""Model name: a short description of what it is for.

Print orientation: flat base on the bed (Z = 0).
Runs in CQ-editor and via `uv run build`, so it imports only cadquery and the standard library.
"""

import cadquery as cq

# --- Parameters [mm] ---
LENGTH = 40.0
WIDTH = 20.0
THICKNESS = 4.0
HOLE_D = 4.0
HOLE_EXTRA = 0.2  # clearance.hole_extra_diameter from config/printer.yaml
HOLE_SPACING = 28.0

# --- Model ---
result = (
    cq.Workplane("XY")
    .box(LENGTH, WIDTH, THICKNESS, centered=(True, True, False))
    .faces(">Z")
    .workplane()
    .pushPoints([(-HOLE_SPACING / 2, 0), (HOLE_SPACING / 2, 0)])
    .hole(HOLE_D + HOLE_EXTRA)
)
# Several separate parts: result = {"box": box, "lid": lid}

if "show_object" in globals():  # CQ-editor only
    for part_name, part in (result if isinstance(result, dict) else {"model": result}).items():
        show_object(part, name=part_name)
