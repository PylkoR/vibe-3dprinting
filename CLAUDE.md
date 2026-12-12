# Projekt: modele do druku 3D w CadQuery

Użytkownik opisuje część, a Ty piszesz parametryczny skrypt CadQuery, budujesz go i sprawdzasz. Rozmawiaj po polsku.

## Zanim zaczniesz
Przeczytaj `config/printer.yaml` (drukarka, dysza, filament, luzy). Nie zakładaj tych wartości z pamięci.

## Struktura
- `cad_models/` - skrypty modeli, jeden plik na projekt (poza gitem)
- `stl_files/`, `previews/` - generowane przez `build` (poza gitem)
- `g_code/` - pliki ze slicera (poza gitem)
- `photos/` - zdjęcia i szkice od użytkownika (poza gitem)
- `templates/`, `src/printlab/`, `config/` - część wspólna szablonu (w gicie)

## Praca nad modelem
1. Ustal wymiary krytyczne (to, co ma pasować do istniejącej rzeczy). Jeśli brakuje któregoś, zapytaj i nie zgaduj. Wymiary nieistotne dobierz sam i powiedz, jakie przyjąłeś.
2. `uv run new <nazwa>`, potem edytuj `cad_models/<nazwa>.py`.
3. `uv run build cad_models/<nazwa>.py`
4. Napraw wszystkie pozycje `BŁĄD`, a następnie **otwórz PNG z `previews/`** i sprawdź, czy kształt zgadza się z opisem. Sam brak błędów tego nie dowodzi. Elementy wewnętrzne, niewidoczne w widokach, sprawdź przekrojem lub zapytaniem o geometrię.
5. Podaj wymiary gabarytowe, przyjęte założenia, sugerowaną orientację i czy potrzebne są podpory.

Przy poprawkach edytuj istniejący plik. Nie nadpisuj innych modeli użytkownika.

## Zasady dla skryptów
- Wzoruj się na `templates/model_template.py`: parametry jako stałe na górze, wynik w `result`, `show_object` tylko pod warunkiem.
- Importuj tylko `cadquery` i bibliotekę standardową (CQ-editor ma własnego Pythona i nie widzi `.venv`). Wartości z configu przepisuj do parametrów z komentarzem, skąd pochodzą.
- Jednostki: mm. Model stoi na Z = 0, w orientacji do druku.
- Unikaj podpór: trzymaj się `design.max_overhang_deg`, używaj faz zamiast zaokrągleń na dolnych krawędziach, poziome otwory rób w kształcie łzy, jeśli są duże.
- Ścianki nie cieńsze niż `design.min_wall`.
- Fillety i fazy dodawaj na końcu, bo najczęściej psują geometrię.
- Gwinty drukowane poniżej M8 odradzaj: lepsza wkładka gwintowana albo gniazdo na nakrętkę.

## Zdjęcia
- Obejrzyj plik z `photos/` i opisz, co rozpoznajesz, zanim zaczniesz modelować.
- Zdjęcie daje kształt i proporcje, nie dokładne wymiary. Poproś o pomiary suwmiarką i wypisz konkretnie, które są potrzebne.
- Szacunek ze zdjęcia z linijką w kadrze oznaczaj jako szacunek.
- Przy częściach pasowanych zaproponuj najpierw mały wydruk testowy samego fragmentu z pasowaniem.
