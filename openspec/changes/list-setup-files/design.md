# Design

## Context

`src/heeded/cli.py` ma dziś pustą komendę `scan`, testów nie ma. Reguły wczytywania pochodzą z [dokumentacji Claude Code](https://code.claude.com/docs/en/memory), a układ folderów `synced` z obserwacji na wersji 2.1.356 (25.12.2026), bo dokumentacja go nie opisuje.

## Goals / Non-Goals

**Goals:**
- Cała wiedza o plikach Claude Code w jednym module.
- Kolejny harness to nowy moduł zwracający te same wpisy.

**Non-Goals:**
- Klasa bazowa, rejestr harnessów ani system wtyczek. Przy jednym harnessie byłoby to zgadywanie.
- Trzymanie treści plików. Następny krok odczyta ją ze ścieżki.

## Decisions

**Podział na moduły**

```
cli.py           scan: wywoluje skan, drukuje tabele i ostrzezenia
claude_code.py   LOCATIONS + przejscie katalogow, importy, pluginy
setup_file.py    SetupFile: harness, source, kind, path, chars, lines, load
```

- `source`: `managed`, `user`, `project`, `local`, `plugin:<nazwa>`, `claude.ai`.
- `kind`: `instructions`, `rule`, `memory`, `skill`, `command`, `agent`, `settings`, `hooks`.
- `SetupFile` to zamrożony `dataclass`. Dane tworzy nasz kod, więc walidacja Pydantic nic tu nie daje.

**Ścieżki jako lista w Pythonie, nie JSON.** Proste miejsca opisuje stała `LOCATIONS`, resztę funkcje.
- Odrzucone: config JSON. Nie opisze przejścia w górę, importów ani włączonych pluginów, więc wiedza rozjechałaby się na dwa pliki. Projekty YawLabs/ctxlint i tqakdev/ctxlint też trzymają wzorce w kodzie.

**Kolejność zbierania usuwa dublety.** Najpierw managed i user, potem projekt w górę, na końcu w dół. Ścieżka już zebrana jest pomijana, na Windows bez względu na wielkość liter.
- Porównujemy ścieżkę widzianą przez agenta, nie cel symlinku. Dwa skille podlinkowane do jednego folderu to dla agenta dwa skille.

**Symlinki zależnie od miejsca**
- `skills/*/SKILL.md`: sprawdzane wprost, więc link działa jak folder.
- `rules` i `agents`: przejście rekurencyjne z linkami, z pamięcią odwiedzonych prawdziwych ścieżek.
- Drzewo repo: bez wchodzenia w podlinkowane foldery.

**W dół nie wchodzimy do `.claude`.** Z każdego `.claude` bierzemy tylko znane miejsca, bo `.claude/worktrees` może zawierać pełne kopie repo.

**Skąd wiadomo, który plugin działa**
- Zwykłe: `installed_plugins.json` daje folder, a `enabledPlugins` z połączonych ustawień rozstrzyga, czy działa. Bez wpisu decyduje `defaultEnabled` z `plugin.json`, domyślnie `true`. Instalacje dla innego projektu są pomijane.
- Składniki: domyślne foldery oraz ścieżki z `plugin.json`. Hooki wpisane w `plugin.json` dają wpis tego pliku.
- Z claude.ai: `plugins/synced/<konto>/manifest.json`. Folder to `name`, a od generacji 2 `name~g<generation>`. Czytelną nazwę daje `plugin.json`, bo folder humanizera to UUID. Wpis `"<nazwa>@synced": false` wyłącza plugin.
- Skille: `skills/synced/<konto>/manifest.json`. Przy kilku kontach wygrywa najnowsze `lastUpdated`, z ostrzeżeniem.

**Nagłówek YAML bez nowej zależności.** Potrzebne są tylko dwa fakty: czy jest klucz `paths` i czy `disable-model-invocation` ma `true`. Wystarczy sprawdzić linie między `---`.

**Długość to znaki i linie po odczycie UTF-8.** Zawsze całego pliku, także gdy na start wchodzi tylko opis albo pierwsze 200 linii `MEMORY.md`. Tokeny dojdą z linterem.

**Folder użytkownika jest parametrem funkcji skanu.** Domyślnie `CLAUDE_CONFIG_DIR`, a bez niej `~/.claude`. Dzięki temu testy działają na `tmp_path` i nie dotykają prawdziwego setupu.

**Reguły wczytywania sprawdzone na Claude Code 2.1.356.** `claude -p "/context all"` wypisuje wczytane pliki bez wywołania modelu.
- `CLAUDE.md`, `.claude/CLAUDE.md` i `.claude/rules` wczytują się ze wszystkich katalogów powyżej. Dla `rules` dokumentacja tego nie mówi.
- `.claude/settings.json` liczy się tylko z folderu startu ([dokumentacja](https://code.claude.com/docs/en/settings)).
- Plik agenta bez `name` i `description` jest pomijany, bo Claude Code go ignoruje.

## Risks / Trade-offs

- [Import spoza folderu startu wczytuje się dopiero po zgodzie użytkownika] → skan pokazuje go zawsze, więc plik może być na liście, choć agent go nie czyta.
- [Układ `synced` zmieni się z wersją] → ostrzeżenie zamiast błędu. Wzór `~g<generation>` znam z jednego przykładu.
- [Lista różni się od tego, co wczytał agent] → ręczne porównanie z zapisem sesji w zadaniu 4.2.
- [Nie uwzględniamy `claudeMdExcludes` ani zmienionego ustawienia Project instructions] → plik może być na liście, choć agent go nie czyta. Do uzupełnienia przy porównaniu z historią.
- [Nazwa folderu pamięci to odwzorowana ścieżka repo, bez opisu w dokumentacji] → gdy folderu nie ma, nie ma wpisu.
- [Managed wysłane z serwera organizacji nie jest plikiem] → skan go nie zobaczy.
- [Duże repo spowalnia przejście w dół] → pomijamy foldery zależności, a skan nie czyta plików spoza znanych miejsc.
