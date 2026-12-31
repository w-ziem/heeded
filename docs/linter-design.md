# Linter setupu (etap 1): decyzje

Ustalenia o linterze, czyli części heeded, która czyta pliki setupu i zgłasza problemy bez uruchamiania agenta. Powstaje w dwóch zmianach: najpierw model `Finding` i trzy sprawdzenia istnienia, potem bloki instrukcji, tokeny i powtórki. Diagram: [linter-design-visual.html](linter-design-visual.html).

## Pojęcia

| Termin | Znaczenie | Nie mówić |
|---|---|---|
| linter | Kod, który czyta pliki setupu i zgłasza problemy widoczne bez agenta i bez modelu | analizator AI |
| znalezisko | Jeden zgłoszony problem w kształcie `Finding` | błąd, warning |
| plik własny | Plik, który użytkownik sam pisze (źródła `user`, `project`, `local`) | |
| plik cudzy | Plik z pluginu albo z claude.ai, można go tylko wyłączyć | |
| blok instrukcji | Punkt listy albo akapit wycięty kodem; reguła albo zwykły kontekst | reguła, dopóki nikt tego nie rozstrzygnął |

## Po co

Wczytywarka plików już działa (`heeded scan`). Trzeba ustalić, co linter sprawdza, na czym i z jakim wynikiem, bez wywołań modelu.

## Zakres zmian

**Zmiana 1:** `Finding`, komenda `heeded lint` z wynikiem tekstowym, sprawdzenia: nieistniejąca ścieżka, nieistniejąca komenda, hook wskazujący brakujący skrypt.

**Zmiana 2:** podział na bloki instrukcji, tokeny na blok, powtórzone bloki.

## Kluczowe decyzje

Oceny: UX, poprawność, ryzyko, koszt działania. `-` znaczy nie dotyczy.

### Blok instrukcji to punkt listy albo akapit

Nagłówki są kontekstem, blok kodu przykleja się do poprzedniego bloku.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| **Punkt listy albo akapit** | good | mixed | mixed | good |
| Cała sekcja pod nagłówkiem | poor | poor | good | good |
| Tylko zdania brzmiące jak nakaz | mixed | poor | poor | good |

- Cała sekcja: za gruba jednostka na tokeny i powtórki.
- Słowa nakazu: gubią reguły po cichu i zależą od języka. Ryzyko sekcji jest mniejsze, ale jednostka byłaby bezużyteczna.

### LLM oznacza reguły dopiero w etapie 2

Linter liczy bloki i nie zgaduje, które są regułami. Etykietę nadaje LLM przy karcie sprawdzenia.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| **W etapie 2, przy karcie** | mixed | good | good | good |
| Opcjonalny krok w etapie 1 z cache po hashu | good | mixed | mixed | mixed |
| LLM sam wyciąga reguły z pliku | mixed | poor | poor | poor |

- Krok w etapie 1: żadne sprawdzenie nie potrzebuje etykiety, a wymagałby `Runner` wcześniej. Koszt: raport etapu 1 pokazuje tokeny na blok, nie na regułę.
- LLM zamiast cięcia: może przeformułować albo zgubić regułę i nie da się wskazać linii.

### Ścieżki sprawdzane w linkach, importach i backtickach

Linki markdown, `@importy` oraz tekst w backtickach, który ma ukośnik i rozszerzenie albo kończy się ukośnikiem. Wzorce z `*` i `<x>` są pomijane.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| Tylko linki i `@importy` | good | mixed | good | good |
| **Linki, importy i backticki ze ścieżką** | good | good | mixed | good |
| Każdy token podobny do ścieżki | poor | poor | poor | good |

- Tylko linki: ścieżki w instrukcjach stoją głównie w backtickach, więc prawie nic nie znajdzie, mimo mniejszego ryzyka.
- Każdy token: zalew fałszywych alarmów (`Java/Python`).

### Baza ścieżki: folder pliku i korzeń repo

Znalezisko powstaje, gdy ścieżka nie istnieje ani od folderu pliku, ani od korzenia repo. W plikach z `~/.claude` sprawdzane są tylko ścieżki `~/...` i bezwzględne. Folder, z którego uruchomiono `heeded lint`, nie jest bazą.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| **Folder pliku i korzeń repo** | good | good | good | good |
| Jak wyżej plus szukanie końcówki ścieżki w całym repo | mixed | poor | mixed | good |
| Także folder uruchomienia | mixed | mixed | mixed | good |

- Szukanie końcówki: ukrywa nieprecyzyjne instrukcje.
- Folder uruchomienia: ten sam plik byłby raz dobry, raz zły. Przykład: `scripts/build.py` w głównym `CLAUDE.md`, plik w `api/scripts/build.py`, uruchomienie w `api/` by milczało.

