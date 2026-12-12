"""``uv run build <script>``: export STL and STEP, check the solid, render a dimensioned PNG."""

import argparse
import runpy
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import cadquery as cq
import vtk

from printlab.config import ROOT, load_config

Vector = tuple[float, float, float]
# (view name, start point, end point, label)
Dimension = tuple[str, Vector, Vector, str]


def to_shape(obj: cq.Workplane | cq.Shape) -> cq.Shape:
    """Turn a model script result into a single shape (a compound if there are several)."""
    if isinstance(obj, cq.Workplane):
        shapes = [v for v in obj.vals() if isinstance(v, cq.Shape)]
        if not shapes:
            raise ValueError("The Workplane contains no solid")
        return shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)
    if isinstance(obj, cq.Shape):
        return obj
    raise TypeError(f"Unsupported type: {type(obj).__name__}")


def read_stl(path: Path) -> vtk.vtkPolyData:
    """Load an STL file as a VTK mesh."""
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    return reader.GetOutput()


def open_edges(mesh: vtk.vtkPolyData) -> int:
    """Count boundary and non-manifold edges; zero means the mesh is watertight."""
    edges = vtk.vtkFeatureEdges()
    edges.SetInputData(mesh)
    edges.BoundaryEdgesOn()
    edges.NonManifoldEdgesOn()
    edges.FeatureEdgesOff()
    edges.ManifoldEdgesOff()
    edges.Update()
    return edges.GetOutput().GetNumberOfCells()


# view name, label, viewport, direction towards the camera, screen up
VIEWS = [
    ("iso", "iso", (0.0, 0.5, 0.5, 1.0), (1, -1, 0.8), (0, 0, 1)),
    ("top", "top (XY)", (0.5, 0.5, 1.0, 1.0), (0, 0, 1), (0, 1, 0)),
    ("front", "front (XZ)", (0.0, 0.0, 0.5, 0.5), (0, -1, 0), (0, 0, 1)),
    ("right", "right (YZ)", (0.5, 0.0, 1.0, 0.5), (1, 0, 0), (0, 0, 1)),
]
WINDOW = (2000, 1500)
DIM_COLOR = (0.75, 0.1, 0.1)


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    """Dot product."""
    return sum(x * y for x, y in zip(a, b, strict=True))


def add(a: Sequence[float], b: Sequence[float], k: float = 1.0) -> Vector:
    """Return ``a + k * b``."""
    return tuple(x + k * y for x, y in zip(a, b, strict=True))


def screen_axes(direction: Vector, up: Vector) -> tuple[Vector, Vector, Vector]:
    """Unit vectors pointing towards the camera, screen right and screen up."""
    length = dot(direction, direction) ** 0.5
    d = tuple(c / length for c in direction)
    u = add(up, d, -dot(up, d))
    length = dot(u, u) ** 0.5
    u = tuple(c / length for c in u)
    r = (u[1] * d[2] - u[2] * d[1], u[2] * d[0] - u[0] * d[2], u[0] * d[1] - u[1] * d[0])
    return d, r, u


def overall_dimensions(
    bounds: Sequence[float], right: Vector, up: Vector
) -> list[tuple[Vector, Vector, str]]:
    """Overall size of a view: width below the model, height on the left, as (p1, p2, label)."""
    corners = [(x, y, z) for x in bounds[0:2] for y in bounds[2:4] for z in bounds[4:6]]
    xs = [dot(c, right) for c in corners]
    ys = [dot(c, up) for c in corners]
    gap = 0.09 * max(max(xs) - min(xs), max(ys) - min(ys))

    def point(x: float, y: float) -> Vector:
        return add(tuple(x * c for c in right), up, y)

    return [
        (point(min(xs), min(ys) - gap), point(max(xs), min(ys) - gap), f"{max(xs) - min(xs):.1f}"),
        (point(min(xs) - gap, min(ys)), point(min(xs) - gap, max(ys)), f"{max(ys) - min(ys):.1f}"),
    ]


