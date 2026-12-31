# Spec Delta

## Purpose

Znajduje w plikach setupu odwołania do rzeczy, które nie istnieją: ścieżek, komend i skryptów hooków, bez uruchamiania agenta i bez modelu.

## ADDED Requirements

### Requirement: Komenda lint
`heeded lint` SHALL sprawdzić setup widziany z folderu uruchomienia i wypisać po jednym znalezisku na problem. Każde znalezisko MUST mieć: czego dotyczy (plik, a dla tekstu także numer linii), dowód i propozycję działania. Komenda MUST kończyć się kodem 0 także wtedy, gdy są znaleziska.

#### Scenario: Problem w instrukcjach
- **WHEN** linia 3 pliku `CLAUDE.md` projektu wskazuje brakującą ścieżkę
- **THEN** wynik zawiera znalezisko z tym plikiem i numerem 3, a kod wyjścia to 0

#### Scenario: Czysty setup
- **WHEN** żadne sprawdzenie niczego nie znajduje
- **THEN** komenda mówi, że nie ma znalezisk

#### Scenario: Błąd odczytu
- **WHEN** jednego pliku setupu nie da się odczytać albo sparsować
- **THEN** wynik ma ostrzeżenie ze ścieżką, a reszta plików jest sprawdzona

### Requirement: Tylko pliki własne
Linter SHALL sprawdzać wyłącznie pliki ze źródłem `user`, `project` albo `local`.

#### Scenario: Skill z pluginu
- **WHEN** skill z włączonego pluginu wskazuje brakującą ścieżkę
- **THEN** nie ma znaleziska

### Requirement: Bez treści plików w wyniku
Dowód MUST zawierać najwyżej samo błędne odwołanie (ścieżkę, nazwę programu albo skryptu), bez reszty linii i bez całej komendy hooka.

#### Scenario: Sekret w komendzie hooka
- **WHEN** komenda hooka zawiera token i wskazuje brakujący skrypt
- **THEN** wynik pokazuje ścieżkę skryptu, a tokenu nie ma

### Requirement: Co jest ścieżką
Linter SHALL sprawdzać cele linków markdown, `@importy` i teksty w backtickach bez spacji, które mają ukośnik i rozszerzenie albo kończą się ukośnikiem. Cel linku nie potrzebuje ukośnika ani rozszerzenia, a `@import` potrzebuje samego rozszerzenia. MUST pominąć adresy URL, same kotwice, wzorce ze znakami `*`, `<`, `>`, `{`, `}`, `$` oraz zawartość bloków kodu.

#### Scenario: Brakujący plik w backtickach
- **WHEN** plik zawiera `docs/brak.md` w backtickach i takiego pliku nie ma
- **THEN** jest znalezisko

#### Scenario: Fałszywe alarmy
- **WHEN** plik zawiera w backtickach `Java/Python`, `.env`, `src/*.py` i `https://example.com/a.html`
- **THEN** nie ma znalezisk

#### Scenario: Przykład w bloku kodu
- **WHEN** brakująca ścieżka stoi w bloku kodu
- **THEN** nie ma znaleziska

### Requirement: Baza ścieżki
Ścieżka względna MUST być zgłoszona tylko wtedy, gdy nie istnieje ani od folderu pliku, ani od korzenia repo. W plikach z folderu ustawień użytkownika SHALL być sprawdzane tylko ścieżki bezwzględne i zaczynające się od `~/`. Folder uruchomienia nie jest osobną bazą.

#### Scenario: Ścieżka od korzenia repo
- **WHEN** `.claude/rules/a.md` wskazuje `docs/x.md`, a plik leży w `docs` w korzeniu repo
- **THEN** nie ma znaleziska

#### Scenario: Plik tylko w podfolderze uruchomienia
- **WHEN** główny `CLAUDE.md` wskazuje `scripts/build.py`, plik leży w `api/scripts/build.py`, a komenda rusza w `api`
- **THEN** jest znalezisko

#### Scenario: Plik globalny
- **WHEN** `CLAUDE.md` użytkownika wskazuje brakujące `docs/x.md` oraz brakujące `~/notatki/y.md`
- **THEN** jest tylko znalezisko dla `~/notatki/y.md`

### Requirement: Brakujący program
Dla tekstu w backtickach z co najmniej dwoma słowami linter SHALL zgłosić pierwsze słowo, jeśli wygląda na nazwę programu i nie ma go w PATH. MUST pominąć polecenia wbudowane powłoki, nazwy skilli, komend i agentów ze skanu oraz skrócone podkomendy.

#### Scenario: Brak narzędzia
- **WHEN** plik zawiera `nieistniejacy-program run` w backtickach
- **THEN** jest znalezisko z nazwą `nieistniejacy-program`

#### Scenario: Polecenie powłoki
- **WHEN** plik zawiera `cd src` w backtickach
- **THEN** nie ma znaleziska

#### Scenario: Skrócona podkomenda
- **WHEN** plik zawiera w backtickach `git stash pop` i dalej `stash list`, a `git` jest w PATH
- **THEN** nie ma znaleziska dla `stash`

#### Scenario: Nazwa skilla
- **WHEN** plik zawiera `my-skill add-auth` w backtickach, a skan zna skill `my-skill`
- **THEN** nie ma znaleziska

### Requirement: Brakujący skrypt projektu
W plikach `project` i `local` linter SHALL zgłosić `npm run X` bez `X` w `package.json` oraz `make X` bez celu `X` w `Makefile`. Gdy takiego pliku projektu nie ma, MUST nie zgłaszać skryptu.

#### Scenario: Usunięty skrypt
- **WHEN** plik zawiera `npm run build`, a `package.json` nie ma skryptu `build`
- **THEN** jest znalezisko

#### Scenario: Istniejący cel
- **WHEN** plik zawiera `make test`, a `Makefile` ma cel `test`
- **THEN** nie ma znaleziska

### Requirement: Skrypt hooka
Dla hooków z własnych plików settings linter SHALL zgłosić wskazaną w komendzie albo w `args` ścieżkę skryptu, której nie ma. MUST podstawić `CLAUDE_PROJECT_DIR`. Hooki, z których nie da się pewnie wyciąć ścieżki, MUST być policzone i pokazane jako `Skipped hooks: N of M`.

#### Scenario: Brakujący skrypt
- **WHEN** hook ma `args` z `${CLAUDE_PROJECT_DIR}/.claude/hooks/brak.py`
- **THEN** jest znalezisko z tą ścieżką

#### Scenario: Nieznana zmienna
- **WHEN** jedyny hook uruchamia `"$INNY_DIR/x.sh"`
- **THEN** nie ma znaleziska, a wynik mówi `Skipped hooks: 1 of 1`
