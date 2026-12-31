# heeded: projekt

Narzędzie CLI w Pythonie, które skanuje setup Claude Code, wyciąga z niego reguły i zbiera dowody, czy agent ich przestrzega i czy coś dają. Wynikiem jest jeden raport HTML. Diagram całości: [design-diagram.html](design-diagram.html).

## Po co

- Reguły w `CLAUDE.md` i skillach dopisuje się na czuja. Każda jest działająca, ignorowana albo zbędna, a z samego pliku tego nie widać.
- Istniejące narzędzia robią po jednej rzeczy. W przejrzanych nie znalazłem połączenia: pliki setupu, prawdziwa historia sesji i eksperyment w jednym raporcie.
- To także mój test, czy agentic development idzie w parze z nauką.

**Sukces:** ja i 2-3 znajomych. U obcej osoby działa od instalacji do raportu i pokazuje jej coś, czego nie wiedziała.

## Pojęcia

| Termin | Znaczenie |
|---|---|
| Setup | Wszystko, co użytkownik dołożył do harnessu: `CLAUDE.md`, rules, skille, hooki, MCP, ustawienia |
| Okazja | Moment w sesji, w którym reguła miała zastosowanie. To mianownik: 6 naruszeń na 40 okazji |
| Karta sprawdzenia | Plan pomiaru jednej reguły: kiedy ma zastosowanie, co jest naruszeniem, kto ocenia |
| Sędzia | Wywołanie LLM oceniające fragment sesji. Audytowaną regułę dostaje jako dane, nigdy jako swoją instrukcję |
| Znalezisko | Wpis w raporcie: czego dotyczy, jaki jest dowód, co z tym zrobić |
| Runner | Interfejs: dostaje prompt, folder i reguły, zwraca zapis pracy agenta. Osobna implementacja na harness |
| Sytuacja startowa | Stan, od którego agent rusza w eksperymencie |

## Jak to działa

Zasada to **drabina dowodów**: zaczynasz od najtańszego dowodu i idziesz wyżej tylko z tym, czego niższy krok nie rozstrzygnął.

| Krok | Co robi | Model |
|---|---|---|
| Skan | Czyta setup od miejsca uruchomienia: managed, projekt, local, user. Porównuje go z tym, co według historii dotarło do agenta, w tym z tekstami z hooków i pluginów | nie |
| Pliki | Własny linter oraz wbudowane `/skill-doctor` i `/doctor prompt-audit` | tylko `prompt-audit` |
| Karta sprawdzenia | LLM tłumaczy regułę na kartę. Użytkownik ją widzi i może poprawić | raz na regułę |
| Historia | Kod szuka okazji we wszystkich sesjach i ocenia, co umie | nie |
| Sędzia | Ocenia krótkie fragmenty, których kod nie rozstrzygnął | tani |
| Eksperyment | Na żądanie, dla jednej reguły: ten sam start z regułą i bez | tak, z limitem kosztu |

Przykład dla „nie commituj bez prośby”: okazją jest wywołanie `git commit`, naruszeniem brak wcześniejszej prośby, ocenia sędzia. Reguła bez możliwej karty, np. „tłumacz od podstaw”, trafia do raportu jako „niemierzalna”.

## Wersja 1

- [ ] **Etap 1, skan i linter.** Najpierw lista plików setupu z długością i momentem wczytania (`heeded scan`). Potem linter w dwóch zmianach ([decyzje](linter-design.md)): `heeded lint` w terminalu (nieistniejąca ścieżka, nieistniejąca komenda, hook wskazujący na brakujący skrypt), a po nim liczba tokenów na blok instrukcji i powtórzone bloki. Raport HTML powstaje po linterze. Gotowe, gdy raport z mojego setupu pokazuje też teksty wstrzykiwane przez pluginy.
- [ ] **Etap 2, raport z historii.** Okazje, naruszenia, cytaty, kandydaci na hook (łamana i sprawdzalna kodem), nieużywane hooki i serwery MCP. Gotowe, gdy na około 50 ręcznie oznaczonych przypadkach znam zgodność sędziego ze mną.
- [ ] **Etap 3, mały eksperyment** dla jednej reguły. Gotowe, gdy daje werdykt z przedziałem niepewności i mieści się w limicie kosztu.