### Nieistniejąca komenda: program w PATH i skrypt projektu

Dwa sprawdzenia: pierwsze słowo komendy w backtickach (co najmniej dwa słowa) nie istnieje w PATH (`shutil.which`); `npm run X` bez `X` w `package.json` albo `make X` bez celu w `Makefile`.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| **Program w PATH** | good | mixed | mixed | good |
| **Skrypt projektu** | good | good | good | good |
| Slash komenda spoza skanu | mixed | poor | poor | good |

- Slash komendy: zgłaszałyby wbudowane komendy (`/doctor`) i wymagały ręcznej listy.

### `Finding` ma trzy pola

`subject` (ścieżka i linia), `evidence`, `action`.

| Opcja | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| **Trzy pola** | good | good | good | good |
| Trzy pola plus `check` i `severity` | mixed | mixed | mixed | good |

- `severity`: trzy sprawdzenia mają tę samą wagę. Pole można dodać, gdy pojawi się odbiorca.

### Powtórki: teraz `difflib`, w etapie 2 LLM

Docelowo powtórki porównuje LLM. Zmiana 2 robi to na razie podobieństwem tekstu z `difflib` powyżej progu (punkt wyjścia 0.85), a raport pokazuje oba bloki.

| Sposób porównania | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| Identyczne po normalizacji | mixed | mixed | good | good |
| `difflib` z progiem | good | mixed | mixed | good |
| **LLM porównuje znaczenie (cel)** | good | good | mixed | poor |

| Kiedy | UX | Poprawność | Ryzyko | Koszt |
|---|---|---|---|---|
| Całość dopiero w etapie 2 | mixed | good | good | good |
| `Runner` i LLM już w zmianie 2 | good | mixed | mixed | mixed |
| **`difflib` teraz, LLM w etapie 2** | good | mixed | good | good |

- Identyczność: przepuszcza drobne przeróbki.
- Całość w etapie 2: etap 1 nie pokazałby żadnych powtórek. Wybrana opcja płaci za to kodem, który później trzeba usunąć albo utrzymywać obok LLM.
- LLM już teraz: łamie założenie etapu 1 bez modelu.

## Pozostałe wybory

- Pliki własne przechodzą wszystkie sprawdzenia. Pliki cudze tylko tokeny i powtórki z regułami własnymi.
- Dwie zmiany OpenSpec, każda jako osobny PR (odrzucone: jedna duża, pięć małych).
- Wynik: nowa komenda `heeded lint` w terminalu; HTML jako osobna zmiana. `heeded scan` zostaje bez zmian.
- Linter sam czyta `file.path`; `SetupFile` nie dostaje pola z treścią.
- Hooki: sprawdzane tylko z własnych plików settings i tylko to, co da się pewnie wyciąć (ścieżka do pliku, podstawiony `$CLAUDE_PROJECT_DIR`). Reszta jest liczona jako "pominięte: N".
- Tokeny: `znaki / 4`, w raporcie opisane jako szacunek.

## Sprawdzone fakty

- `heeded scan` na tym repo: około 90 plików, z czego około 18 ma źródło `user` lub `project`.
- `SetupFile` trzyma `chars` i `lines`, bez treści. Skaner zachowuje tekst tylko dla instrukcji i reguł.
- `jinja2` jest w zależnościach, raportu HTML jeszcze nie ma.

## Ryzyka

- Fałszywe alarmy na przykładowych ścieżkach w backtickach (`tests/test_x.py`).
- Martwa względna ścieżka w pliku globalnym nie zostanie zgłoszona.
- Program będący aliasem powłoki albo dostępny tylko w venv może dać fałszywy alarm.
- `difflib` przepuści parafrazy, a krótkie bloki mogą dawać fałszywe trafienia. Próg trzeba dobrać na prawdziwych plikach.
- `znaki / 4` zaniża liczbę tokenów dla polskiego tekstu.
- Tabela "które sprawdzenie dla którego źródła" wymaga utrzymania.

## Do zrobienia w design.md

[design.md](design.md) trzeba zaktualizować w tej samej zmianie, która rozjeżdża się z nim: etap 1 jako dwie zmiany, `heeded lint` przed raportem HTML, powtórki przez `difflib` z LLM w etapie 2.

## Otwarte wątki

- Kryterium ukończenia etapu 1 w design.md (raport pokazuje teksty wstrzykiwane przez pluginy) wymaga historii sesji i HTML. Żadna z dwóch zmian tego nie obejmuje.
- Podział pracy w zmianie 1: chęć napisania jej ręcznie (`Finding`, wyciąganie ścieżek, trzy sprawdzenia), z agentem od spec, tasks, podpowiedzi i review. Niepotwierdzone.
