# Tasks

Testy używają `tmp_path` i zmyślonej treści, nigdy prawdziwego `~/.claude`.

## 1. Wpis i tabela

- [x] 1.1 Dodać `SetupFile` i skan poziomów managed i user (`CLAUDE.md`, `rules`, `settings.json`). Sprawdzenie: `uv run pytest` potwierdza źródło, długość i `load`, w tym regułę z `paths` i bez.
- [x] 1.2 Podłączyć skan do `heeded scan`: tabela, ostrzeżenia pod nią, kod 0. Sprawdzenie: test CLI dla zwykłego setupu, braku setupu, zepsutego `settings.json` i sekretu, który nie trafia do wyniku.
- [x] 1.3 Dopisać w `docs/design.md` managed do kroku „Skan” i listę plików jako pierwszy krok etapu 1. Sprawdzenie: `git diff docs/design.md` pokazuje tylko te dwie zmiany.

## 2. Projekt

- [x] 2.1 Dodać przejście w górę: `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `rules` i ustawienia projektu. Sprawdzenie: testy na serwis w monorepo, brak sąsiedniego serwisu i repo w katalogu domowym (jeden wpis, źródło `user`).
- [x] 2.2 Dodać przejście w dół z pomijaniem folderów zależności i wnętrza `.claude`. Sprawdzenie: testy na podserwis, `node_modules`, `.claude/worktrees` i zapętlony link.
- [x] 2.3 Dodać `AGENTS.md` jako zamiennik. Sprawdzenie: testy na oba pliki obecne i na sam `AGENTS.md`.
- [x] 2.4 Dodać importy `@ścieżka`. Sprawdzenie: testy na ścieżkę względną, limit 4 poziomów, cykl, zapis w kodzie i zwykłą wzmiankę `@ktos`.
- [x] 2.5 Dodać pamięć: `MEMORY.md` jako `start`, pozostałe pliki jako `on_demand`. Sprawdzenie: test z folderem pamięci i bez niego.

## 3. Skille, agenci, pluginy

- [x] 3.1 Dodać skille, komendy i agentów użytkownika i projektu. Sprawdzenie: testy na symlink, zepsuty link, `.trash` i `disable-model-invocation`. Na Windows testy używają junctionów, bo symlink wymaga uprawnień administratora.
- [x] 3.2 Dodać włączone pluginy z `installed_plugins.json`. Sprawdzenie: testy na plugin wyłączony, `CLAUDE.md` w pluginie, własne ścieżki w `plugin.json` i hooki wpisane w `plugin.json`.
- [x] 3.3 Dodać pluginy i skille z claude.ai. Sprawdzenie: testy na dwie generacje, folder o nazwie UUID, wyłączenie przez `@synced` i nieczytelny manifest.

## 4. Sprawdzenie całości

- [x] 4.1 Uruchomić `uv run pytest` i `uv run ruff check`. Sprawdzenie: oba bez błędów.
- [x] 4.2 Uruchomić `uv run heeded scan` w tym repo i porównać z wynikiem `claude -p "/context all"` w tym samym folderze. Sprawdzenie: instrukcje ze `start` są te same, a skille z listy Claude Code, których brakuje w skanie, są wyłącznie wbudowane albo z serwerów MCP. Wyniku z prawdziwymi ścieżkami nie zapisywać w repo.
