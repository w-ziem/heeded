# Design

## Context

- `claude_code.scan` zwraca `Inventory`: pliki (`SetupFile` bez treści) i ostrzeżenia. Korzeń repo zna tylko skaner (`_Scanner.repo`).
- Hooki w settings mają dwie formy: sam `command` (string dla powłoki) albo `command` plus lista `args`.
- Uzasadnienia i oceny opcji: [docs/linter-design.md](../../../docs/linter-design.md).

## Goals / Non-Goals

**Goals:**
- `Finding` jako jedyny wynik sprawdzeń, używany też w etapach 2 i 3.
- Sprawdzenia testowalne na plikach w `tmp_path`.

**Non-Goals:**
- Plugin system, rejestr sprawdzeń, `severity`, kod wyjścia zależny od znalezisk.

## Decisions

- **Moduły:** `finding.py` (`Finding(subject, evidence, action)`, dataclass jak `SetupFile`) i `linter.py`. `cli.py` tylko woła i drukuje. Odrzucone: paczka z modułem na sprawdzenie, bo to trzy funkcje.
- **Treść:** linter sam czyta `file.path`. Odrzucone: pole `text` w `SetupFile`, bo treść z sekretami krążyłaby po programie.
- **Korzeń repo:** nowe pole `Inventory.repo`, wypełniane przez skaner. Odrzucone: druga pętla szukająca `.git` w linterze.
- **Parsowanie markdown:** `without_fences` wydzielone z `_without_code` w `claude_code.py` czyści bloki kodu i zachowuje numery linii, reszta to regexy. Odrzucone: przełącznik na linii z trzema backtickami (gubi się na `~~~` i na bloku w bloku) i parser markdown jako nowa zależność.
- **Komendy tylko z backticków w linii**, nie z bloków kodu: bloki to często przykłady i pseudokod.
- **Program w PATH:** `shutil.which` plus jawna lista poleceń wbudowanych, bo `which` ich nie widzi (zwłaszcza na Windows). Na prawdziwym setupie dało to 27 znalezisk, wszystkie fałszywe, więc odpadają też nazwy skilli, komend i agentów, nazwy z kropką oraz skrócone podkomendy (`new change`, gdy w tym samym pliku jest `openspec new change`). Zostały 4.
- **`CLAUDE_PROJECT_DIR`:** dla settings `project` i `local` to folder nad `.claude`, dla `user` folder uruchomienia. Względne ścieżki w hookach liczą się od tego samego folderu.
- **Pliki użytkownika:** bez `npm run` i `make`, bo dotyczą dowolnego projektu (ta sama zasada co dla ścieżek).

- **Komenda hooka:** ścieżka jest wycinana tylko z prostej komendy. Łączenie przez `&&`, `|`, przekierowanie, backslash albo inna zmienna daje hook pominięty, a nie zgadywany.

## Risks / Trade-offs

- [Proza w backtickach, np. dwa zwykłe słowa, wygląda jak komenda] → wymagaj małej litery na początku i znaków nazwy programu; test na fałszywy alarm; potem sprawdź na własnym setupie.
- [Przykładowa ścieżka typu `tests/test_x.py`] → świadomie zostaje jako znalezisko.
- [Martwa względna ścieżka w pliku użytkownika] → nie zostanie zgłoszona, także w Twoich skillach z `~/.claude`.
- [Program dostępny tylko w venv albo alias] → możliwy fałszywy alarm.
- [Skrócona podkomenda, której pełna forma jest w innym pliku] → fałszywy alarm.
- [Ścieżka z innego systemu, np. `/etc/x.conf` na Windows] → nie jest sprawdzana.
