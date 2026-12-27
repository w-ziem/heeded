# Proposal

## Why

Żeby wyciągać reguły i sprawdzać, czy dotarły do modelu, heeded musi najpierw wiedzieć, z jakich plików składa się setup. Dziś `heeded scan` tylko wypisuje tekst, a zwykłe szukanie `*.md` daje złą listę: gubi skille podpięte symlinkami i dokłada pliki, których Claude Code nie czyta.

## What Changes

- `heeded scan` wypisuje w terminalu tabelę plików setupu Claude Code widocznych z folderu uruchomienia.
- Zakres: managed, user, projekt (w górę i w dół od folderu uruchomienia), local, importy `@ścieżka`, pamięć automatyczna, skille, komendy, agenci, ustawienia, włączone pluginy oraz pluginy i skille pobrane z claude.ai.
- Każdy wpis mówi, skąd plik pochodzi, czym jest, jaką ma długość i kiedy trafia do agenta.
- Czego nie da się odczytać, trafia do ostrzeżeń pod tabelą. Skan działa dalej.

Poza zakresem: wyciąganie reguł, linter, liczenie tokenów, raport HTML, automatyczne porównanie z historią sesji, inne harnessy, serwery MCP i output styles.

## Capabilities

### New Capabilities

- `setup-inventory`: które pliki setupu widzi agent uruchomiony w danym folderze, z długością i momentem wczytania.

### Modified Capabilities

Brak.

## Impact

- Kod: `src/heeded/cli.py`, nowe moduły w `src/heeded/`, nowy folder `tests/`.
- Zależności: bez zmian.
- Dokumentacja: `docs/design.md` dostaje managed i listę plików jako pierwszy krok etapu 1.
- Dane: skan tylko czyta `~/.claude`. Pokazuje ścieżki i długości, nigdy treść.
