# setup-inventory Specification

## Purpose

Ustala, które pliki setupu widzi agent uruchomiony w danym folderze, ile mają znaków i linii oraz kiedy trafiają do agenta. To wejście dla wyciągania reguł i lintera.

## Requirements

### Requirement: Lista plików setupu
`heeded scan` SHALL wypisać po jednym wpisie na każdy znaleziony plik setupu. Wpis MUST zawierać: harness, źródło, rodzaj, ścieżkę, liczbę znaków, liczbę linii i moment wczytania.

#### Scenario: Zwykły projekt
- **WHEN** użytkownik ma `~/.claude/CLAUDE.md` oraz `CLAUDE.md` w folderze uruchomienia i wpisuje `heeded scan`
- **THEN** tabela zawiera oba pliki, pierwszy ze źródłem `user`, drugi ze źródłem `project`, oba z harnessem `claude`

#### Scenario: Brak setupu
- **WHEN** nie istnieje żaden plik setupu
- **THEN** komenda mówi, że niczego nie znalazła, i kończy się kodem 0

### Requirement: Bez treści plików
Wynik skanu MUST NOT zawierać treści plików setupu, a skan MUST NOT niczego zapisywać ani usuwać w folderze ustawień użytkownika.

#### Scenario: Sekret w ustawieniach
- **WHEN** `settings.json` zawiera klucz API
- **THEN** wynik pokazuje tylko ścieżkę i długość tego pliku

### Requirement: Moment wczytania
Każdy wpis MUST mieć jedną z wartości: `start` (całość na starcie), `description` (na starcie tylko opis), `on_demand` (dopiero przy pracy na pasującym pliku lub folderze), `manual` (dopiero po wpisaniu komendy przez użytkownika), `indirect` (agent nie widzi pliku, tylko jego skutek).

#### Scenario: Skill
- **WHEN** skill nie wyłącza wywołania przez model
- **THEN** jego wpis ma `description`

#### Scenario: Skill tylko dla użytkownika
- **WHEN** nagłówek skilla ma `disable-model-invocation: true`
- **THEN** jego wpis ma `manual`

#### Scenario: Reguła ograniczona do ścieżek
- **WHEN** plik w `.claude/rules` ma w nagłówku `paths`
- **THEN** jego wpis ma `on_demand`, a reguła bez `paths` ma `start`

#### Scenario: Plik z hookami
- **WHEN** skan znajduje `settings.json` albo plik hooków pluginu
- **THEN** jego wpis ma `indirect`

### Requirement: Katalogi powyżej
Skan SHALL zebrać pliki instrukcji z folderu uruchomienia i wszystkich katalogów nad nim, bez katalogu głównego dysku, z wartością `start`.

#### Scenario: Uruchomienie w serwisie
- **WHEN** istnieją `repo/CLAUDE.md` i `repo/services/api/CLAUDE.md`, a skan rusza w `repo/services/api`
- **THEN** oba pliki są na liście z wartością `start`

#### Scenario: Sąsiedni serwis
- **WHEN** istnieje też `repo/services/billing/CLAUDE.md`, a skan rusza w `repo/services/api`
- **THEN** plik z `billing` nie pojawia się na liście

### Requirement: Katalogi poniżej
Skan SHALL znaleźć pliki instrukcji, reguły i skille na dowolnej głębokości pod folderem uruchomienia i nadać im wartość `on_demand`. MUST pominąć `.git`, `node_modules`, `.venv` oraz kopie repo wewnątrz `.claude`.

#### Scenario: Podserwis
- **WHEN** skan rusza w `repo`, a istnieje `repo/services/api/auth/CLAUDE.md`
- **THEN** plik jest na liście z wartością `on_demand`

#### Scenario: Zależności
- **WHEN** istnieje `repo/node_modules/lib/CLAUDE.md`
- **THEN** pliku nie ma na liście

### Requirement: Jeden wpis na ścieżkę
Ta sama ścieżka MUST pojawić się na liście najwyżej raz. Plik z folderu ustawień użytkownika MUST zachować źródło `user`.

#### Scenario: Repo w katalogu domowym
- **WHEN** repo leży w katalogu domowym, więc przejście w górę trafia na `~/.claude/CLAUDE.md`
- **THEN** plik jest na liście raz, ze źródłem `user`

