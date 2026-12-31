# Proposal

## Why

Pliki setupu odwołują się do ścieżek, komend i skryptów, które po czasie przestają istnieć, a agent dalej je czyta. `heeded scan` już wie, które pliki agent widzi, więc można to sprawdzić kodem, bez modelu.

## What Changes

- Nowa komenda `heeded lint`: skanuje setup z folderu uruchomienia i wypisuje znaleziska jako tekst.
- Wspólny kształt znaleziska `Finding`: czego dotyczy, dowód, co zrobić.
- Trzy sprawdzenia plików własnych: brakująca ścieżka, brakująca komenda, hook wskazujący brakujący skrypt.
- `heeded scan` działa bez zmian.
- Poza zakresem: bloki instrukcji, tokeny, powtórki, raport HTML, pliki cudze.

## Capabilities

### New Capabilities
- `setup-linter`: wykrywanie w plikach setupu problemów widocznych bez uruchamiania agenta.

### Modified Capabilities

## Impact

- Kod: nowy moduł lintera i `Finding`, nowa komenda w `src/heeded/cli.py`, korzeń repo w `Inventory`.
- Zależności: bez nowych.
- [docs/design.md](../../../docs/design.md): etap 1 idzie w dwóch zmianach, `heeded lint` powstaje przed raportem HTML.