**Warto spróbować samemu** (podpowiedzi dla mnie; agent nie ma z ich powodu niczego wstrzymywać ani odpytywać):

- wykrywanie okazji i liczenie mianownika, bo to serce produktu,
- oznaczenie 50 przypadków dla sędziego, bo wymaga człowieka,
- statystyka eksperymentu.

## Decyzje

**Rdzeń to pętla: historia wskazuje podejrzane reguły, eksperyment je rozstrzyga.**
- Dlaczego: historia mówi, gdzie warto wydać limit, a eksperyment zamienia podejrzenie w dowód.
- Odrzucone: sam raport (nie wykryje reguły zbędnej), sam eksperyment (drogi i ślepy), sam audyt plików (to już robią inni).

**Runner per harness, pierwszy to `claude -p`.**
- Dlaczego: mierzy program, którego naprawdę używam, na mojej subskrypcji, i ma flagi izolacji. Reszta kodu zna tylko interfejs, więc narzędzie nie jest przywiązane do Claude.
- Odrzucone: ACP od początku. Protokół nie mówi, które pliki instrukcji agent wczyta, a adapter dla Claude domyślnie wczytuje user, project i local. Da się to nadpisać prywatnym polem `_meta.claudeCode.options`, ale dochodzi kolejna warstwa.
- Odrzucone: samo API (mierzyłoby mojego agenta, nie Claude Code) i Agent SDK ([regulamin](https://code.claude.com/docs/en/legal-and-compliance.md) kieruje twórców produktów na klucze API).

**Reguły pochodzą ze skanu, a mierzy je karta sprawdzenia.**
- Dlaczego: LLM pracuje raz na regułę, a całą historię przeszukuje kod.
- Odrzucone: LLM czytający wszystkie sesje (koszt) i samo wyszukiwanie embeddingami (nie gwarantuje wszystkich okazji, więc psuje mianownik).

**Eksperyment jest mały i na żądanie, a sytuacja startowa zostaje otwarta.**
- Domyślnie to scenariusz: małe repo i prompt, dla reguł o stylu może być puste. Najpierw wybrałem powtórkę prawdziwej sesji, ale pomiar kosztu to zmienił.
- Scenariusz liczy się tylko wtedy, gdy bez reguły agent czasem ją łamie. Wynik 20/20 w obu wariantach to „scenariusz za łatwy”, a nie „reguła zbędna”.
- Odrzucone: odtwarzanie repo z commita (tylko 30 z 95 moich sesji ma dziś repo git) i tańszy model (mierzy innego agenta).

**Najwyżej 20 prób na wariant, z przystankami po 5, 10 i 20.**
- Przystanki i ostrzejszy próg ustala się przed startem. Werdykty: „działa”, „szkodzi”, „nierozstrzygnięte”. Wyniki są zapisywane i nie są powtarzane, dopóki nie zmieni się reguła lub scenariusz.
- Odrzucone: 3 próby (3/3 kontra 2/3 nic nie znaczy) i dokładanie prób, aż wyjdzie (produkuje fałszywe alarmy).

**Pozostałe**
- Stack: Python, uv, Pydantic, Typer, Jinja2, SQLite na wyniki, asyncio, pytest. Bez frameworka agentowego i bez DuckDB.
- Co działa wbudowane, to wywołujemy. Cudzego kodu (ctxlint, testbud) nie uruchamiamy, są źródłem pomysłów.
- Narzędzie, które nie zadziała, dostaje w raporcie status „pominięte” i nie wywraca całości.
- Model może dostawać fragmenty sesji bez osobnej zgody przy każdym kroku. Narzędzie mówi o tym raz, a w raporcie maskuje sekrety o znanym wzorze.

## Sprawdzone fakty (23-24.12.2026, Claude Code 2.1.356)

**Izolacja**
- `--setting-sources project` nadal wczytał globalny `~/.claude/CLAUDE.md`, bo folder uruchomienia leżał w katalogu domowym. `--safe-mode` i `--setting-sources ""` były czyste.
- `--bare` nie czyta logowania z subskrypcji, wymaga klucza API.
- Reguła podana przez `--append-system-prompt` działa.

**Historia**
- 95 głównych sesji, z subagentami 187 plików i 408 MB. Wczytanie w czystym Pythonie: 11 s.
- 66 z 95 sesji zapisuje treść wczytanych instrukcji, najwcześniej od 21.09.2026. Raport musi odróżniać „reguły nie było” od „nie wiadomo”.
- Hooki wstrzyknęły tekst 468 razy, głównie przy wiadomościach użytkownika.
- Em dash mimo reguły: 47 z 902 wypowiedzi (5%). Bez reguły: 90 z 218 (41%), ale tylko 5 sesji, więc część różnicy może dawać nowszy model.

**Koszt** (cennikowo; na subskrypcji schodzi z [limitów planu](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan))
- Małe wywołanie: Opus około 0,012 USD i 3 s, Haiku około 0,0003 USD. 40 prób reguły o stylu to około 0,50 USD.
- Rozmowa przy `git commit` ma medianę 246 tys. tokenów. Powtórki takich sesji szacuję na około 20 USD na regułę.
- `--max-budget-usd 0.2` nie zatrzymał trwającego wywołania za 0,54 USD.
- `/skill-doctor` działa przez `claude -p` bez modelu, wynik to tabela tekstowa. Z Git Bash trzeba ustawić `MSYS_NO_PATHCONV=1`, inaczej `/skill-doctor` zamienia się w ścieżkę i trafia do modelu.

**Powtórka sesji**
- Kopia zapisu z nowym ID daje się wznowić przez `--resume`. Zmieniona reguła działa dopiero po usunięciu wpisów `prompt_snapshot`. Sprawdzone tylko na bardzo krótkiej sesji.

## Ryzyka

- **Cicha zła izolacja** daje fałszywy wynik „brak różnicy”. Po każdym uruchomieniu trzeba sprawdzić w zapisie sesji, co agent wczytał.
- **Format historii jest wewnętrzny** i może się zmienić z wersją. Czytnik to osobny moduł z testami na prawdziwych próbkach.
- **Zła karta sprawdzenia** daje pewny siebie, błędny wynik. Dlatego jest widoczna i edytowalna.
- **Mały scenariusz jest łatwiejszy niż życie.** Raport pokazuje obok siebie wynik testu i odsetek z historii.
- **Maskowanie łapie tylko znane wzorce.** Raport ma ostrzeżenie, że zawiera cytaty z sesji.
- **Rozrost projektu.** Wersja 1 kończy się na etapie 3.

## Później, opcjonalnie

- **Codex przez ACP:** drugi Runner i nauka protokołu. Czytnik historii Codexa trzeba napisać osobno.
- **Serwer MCP:** tylko czyta gotowe wyniki, żeby pytać o nie w Claude Code.
- **Pętla poprawek:** agent przepisuje regułę i testuje ją ponownie, z limitem prób i kosztu. Część okazji trzeba odłożyć na końcowe sprawdzenie, żeby reguła nie dopasowała się do testu.
- **Embeddingi i RAG:** szukanie okazji dla reguł rozmytych, oceniane na ręcznie oznaczonych przypadkach.

## Otwarte

- Scenariusz czy powtórka? Przy krótkiej rozmowie (około 50 tys. tokenów) powtórka po 5 prób na wariant kosztowałaby około 0,90 USD, ale takich momentów mam mało. Decyzja, gdy etapy 1 i 2 działają.
- Dlaczego testowy `CLAUDE.md` w folderze tymczasowym nie wczytał się w żadnej próbie? Do wyjaśnienia przed etapem 3, bo badany powinien dostać regułę tą samą drogą co w normalnej pracy.
- Ile procent limitu planu Pro zabiera jeden eksperyment?
