"""Nazwa modelu - krótki opis, do czego służy.

Orientacja druku: płaską podstawą na stole (Z = 0).
Działa w CQ-editor i przez `uv run build`, więc importuje tylko cadquery i bibliotekę standardową.
"""

import cadquery as cq

# --- Parametry [mm] ---
LENGTH = 40.0
WIDTH = 20.0
THICKNESS = 4.0
HOLE_D = 4.0
HOLE_EXTRA = 0.2  # clearance.hole_extra_diameter z config/printer.yaml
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
# Kilka osobnych części: result = {"pudelko": box, "pokrywka": lid}

if "show_object" in globals():  # tylko w CQ-editor
    for part_name, part in (result if isinstance(result, dict) else {"model": result}).items():
        show_object(part, name=part_name)