def add_dimension(
    renderer: vtk.vtkRenderer,
    p1: Vector,
    p2: Vector,
    label: str,
    axes: tuple[Vector, Vector, Vector],
    depth: float,
    tick: float,
) -> list[Vector]:
    """Draw a labelled dimension line and return the points the camera has to keep in frame.

    The line is moved towards the camera by ``depth`` so that the model does not hide it.
    """
    d, right, up = axes
    along = add(p2, p1, -1)
    x, y = dot(along, right), dot(along, up)
    length = (x * x + y * y) ** 0.5 or 1.0
    normal = add(tuple(-y / length * c for c in right), up, x / length)
    a, b = add(p1, d, depth), add(p2, d, depth)

    for start, end in [(a, b)] + [(add(p, normal, -tick), add(p, normal, tick)) for p in (a, b)]:
        line = vtk.vtkLineSource()
        line.SetPoint1(*start)
        line.SetPoint2(*end)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(line.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*DIM_COLOR)
        actor.GetProperty().SetLighting(False)
        actor.GetProperty().SetLineWidth(2)
        renderer.AddActor(actor)

    text = vtk.vtkBillboardTextActor3D()
    text.SetInput(label)
    text.SetPosition(*((i + j) / 2 for i, j in zip(a, b, strict=True)))
    style = text.GetTextProperty()
    style.SetColor(*DIM_COLOR)
    style.SetFontSize(20)
    style.SetBackgroundColor(1, 1, 1)
    style.SetBackgroundOpacity(0.85)
    style.SetJustificationToCentered()
    style.SetVerticalJustificationToCentered()
    renderer.AddActor(text)
    return [p1, p2]


def render(mesh: vtk.vtkPolyData, path: Path, dimensions: Sequence[Dimension] = ()) -> None:
    """Save a PNG with four views: isometric, top, front and right.

    The flat views show the overall size plus the matching entries of ``dimensions``.
    """
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputData(mesh)
    normals.SetFeatureAngle(30)
    outline = vtk.vtkFeatureEdges()
    outline.SetInputData(mesh)
    outline.SetFeatureAngle(25)
    outline.ColoringOff()

    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(*WINDOW)

    bounds = mesh.GetBounds()
    corners = [(x, y, z) for x in bounds[0:2] for y in bounds[2:4] for z in bounds[4:6]]
    depth = 2 * mesh.GetLength()

    for name, label, viewport, direction, up in VIEWS:
        renderer = vtk.vtkRenderer()
        renderer.SetViewport(*viewport)
        renderer.SetBackground(1, 1, 1)
        for source, color, lit in (
            (normals, (0.45, 0.65, 0.85), True),
            (outline, (0.1, 0.1, 0.1), False),
        ):
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(source.GetOutputPort())
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetColor(*color)
            actor.GetProperty().SetLighting(lit)
            renderer.AddActor(actor)

        text = vtk.vtkTextActor()
        text.SetInput(label)
        text.GetTextProperty().SetColor(0, 0, 0)
        text.GetTextProperty().SetFontSize(22)
        text.SetPosition(10, 10)  # relative to the viewport
        renderer.AddViewProp(text)

        axes = screen_axes(direction, up)
        d, right, screen_up = axes
        shown = list(corners)
        if name != "iso":
            items = overall_dimensions(bounds, right, screen_up)
            items += [item[1:] for item in dimensions if item[0] == name]
            tick = 0.012 * mesh.GetLength()
            for p1, p2, value in items:
                shown += add_dimension(renderer, p1, p2, value, axes, depth, tick)

        # frame the model together with its dimension lines
        xs = [dot(p, right) for p in shown]
        ys = [dot(p, screen_up) for p in shown]
        center = tuple(mesh.GetCenter())
        center = add(center, right, (min(xs) + max(xs)) / 2 - dot(center, right))
        center = add(center, screen_up, (min(ys) + max(ys)) / 2 - dot(center, screen_up))
        aspect = (viewport[2] - viewport[0]) * WINDOW[0] / ((viewport[3] - viewport[1]) * WINDOW[1])

        camera = renderer.GetActiveCamera()
        camera.ParallelProjectionOn()
        camera.SetFocalPoint(*center)
        camera.SetPosition(*add(center, d, 2 * depth))
        camera.SetViewUp(*screen_up)
        camera.SetParallelScale(0.57 * max(max(ys) - min(ys), (max(xs) - min(xs)) / aspect))
        camera.SetClippingRange(0.1, 6 * depth)
        window.AddRenderer(renderer)

    window.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(grab.GetOutputPort())
    writer.Write()


