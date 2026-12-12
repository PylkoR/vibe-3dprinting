# printlab

Szablon do generowania modeli 3D do druku: opisujesz część, Claude Code pisze skrypt [CadQuery](https://cadquery.readthedocs.io/), buduje STL i sprawdza wynik.

## Start na nowym urządzeniu

Potrzebne: [git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/), [Claude Code](https://claude.com/claude-code) z subskrypcją.

```sh
git clone <adres-repo> 3dprint
cd 3dprint
uv sync
claude
```

`uv sync` pobiera właściwego Pythona i biblioteki. Potem po prostu opisz, czego potrzebujesz.

Opcjonalnie do interaktywnego oglądania modeli: pobierz [CQ-editor](https://github.com/CadQuery/CQ-editor/releases), otwórz skrypt z `cad_models/` i włącz automatyczne przeładowanie w preferencjach edytora.

## Polecenia

| Polecenie | Działanie |
|---|---|
| `uv run new <nazwa>` | nowy skrypt w `cad_models/` z szablonu |
| `uv run build cad_models/<nazwa>.py` | STL do `stl_files/`, podgląd do `previews/`, kontrola geometrii |

## Konfiguracja

Drukarka, dysza, filament i luzy: `config/printer.yaml`.

## Zdjęcia i szkice

Wrzuć plik do `photos/` i podaj jego nazwę w rozmowie. Dodaj wymiary z suwmiarki.

## Co trafia do gita

Tylko szablon. Modele, skrypty modeli, STL, g-code i zdjęcia są ignorowane, więc **nie mają kopii w repozytorium**. Jeśli są ważne, zabezpiecz je osobno.
