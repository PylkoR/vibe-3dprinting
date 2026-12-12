"""``uv run new <name>``: create a new model script from the template."""

import argparse
import shutil
import sys

from printlab.config import ROOT


def main() -> None:
    """Command line entry point."""
    parser = argparse.ArgumentParser(description="New model from the template")
    parser.add_argument("name", help="model name, e.g. cable_holder")
    name = parser.parse_args().name.removesuffix(".py")

    target = ROOT / "results" / "cad_scripts" / f"{name}.py"
    if target.exists():
        sys.exit(f"File already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "src" / "templates" / "model_template.py", target)
    print(target.relative_to(ROOT).as_posix())
