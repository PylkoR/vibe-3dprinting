"""uv run build <skrypt> - eksport STL, kontrola bryły i podgląd PNG."""

import argparse
import runpy
import sys
from pathlib import Path

import cadquery as cq
import vtk

from printlab.config import ROOT, load_config


def to_shape(obj) -> cq.Shape:
    if isinstance(obj, cq.Workplane):
        shapes = [v for v in obj.vals() if isinstance(v, cq.Shape)]
        if not shapes:
            raise ValueError("Workplane nie zawiera żadnej bryły")
        return shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)
    if isinstance(obj, cq.Shape):
        return obj
    raise TypeError(f"Nieobsługiwany typ: {type(obj).__name__}")


def read_stl(path: Path) -> vtk.vtkPolyData:
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    return reader.GetOutput()


def open_edges(mesh: vtk.vtkPolyData) -> int:
    edges = vtk.vtkFeatureEdges()
    edges.SetInputData(mesh)
    edges.BoundaryEdgesOn()
    edges.NonManifoldEdgesOn()
    edges.FeatureEdgesOff()
    edges.ManifoldEdgesOff()
    edges.Update()
    return edges.GetOutput().GetNumberOfCells()


def render(mesh: vtk.vtkPolyData, path: Path) -> None:
    """Cztery widoki: izometryczny, z góry, z przodu, z prawej."""
    views = [
        ("iso", (0.0, 0.5, 0.5, 1.0), (1, -1, 0.8), (0, 0, 1)),
        ("gora (XY)", (0.5, 0.5, 1.0, 1.0), (0, 0, 1), (0, 1, 0)),
        ("przod (XZ)", (0.0, 0.0, 0.5, 0.5), (0, -1, 0), (0, 0, 1)),
        ("prawo (YZ)", (0.5, 0.0, 1.0, 0.5), (1, 0, 0), (0, 0, 1)),
    ]
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputData(mesh)
    normals.SetFeatureAngle(30)
    outline = vtk.vtkFeatureEdges()
    outline.SetInputData(mesh)
    outline.SetFeatureAngle(25)
    outline.ColoringOff()

    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(1600, 1200)

    for label, viewport, direction, up in views:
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
        text.SetPosition(10, 10)  # względem widoku
        renderer.AddViewProp(text)

        camera = renderer.GetActiveCamera()
        camera.ParallelProjectionOn()
        center = mesh.GetCenter()
        camera.SetFocalPoint(*center)
        camera.SetPosition(*(c + d for c, d in zip(center, direction)))
        camera.SetViewUp(*up)
        renderer.ResetCamera()
        camera.Zoom(1.2)
        window.AddRenderer(renderer)

    window.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(grab.GetOutputPort())
    writer.Write()


def build_part(name: str, shape: cq.Shape, config: dict) -> bool:
    stl = ROOT / "stl_files" / f"{name}.stl"
    png = ROOT / "previews" / f"{name}.png"
    stl.parent.mkdir(exist_ok=True)
    png.parent.mkdir(exist_ok=True)

    cq.exporters.export(shape, str(stl), tolerance=0.01, angularTolerance=0.1)
    mesh = read_stl(stl)

    box = shape.BoundingBox()
    size = (box.xlen, box.ylen, box.zlen)
    bed = config["printer"]["build_volume"]
    fits = size[2] <= bed["z"] and (
        (size[0] <= bed["x"] and size[1] <= bed["y"])
        or (size[1] <= bed["x"] and size[0] <= bed["y"])
    )
    solids = len(shape.Solids())
    holes = open_edges(mesh)

    errors = []
    if not shape.isValid():
        errors.append("niepoprawna geometria BREP")
    if solids != 1:
        errors.append(f"liczba brył: {solids} (powinna być 1)")
    if holes:
        errors.append(f"siatka STL nie jest szczelna ({holes} wadliwych krawędzi)")
    if not fits:
        errors.append("nie mieści się w polu roboczym")

    print(f"== {name}")
    print(f"   wymiary X/Y/Z: {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm")
    print(f"   objętość: {shape.Volume() / 1000:.2f} cm3")
    if abs(box.zmin) > 0.01:
        print(f"   uwaga: spód modelu na Z={box.zmin:.2f}, a nie na 0")
    for error in errors:
        print(f"   BŁĄD: {error}")

    render(mesh, png)
    print(f"   STL:     {stl.relative_to(ROOT).as_posix()}")
    print(f"   podgląd: {png.relative_to(ROOT).as_posix()}")
    return not errors


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Buduje model ze skryptu CadQuery")
    parser.add_argument("script", type=Path, help="np. cad_models/uchwyt.py")
    script = parser.parse_args().script
    if not script.is_file():
        sys.exit(f"Brak pliku: {script}")

    result = runpy.run_path(str(script)).get("result")
    if result is None:
        sys.exit("Skrypt musi definiować zmienną `result`")

    parts = result if isinstance(result, dict) else {"": result}
    config = load_config()
    ok = [
        build_part(f"{script.stem}_{key}" if key else script.stem, to_shape(obj), config)
        for key, obj in parts.items()
    ]
    if not all(ok):
        sys.exit(1)
