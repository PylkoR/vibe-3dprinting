"""uv run new <nazwa> - tworzy nowy skrypt modelu z szablonu."""

import argparse
import shutil
import sys

from printlab.config import ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description="Nowy model z szablonu")
    parser.add_argument("name", help="nazwa modelu, np. uchwyt_kabla")
    name = parser.parse_args().name.removesuffix(".py")

    target = ROOT / "cad_models" / f"{name}.py"
    if target.exists():
        sys.exit(f"Plik już istnieje: {target}")
    target.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "templates" / "model_template.py", target)
    print(target.relative_to(ROOT).as_posix())