def build_part(
    name: str,
    shape: cq.Shape,
    config: dict[str, Any],
    dimensions: Sequence[Dimension] = (),
) -> bool:
    """Export one part and print its report. Return False if any check failed."""
    stl = ROOT / "results" / "stl_files" / f"{name}.stl"
    png = ROOT / "results" / "previews" / f"{name}.png"
    step = ROOT / "results" / "model_files" / f"{name}.step"
    stl.parent.mkdir(parents=True, exist_ok=True)
    png.parent.mkdir(parents=True, exist_ok=True)
    step.parent.mkdir(parents=True, exist_ok=True)

    cq.exporters.export(shape, str(stl), tolerance=0.01, angularTolerance=0.1)
    cq.exporters.export(shape, str(step))
    mesh = read_stl(stl)

    # measured on the mesh: the BREP bounding box can be inflated around lofted surfaces
    x0, x1, y0, y1, z0, z1 = mesh.GetBounds()
    size = (x1 - x0, y1 - y0, z1 - z0)
    bed = config["printer"]["build_volume"]
    fits = size[2] <= bed["z"] and (
        (size[0] <= bed["x"] and size[1] <= bed["y"])
        or (size[1] <= bed["x"] and size[0] <= bed["y"])
    )
    solids = len(shape.Solids())
    holes = open_edges(mesh)

    errors = []
    if not shape.isValid():
        errors.append("invalid BREP geometry")
    if solids != 1:
        errors.append(f"number of solids: {solids} (should be 1)")
    if holes:
        errors.append(f"STL mesh is not watertight ({holes} bad edges)")
    if not fits:
        errors.append("does not fit in the build volume")

    print(f"== {name}")
    print(f"   size X/Y/Z: {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm")
    print(f"   volume: {shape.Volume() / 1000:.2f} cm3")
    if abs(z0) > 0.01:
        print(f"   warning: model bottom is at Z={z0:.2f}, not 0")
    for error in errors:
        print(f"   ERROR: {error}")

    render(mesh, png, dimensions)
    print(f"   STL:     {stl.relative_to(ROOT).as_posix()}")
    print(f"   STEP:    {step.relative_to(ROOT).as_posix()}")
    print(f"   preview: {png.relative_to(ROOT).as_posix()}")
    return not errors


def main() -> None:
    """Command line entry point."""
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Build a model from a CadQuery script")
    parser.add_argument("script", type=Path, help="e.g. results/cad_scripts/holder.py")
    script = parser.parse_args().script
    if not script.is_file():
        sys.exit(f"File not found: {script}")

    namespace = runpy.run_path(str(script))
    result = namespace.get("result")
    if result is None:
        sys.exit("The script must define a `result` variable")

    parts = result if isinstance(result, dict) else {"": result}
    config = load_config()
    dimensions = namespace.get("dimensions", {})
    if not isinstance(dimensions, dict):
        dimensions = {"": dimensions}
    ok = [
        build_part(
            f"{script.stem}_{key}" if key else script.stem,
            to_shape(obj),
            config,
            dimensions.get(key, ()),
        )
        for key, obj in parts.items()
    ]
    if not all(ok):
        sys.exit(1)
