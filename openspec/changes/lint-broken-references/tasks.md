# Tasks

Grupa 1 zaczęta ręcznie, resztę pisze agent, review robi człowiek.

## 1. Szkielet

- [x] 1.1 Dodaj `Inventory.repo` i wypełnij je w skanerze; test: w repo to korzeń, poza repo `None`
- [x] 1.2 Dodaj `Finding` i komendę `heeded lint`, która skanuje i mówi „brak znalezisk” oraz wypisuje ostrzeżenia; test w `tests/test_cli.py`

## 2. Ścieżki

- [x] 2.1 Wyciągaj kandydatów z numerem linii (linki, `@importy`, backticki), pomijając bloki kodu; testy na scenariusze „Co jest ścieżką”
- [x] 2.2 Rozwiązuj od folderu pliku i korzenia repo, z regułą dla plików użytkownika, tylko dla plików własnych; testy na scenariusze „Baza ścieżki” i „Tylko pliki własne”

## 3. Komendy

- [x] 3.1 Zgłaszaj brakujący program z PATH z pominięciem poleceń wbudowanych; testy z podmienionym `shutil.which`, prawdziwy problem i fałszywy alarm
- [x] 3.2 Sprawdzaj `npm run` i `make` wobec `package.json` i `Makefile`; testy na oba scenariusze i na brak pliku projektu

## 4. Hooki

- [x] 4.1 Wytnij ścieżki skryptów z `command` i `args`, podstaw `CLAUDE_PROJECT_DIR`, licz pominięte; testy na scenariusze „Skrypt hooka” i sekret w komendzie

## 5. Domknięcie

- [x] 5.1 Zaktualizuj `docs/design.md` (etap 1 w dwóch zmianach, `heeded lint`) i komendy w `CLAUDE.md`
- [x] 5.2 Uruchom `uv run pytest`, `uv run ruff check` i `uv run heeded lint` na tym repo; przejrzyj fałszywe alarmy