### Requirement: AGENTS.md jako zamiennik
Skan SHALL dodać `AGENTS.md` tylko wtedy, gdy w folderze uruchomienia i nad nim nie ma żadnego pliku instrukcji projektu ani local.

#### Scenario: Oba pliki obecne
- **WHEN** w folderze uruchomienia są `CLAUDE.md` i `AGENTS.md`
- **THEN** na liście jest tylko `CLAUDE.md`

#### Scenario: Sam AGENTS.md
- **WHEN** w folderze uruchomienia jest tylko `AGENTS.md`, a jedynym `CLAUDE.md` nad nim jest plik użytkownika
- **THEN** `AGENTS.md` jest na liście z wartością `start`

### Requirement: Importy
Skan SHALL dodać istniejące pliki wskazane przez `@ścieżka` w instrukcjach i regułach, do 4 poziomów w głąb. Ścieżki względne liczą się od pliku importującego, a wpis dziedziczy jego źródło i moment wczytania.

#### Scenario: Import względny
- **WHEN** `CLAUDE.md` zawiera `@docs/zasady.md`, a plik istnieje
- **THEN** `docs/zasady.md` jest na liście

#### Scenario: Zapis w kodzie
- **WHEN** `@docs/zasady.md` stoi w bloku kodu albo w backtickach
- **THEN** nie jest traktowany jako import

#### Scenario: Zwykła wzmianka
- **WHEN** tekst zawiera `@ktos`, a taki plik nie istnieje
- **THEN** skan nie dodaje wpisu ani ostrzeżenia

### Requirement: Symlinki
Skan SHALL czytać pliki podpięte symlinkami i pokazywać ścieżkę, pod którą widzi je agent. Zapętlone linki MUST NOT zawiesić skanu.

#### Scenario: Podlinkowany skill
- **WHEN** `~/.claude/skills/openspec` jest linkiem do `~/.agents/skills/openspec`
- **THEN** na liście jest `~/.claude/skills/openspec/SKILL.md` z długością pliku docelowego

#### Scenario: Zepsuty link
- **WHEN** link w `skills` wskazuje na nieistniejący folder
- **THEN** pod tabelą jest ostrzeżenie, a reszta listy jest pełna

### Requirement: Usunięte skille
Skan MUST pominąć foldery w `skills`, których nazwa zaczyna się od kropki.

#### Scenario: Kosz
- **WHEN** istnieje `~/.claude/skills/.trash/x/stary/SKILL.md`
- **THEN** pliku nie ma na liście

### Requirement: Włączone pluginy
Skan SHALL dodać skille, komendy, agentów i hooki tylko z włączonych pluginów, ze źródłem `plugin:<nazwa>`. MUST ograniczyć się do miejsc, z których Claude Code wczytuje składniki pluginu.

#### Scenario: Plugin wyłączony
- **WHEN** plugin jest zainstalowany, ale wyłączony w ustawieniach
- **THEN** żadnego jego pliku nie ma na liście

#### Scenario: CLAUDE.md w pluginie
- **WHEN** folder włączonego pluginu zawiera własny `CLAUDE.md`
- **THEN** tego pliku nie ma na liście

### Requirement: Składniki z claude.ai
Skan SHALL dodać pluginy i skille pobrane z konta claude.ai, ale tylko w wersji wskazanej przez manifest pobierania. Źródłem pluginu jest `plugin:<nazwa>`, a skilla `claude.ai`.

#### Scenario: Dwie wersje pluginu
- **WHEN** obok siebie leżą `raporty` i `raporty~g2`, a manifest podaje generację 2
- **THEN** na liście są tylko pliki z `raporty~g2`

#### Scenario: Nieznany format manifestu
- **WHEN** manifestu nie da się odczytać
- **THEN** pod tabelą jest ostrzeżenie, a reszta listy jest pełna

### Requirement: Błędy odczytu
Pojedynczy nieczytelny plik lub folder MUST NOT przerwać skanu. Skan SHALL wypisać ostrzeżenie ze ścieżką i powodem.

#### Scenario: Zepsuty JSON
- **WHEN** `settings.json` nie jest poprawnym JSON-em
- **THEN** plik jest na liście, pod tabelą jest ostrzeżenie, a komenda kończy się kodem 0
