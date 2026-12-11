# Zbieranie danych do opracowań ppoż. (OZW, operat) – plan budowy

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zlecenie OZW lub operatu od założenia do szkicu e-maila w Gmailu: karta danych, listy wymaganych danych, odczyt dokumentów, kontrole jakości, tabela Excel dla kontrahenta, e-maile (nowe opracowanie i aktualizacja).

**Architecture:** Pakiet Python `zlecenia` (w katalogu `opracowania/`) z poleceniami CLI, które operują na lokalnym katalogu zlecenia w `.work/zlecenia/<slug>/` (wykluczony z Gita). Claude, prowadzony umiejętnością `.claude/skills/zlecenia-ppoz/SKILL.md`, przenosi pliki między Dropboxem / Gmailem a katalogiem lokalnym przez konektory MCP, czyta dokumenty i wywołuje CLI. Skrypty nie łączą się z żadną usługą.

**Tech Stack:** Python 3.13, openpyxl, PyYAML, jsonschema, Jinja2, PyMuPDF (tylko do budowy testowych PDF i liczenia stron), poppler (`pdftotext`, `pdftoppm`), python-docx, pytest.

**Spec:** `docs/superpowers/specs/2026-12-11-opracowania-ppoz-design.md` (pkt 2, 3, 4, 6.2–6.8, 6.11, 6.12 w części e-mail/Excel, 7 etapy 0–2). Etapy 3 (podkłady) i 4 (wersja robocza: Word, obliczenia, standard operatu) – osobne plany.

## Global Constraints

- Program **nie wysyła** e-maili; tworzy wyłącznie szkice w Gmailu.
- Braki: `[DO UZUPEŁNIENIA: co]`, niepewne: `[DO POTWIERDZENIA]`, założenia: `[Z]`. Żadna wartość bez źródła.
- Oznaczenia źródeł dokładnie: `I` inwentaryzacja / wizja lokalna, `P` dokumentacja (w tym wniosek o zezwolenie, poprzednie opracowanie), `B` badanie laboratoryjne, `O` obliczenie własne, `K` informacja Zleceniodawcy, `Z` założenie robocze.
- Stany pozycji dokładnie: `brak`, `otrzymano`, `niepewne`, `do_potwierdzenia`, `sprzeczne`, `nie_dotyczy`, `decyzja`.
- Rozbieżności nigdy nie są rozstrzygane automatycznie – stan `sprzeczne`, obie wartości zapisane.
- Dane klientów nigdy w Gicie: katalog roboczy `.work/` (już w `.gitignore`); dane testowe w repo zanonimizowane.
- Folder zlecenia w Dropboxie: `/<RRRR>/<Kontrahent>/<opracowanie i miesiąc>/` z podfolderami `01 od kontrahenta`, `02 dla kontrahenta`, `03 podkłady`, `04 wersja robocza`, `05 wizja lokalna`.
- Link do przesyłania plików (Dropbox file request) tworzony dopiero po potwierdzeniu użytkownika.
- Teksty dla kontrahenta po polsku, forma „Państwo”, bez żargonu; teksty programu w 1. osobie liczby pojedynczej w czasie teraźniejszym („proszę”, „dziękuję”) – bez form zależnych od rodzaju gramatycznego.
- Przekroczenia wymagań przepisów (kontrole z rozporządzenia 2020) są dla użytkownika, **nie** trafiają do e-maila; do e-maila trafiają braki, niespójności danych kontrahenta i uwagi o jakości dokumentów oznaczone `do_kontrahenta`.
- Pozycje z formą `wizja` i `uzytkownik` nie trafiają do e-maila ani do tabeli Excel.
- Nazwy plików zapisywanych lokalnie i w Dropboxie w normalizacji Unicode NFC.

## Review Focus

1. **Polskie zapisy liczb od kontrahenta** („2,5”, „1 500”, „0,05 Mg”, „500,000”, „1.500”) – przecinek dziesiętny i spacje tysięcy rozumiane poprawnie; zapis dwuznaczny („500,000”, „1.500”) daje wartość ze stanem `niepewne`, nie cichą pomyłkę o rząd 1000. → test w Task 2.
2. **Warianty jednostek** („t”, „ton”, „Mg”, „kg”, „m³”, „m3/godz”, „bar”) – normalizowane i przeliczane przy porównaniu wartości z dwóch źródeł; niezgodny wymiar to błąd, nie porównanie liczb. → test w Task 2.
3. **Zapis kodów odpadów** („150110*”, „15.01.10*”, „15 01 10 *”, „15 01 10*”) – jeden zapis kanoniczny `15 01 10*`; ten sam odpad z dwóch dokumentów to jeden wiersz, nie dwa. → test w Task 3.
4. **Ponowny odczyt tego samego dokumentu** – nie tworzy sprzeczności ani zdublowanych wierszy tabel. → test w Task 4.
5. **Tabela Excel zwrócona po przeróbkach kontrahenta** (dodane wiersze, puste wiersze, zmieniona nazwa arkusza, usunięty arkusz `_mapa`) – dodane wiersze wczytane, puste pominięte, brak `_mapa` → czytelny błąd po polsku, bez częściowego zapisu. → test w Task 6.

---

## Struktura plików

```
opracowania/
  pyproject.toml                 pakiet „zlecenia”, zależności, pytest
  README.md                      jak uruchomić, polecenia CLI
  docs/obieg-plikow.md           wynik Task 1: jak przenosić pliki Dropbox/Gmail ↔ kontener
  docs/wymagania-operat.md       generowane z YAML – do zatwierdzenia przez użytkownika
  docs/wymagania-ozw.md          jw.
  zlecenia/
    __init__.py, __main__.py
    cli.py                       argparse, podpolecenia
    liczby.py                    parse_liczba, jednostki, przeliczanie
    kody.py                      kody odpadów
    karta.py                     karta zlecenia: tworzenie, zapis, wartości, wiersze, decyzje
    wymagania.py                 wczytywanie list, warunki, pochodne, eksport do Markdown
    odczyt.py                    rejestr dokumentów, przygotowanie do odczytu, zastosowanie odczytu
    excel.py                     tabela dla kontrahenta i jej wczytanie
    email.py                     składanie e-maila, rejestr korespondencji
    stan.py                      stan-prac.md
    kontrole/__init__.py         Wynik, uruchom_kontrole
    kontrole/masy.py, odpady2020.py, ozw.py, wspolne.py
    schematy/zlecenie.schema.json, wymagania.schema.json, odczyt.schema.json
    wymagania/operat.yaml, ozw.yaml
    szablony/email.txt.j2, email.html.j2
  tests/
    conftest.py                  fabryki kart, PDF testowy (PyMuPDF)
    test_liczby.py, test_kody.py, test_karta.py, test_wymagania.py, test_odczyt.py,
    test_kontrole_*.py, test_excel.py, test_email.py, test_stan.py, test_cli_e2e.py
    dane/operat_przyklad/odczyt_wniosek.json   zanonimizowany odczyt wniosku
.claude/skills/zlecenia-ppoz/SKILL.md            umiejętność prowadząca
```

Uruchamianie testów zawsze z katalogu `opracowania/`: `python -m pytest -q`.

---

### Task 1: Sprawdzenie obiegu plików (etap 0)

Bez kodu produkcyjnego. Ustala, jak w tej sesji przenosić pliki; wynik jest instrukcją dla Task 9. Task 2–8 nie zależą od wyniku i mogą iść dalej nawet przy niepowodzeniu – ale niepowodzenie kroków 2 lub 3 trzeba zgłosić użytkownikowi od razu.

**Files:**
- Create: `opracowania/docs/obieg-plikow.md`

- [ ] **Step 1: Folder testowy.** `mcp__Dropbox__create_folder` → `/2026/_test programu zleceń`. Oczekiwane: folder utworzony (albo już istnieje).
- [ ] **Step 2: Pobranie z Dropboxa do kontenera.** `mcp__Dropbox__download_link` dla `/2026/CEDO/Operat ppoż/Gęstość obciążenia ogniowego.xlsx`, potem jednorazowo `curl -sS -o <scratchpad>/test.xlsx "<download_url>"` (bez podglądu linku – jest jednorazowy). Sukces: `python3 -c "import openpyxl; openpyxl.load_workbook('<scratchpad>/test.xlsx')"` bez błędu. Przy odmowie proxy zapisz host z linii `[agent-proxy]`.
- [ ] **Step 3: Zapis z kontenera do Dropboxa.** `mcp__Dropbox__put_file` w trybie tworzenia, `destination_path` = `/2026/_test programu zleceń/test.xlsx`, plik lokalny ze Step 2. Ustal i zapisz, jak klient przekazuje bajty (pole `file`). Sukces: `status: "completed"`, zgodny `size`.
- [ ] **Step 4: Załącznik z Gmaila.** `mcp__Gmail__search_threads` z `has:attachment newer_than:30d` (pierwszy wynik), `mcp__Gmail__get_message`, `mcp__Gmail__download_gmail_attachment`. Zapisz, gdzie trafia plik i jak go odczytać.
- [ ] **Step 5: Szkic z załącznikiem.** `mcp__Gmail__create_draft` do adresu użytkownika (z konta Gmail), temat `TEST programu zleceń – do usunięcia`, załącznik przez odwołanie `sha256:<hex>:<ścieżka>` do pliku ze Step 2. Sukces: zwrócone `id`. Następnie `mcp__Gmail__delete_draft` tego szkicu.
- [ ] **Step 6: Zapisz wynik** w `opracowania/docs/obieg-plikow.md`: dla każdej operacji – wywołanie (narzędzie, parametry), wynik, ograniczenia (rozmiar, jednorazowość linku, host). Jeśli Step 2 lub 3 się nie udał: sekcja „Blokady” z nazwą hosta i informacją, że host dodaje użytkownik w ustawieniach środowiska (narzędzia środowiskowe nie przyjmują symboli wieloznacznych `*.dl.dropboxusercontent.com`).
- [ ] **Step 7: Commit**

```bash
git add opracowania/docs/obieg-plikow.md
git commit -m "Zlecenia: wynik sprawdzenia obiegu plików Dropbox/Gmail"
```

---

### Task 2: Pakiet, liczby i jednostki, karta zlecenia

**Files:**
- Create: `opracowania/pyproject.toml`, `opracowania/zlecenia/__init__.py`, `opracowania/zlecenia/liczby.py`, `opracowania/zlecenia/karta.py`, `opracowania/zlecenia/schematy/zlecenie.schema.json`, `opracowania/tests/conftest.py`, `opracowania/tests/test_liczby.py`, `opracowania/tests/test_karta.py`

**Interfaces:**
- Produces (`liczby.py`):
  - `parse_liczba(tekst: str | int | float) -> tuple[float, bool]` – (wartość, dwuznaczna). Raises `ValueError` dla tekstu bez liczby.
  - `normalizuj_jednostke(j: str) -> str` – kanoniczne: `Mg`, `kg`, `m3`, `m2`, `m`, `m3/h`, `m3/s`, `kPa`, `bar`, `Pa`, `g/m3`, `kg/m3`, `MJ/kg`, `MJ/m2`, `C`, `%`.
  - `przelicz(wartosc: float, z: str, na: str) -> float`; `class NiezgodnaJednostka(ValueError)`.
- Produces (`karta.py`):
  - `ZRODLA = ("I","P","B","O","K","Z")`, `STANY = ("brak","otrzymano","niepewne","do_potwierdzenia","sprzeczne","nie_dotyczy","decyzja")`
  - `nowa_karta(*, rodzaj: str, tryb: str, zaklad: str, adres: str, kontrahent: str, kontakty: list[str], folder_dropbox: str, teraz: str) -> dict` – `rodzaj` ∈ {`operat`,`ozw`}, `tryb` ∈ {`nowe`,`aktualizacja`}.
  - `wczytaj(katalog: Path) -> dict`, `zapisz(karta: dict, katalog: Path) -> None` (walidacja schematem przed zapisem; `zlecenie.json`, UTF-8, `indent=2`, `ensure_ascii=False`).
  - `pozycja(karta: dict, id: str) -> dict` – zwraca rekord, tworząc pusty ze stanem `brak`.
  - `ustaw_wartosc(karta, id, wartosc, *, jednostka: str | None, zrodlo: str, dokument: str | None, strona: int | None, pewnosc: str = "wysoka", stan: str | None = None, autor: str = "odczyt", teraz: str) -> str` – zwraca stan wynikowy.
  - `dodaj_wiersz(karta, id, dane: dict, *, klucz: list[str], zrodlo, dokument, strona, pewnosc="wysoka", stan=None, autor="odczyt", teraz) -> str`
  - `decyzja(karta, id, *, wartosc=None, wariant: int | None = None, uzasadnienie: str, teraz: str) -> None`
  - `nie_dotyczy(karta, id, *, uzasadnienie: str, teraz: str) -> None`

Struktura karty (schemat JSON Schema draft 2020-12): `wersja_schematu: 1`; `metryka` {`rodzaj`, `tryb`, `zaklad`, `adres`, `kontrahent`, `kontakty[]`, `folder_dropbox`, `data_zalozenia`, `stan_prawny_wt` (`null` | `WT2026` | `WT2002`), `autor`, `osoba_podpisujaca`, `watek_gmail`, `link_przesylania`, `poprzednie_opracowanie` {`dokument`, `data`} | null}; `dokumenty[]` (Task 4); `pozycje` {id → rekord}; `korespondencja[]` (Task 7). Rekord pozycji: `stan`, `wartosc`, `jednostka`, `zrodlo`, `dokument`, `strona`, `pewnosc`, `warianty[]` (każdy: `wartosc`, `jednostka`, `zrodlo`, `dokument`, `strona`), `potwierdzenia[]` (id dokumentów), `uzasadnienie`, `historia[]` ({`czas`, `autor`, `zmiana`}), a dla tabel `wiersze[]` ({`klucz`: lista wartości kluczowych, `dane`, `zrodlo`, `dokument`, `strona`, `stan`, `warianty[]`}).

Reguły `ustaw_wartosc` (kolejność): `stan` z parametru, jeżeli podany, wygrywa przy pierwszym ustawieniu; brak wcześniejszej wartości → `otrzymano` (`niepewne` gdy `pewnosc == "niska"`); ten sam `dokument` → zastąpienie; inny dokument i wartość równa (liczby: różnica względna ≤ 0,5 % po przeliczeniu jednostek; teksty: po `casefold()` i zwinięciu spacji) → dopisanie do `potwierdzenia`, a stan `do_potwierdzenia` przechodzi w `otrzymano`, gdy nowe źródło ∈ {P, B, K, I} pochodzi z innego dokumentu niż wartość pierwotna; wartość różna → `sprzeczne`, obie w `warianty`; stan `decyzja` nie jest zmieniany przez odczyt (nowa wartość trafia tylko do `warianty` i `historia`). `dodaj_wiersz`: wiersz o tym samym kluczu – te same reguły na poziomie wiersza.

- [ ] **Step 1: Napisz testy liczb**

```python
@pytest.mark.parametrize("tekst,oczek", [
    ("2,5", (2.5, False)), ("1 500", (1500.0, False)), ("1 500,25", (1500.25, False)),
    ("0,05", (0.05, False)), ("12", (12.0, False)), (7, (7.0, False)),
    ("500,000", (500.0, True)), ("1.500", (1.5, True)), ("1.500,5", (1500.5, False)),
])
def test_parse_liczba(tekst, oczek):
    assert parse_liczba(tekst) == oczek

def test_parse_liczba_bez_liczby():
    with pytest.raises(ValueError):
        parse_liczba("brak danych")

@pytest.mark.parametrize("j,k", [("t","Mg"),("ton","Mg"),("Mg","Mg"),("m³","m3"),("m3/godz","m3/h"),("m²","m2"),("°C","C")])
def test_normalizuj_jednostke(j, k):
    assert normalizuj_jednostke(j) == k

def test_przelicz():
    assert przelicz(1500, "kg", "Mg") == 1.5
    assert przelicz(1, "m3/s", "m3/h") == 3600
    assert przelicz(1, "bar", "kPa") == 100
    with pytest.raises(NiezgodnaJednostka):
        przelicz(1, "Mg", "m3")
```

- [ ] **Step 2: Napisz testy karty**

```python
def test_nowa_karta_przechodzi_walidacje(tmp_path): # zapisz + wczytaj = to samo
def test_pierwsza_wartosc_otrzymano():               # stan "otrzymano", zrodlo "P"
def test_pewnosc_niska_daje_niepewne():
def test_ten_sam_dokument_zastepuje():               # stan bez zmian, jedna wartość
def test_rowna_wartosc_w_innych_jednostkach_potwierdza():  # 1500 kg (D01) i 1,5 Mg (D02) → otrzymano, potwierdzenia == ["D02"]
def test_rozna_wartosc_daje_sprzeczne():             # 12 Mg (D01), 15 Mg (D02) → "sprzeczne", len(warianty) == 2
def test_poprzednie_opracowanie_do_potwierdzenia_potem_otrzymano():  # stan="do_potwierdzenia" (D01), ta sama wartość z K (D02) → "otrzymano"
def test_decyzja_nie_jest_nadpisywana_odczytem():
def test_wiersz_o_tym_samym_kluczu_z_innego_dokumentu_sprzeczny():
def test_zapis_odrzuca_nieznany_stan(tmp_path):       # jsonschema.ValidationError
```

Każdy test kończy się asercjami na `stan`, `wartosc`, `warianty`, `potwierdzenia` zgodnie z komentarzem.

- [ ] **Step 3: Uruchom – mają nie przejść.** `cd opracowania && python -m pytest -q tests/test_liczby.py tests/test_karta.py` → FAIL (brak modułów).
- [ ] **Step 4: `pyproject.toml`** (pakiet `zlecenia`, `requires-python = ">=3.13"`, zależności: `openpyxl`, `PyYAML`, `jsonschema`, `Jinja2`, `PyMuPDF`, `python-docx`; dodatkowe `test`: `pytest`), `pip install -e "opracowania[test]"`.
- [ ] **Step 5: Zaimplementuj `liczby.py`, schemat i `karta.py`.** `parse_liczba`: usuń spacje i NBSP; jeżeli występują i `.` i `,` – separatorem dziesiętnym jest ostatni; pojedynczy `,` lub `.` z dokładnie trzema cyframi po nim i bez innych separatorów → wartość dziesiętna + `dwuznaczna=True`. `teraz` zawsze przekazywany z zewnątrz (ISO 8601) – żadnego `datetime.now()` w logice.
- [ ] **Step 6: Uruchom testy** → PASS.
- [ ] **Step 7: Commit** `git add opracowania && git commit -m "Zlecenia: pakiet, liczby i jednostki, karta zlecenia"`

---

### Task 3: Listy wymaganych danych (operat, OZW)

**Files:**
- Create: `opracowania/zlecenia/kody.py`, `opracowania/zlecenia/wymagania.py`, `opracowania/zlecenia/schematy/wymagania.schema.json`, `opracowania/zlecenia/wymagania/operat.yaml`, `opracowania/zlecenia/wymagania/ozw.yaml`, `opracowania/docs/wymagania-operat.md`, `opracowania/docs/wymagania-ozw.md`, `opracowania/tests/test_kody.py`, `opracowania/tests/test_wymagania.py`

**Interfaces:**
- Consumes: `karta.pozycja`.
- Produces:
  - `kody.normalizuj_kod(kod: str) -> str` (kanoniczny `15 01 10*`; `ValueError` dla innego niż 6 cyfr), `kody.czy_niebezpieczny(kod: str) -> bool`.
  - `wymagania.wczytaj_wymagania(rodzaj: str) -> list[dict]` (walidowane schematem, kolejność z pliku).
  - `wymagania.pochodne(karta: dict) -> dict[str, bool | None]` – klucze: `odpady_ciekle_palne`, `odpady_samonagrzewajace`, `odpady_wylacznie_niepalne`, `odpady_w_budynku`, `odpady_poza_budynkiem`, `pyly_palne`, `gazy_lub_ciecze_palne`, `tryb_aktualizacja`. `None`, gdy tabela źródłowa ma stan `brak`.
  - `wymagania.ocen_warunek(gdy: dict | None, karta: dict) -> bool | None` – `gdy` ma postać `{"pochodna": nazwa, "rowne": bool}` albo `{"pozycja": id, "rowne": wartość}` albo `{"wszystkie": [...]}`; `None` = nierozstrzygnięty.
  - `@dataclass PozycjaWymagana: wymaganie: dict; dotyczy: bool | None`
  - `wymagania.pozycje_dla(karta: dict) -> list[PozycjaWymagana]` – bez pozycji z `dotyczy is False` i bez pozycji w stanie `nie_dotyczy`.
  - `wymagania.wymagania_md(rodzaj: str) -> str`.

Pola pozycji wymagań: `id`, `nazwa`, `opis_dla_kontrahenta` (wymagany dla form `dokument`/`excel`/`pytanie`), `typ` (`dokument`|`wartosc`|`tak_nie`|`wybor`|`tabela`), `forma` (`dokument`|`excel`|`pytanie`|`wizja`|`uzytkownik`), `obowiazkowa`, `gdy`, `podstawa`, `jednostka`, `opcje`, `kolumny` (dla tabel: `klucz`, `nazwa`, `typ`, `jednostka`, `opcje`, `dla_kontrahenta`), `klucz` (lista kluczy kolumn identyfikujących wiersz).

Zawartość `operat.yaml` (identyfikatory dokładnie takie; podstawy wg spec pkt 6.4):
- kwalifikacja: `operat.wniosek` (dokument), `operat.rodzaj_zezwolenia` (wybor: zbieranie / przetwarzanie / wytwarzanie z zbieraniem lub przetwarzaniem), `operat.organ_wlasciwy` (wybor: marszałek / RDOŚ / starosta; art. 42 ust. 4b pkt 1), `operat.zzr_zdr` (tak_nie; art. 41a ust. 8 pkt 1);
- odpady: `odpady.wykaz` (tabela; klucz `[kod, miejsce]`; kolumny `kod`, `nazwa`, `postac` stałe/ciekłe, `palne` P/N, `masa_chwilowa` Mg, `masa_roczna` Mg, `miejsce`, `sposob`, `samonagrzewanie` tak/nie), `odpady.masa_laczna_chwilowa`, `odpady.masa_laczna_roczna`, `odpady.masa_max_z_wymiarow`, `odpady.pojemnosc_calkowita` (Mg; art. 43 ust. 1 pkt 4 lit. b–d);
- miejsca: `miejsca.wykaz` (tabela; klucz `[oznaczenie]`; kolumny: `oznaczenie`, `polozenie` budynek/poza_budynkiem, `kondygnacja`, `powierzchnia` m2, `grupa_tworzywa` tak/nie, `ochrona` brak/polstale/stale_samoczynne, `droga_pozarowa_dwustronna`, `szerokosc_strefy` m, `sekcja_max_powierzchnia` m2, `droga_wzdluz_zaladunku`, `dostep_z_dwoch_bokow`, `rozpietosc_sekcji` m, `oddzielenie` sciana/pas, `kontenery_stalowe`, `szerokosc_pasa` m, `sposob` stosy/pryzmy/kontenery/big_bag/inne, `stabilne_skupisko`, `wysokosc_skladowania` m, `odleglosc_od_przekrycia` m, `masa_odpadow` Mg, `objetosc_odpadow` m3, `odleglosc_granica` m, `sciana_od_granicy`, `odleglosc_las` m, `q` MJ/m2) – `dla_kontrahenta` tylko dla: `oznaczenie`, `polozenie`, `kondygnacja`, `powierzchnia`, `sposob`, `wysokosc_skladowania`, `ochrona`; `miejsca.sasiedztwo` (tabela; klucz `[miejsce, obiekt]`; `typ` ZL/IN/PM/strefa_odpadow, `q` MJ/m2, `odleglosc` m; forma `uzytkownik`);
- budynki i teren: `budynki.wykaz` (tabela: nazwa, powierzchnia, wysokość, kondygnacje, konstrukcja, kategoria ZL/PM/IN, strefy pożarowe), `budynki.rzuty` (dokument – „najlepiej DWG lub PDF z programu CAD, nie skan”), `teren.plan_zagospodarowania` (dokument);
- urządzenia i woda: `urzadzenia.ssp` (wybor: brak / jest / jest z monitoringiem do PSP), `urzadzenia.stale_gasnicze` (wybor), `urzadzenia.hydranty_wewnetrzne`, `woda.zrodla` (tabela: rodzaj, wydajność dm3/s, pojemność m3, odległość m), `gasnice.wykaz` (tabela), `dojazd.drogi_pozarowe` (dokument/pytanie);
- ciekłe (`gdy: {pochodna: odpady_ciekle_palne, rowne: true}`, § 20–32): `ciekle.sposob_magazynowania`, `ciekle.rozlewisko`;
- samonagrzewanie (`gdy: odpady_samonagrzewajace`, § 40): `samonagrzewanie.zabezpieczenie`;
- organizacja: `organizacja.ibp` (tak_nie), `organizacja.obsada` (pytanie);
- tylko dla użytkownika: `uzytkownik.stan_prawny_wt`, `uzytkownik.autor`, `uzytkownik.osoba_podpisujaca`, `wizja.zdjecia`, `wizja.najblizsza_jrg`;
- aktualizacja (`gdy: tryb_aktualizacja`): `aktualizacja.zmiany` (pytanie: co zmieniło się od poprzedniego opracowania).

Zawartość `ozw.yaml` (z karty danych wejściowych standardu `ozw-dzpw`): `ozw.substancje` (tabela; klucz `[nazwa]`; nazwa, substancja_palna, postac gaz/ciecz/pyl, ilosc_jednorazowa, ilosc_w_obiegu, jednostka, temperatura_pracy C, temperatura_magazynowania C, pomieszczenie), `ozw.karty_charakterystyki` (dokument), `ozw.badania_pylow` (dokument; `gdy: pyly_palne`; „DGW, Pmax, Kst, MEZ, MTZ obłoku i warstwy, grupa IIIA/B/C – albo informacja, że badań nie ma”), `ozw.opis_procesu` (dokument), `ozw.dtr` (dokument), `ozw.miejsca_emisji` (pytanie: przesypywanie / przelewanie / otwieranie opakowań), `ozw.pomieszczenia` (tabela; klucz `[nazwa]`; dlugosc, szerokosc, wysokosc m, kubatura m3, wentylacja rodzaj, wydajnosc m3/h, praca ciagla/okresowa, detekcja tak/nie), `ozw.procedury` (dokument: sprzątanie, instrukcje stanowiskowe, zezwolenia na prace pożarowo niebezpieczne), `ozw.urzadzenia_ex` (tabela: urzadzenie, pomieszczenie, oznaczenie Ex), `ozw.filtroodpylacze` (`gdy: pyly_palne`), `ozw.ladowanie_baterii` (wybor: brak / kwasowe / Li-Ion), `ozw.rzuty` (dokument), plus `uzytkownik.*`, `wizja.*` i `aktualizacja.zmiany` jak w operacie.

Wzór tonu `opis_dla_kontrahenta`: „Rzut każdej kondygnacji budynku z wymiarami – najlepiej plik DWG albo PDF wygenerowany z programu CAD (nie skan).”; „Karty charakterystyki wszystkich substancji i mieszanin palnych używanych lub magazynowanych w zakładzie (aktualne wydania, z sekcją 9).”

- [ ] **Step 1: Napisz testy**

```python
@pytest.mark.parametrize("w", ["150110*", "15.01.10*", "15 01 10 *", "15 01 10*", " 15-01-10* "])
def test_normalizuj_kod(w):
    assert normalizuj_kod(w) == "15 01 10*"

def test_kod_niebezpieczny():
    assert czy_niebezpieczny("15 01 10*") and not czy_niebezpieczny("15 01 01")

def test_obie_listy_przechodza_schemat():          # wczytaj_wymagania("operat"), ("ozw") bez wyjątku
def test_kazda_pozycja_dla_kontrahenta_ma_opis():   # forma w {dokument, excel, pytanie} → opis niepusty
def test_identyfikatory_unikalne():
def test_ciekle_nierozstrzygniete_gdy_brak_wykazu(): # pozycje_dla → ciekle.* z dotyczy is None
def test_ciekle_pominiete_gdy_brak_odpadow_cieklych(): # wykaz z samymi stałymi → brak ciekle.* w wyniku
def test_ciekle_wymagane_gdy_ciekly_palny():         # wiersz postac="ciekłe", palne="P" → dotyczy is True
def test_aktualizacja_tylko_w_trybie_aktualizacji():
def test_wymagania_md_zawiera_wszystkie_id():
```

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj** `kody.py`, `wymagania.py`, schemat i oba pliki YAML (pełne opisy dla kontrahenta w tonie jak wyżej).
- [ ] **Step 4: Uruchom testy** → PASS.
- [ ] **Step 5: Wygeneruj** `docs/wymagania-operat.md` i `docs/wymagania-ozw.md` funkcją `wymagania_md` (tabela: id, nazwa, forma, warunek, podstawa, opis dla kontrahenta). Te pliki użytkownik zatwierdza przed Task 9.
- [ ] **Step 6: Commit** `git commit -m "Zlecenia: listy wymaganych danych operatu i OZW"`

---

### Task 4: Rejestr dokumentów i odczyt

**Files:**
- Create: `opracowania/zlecenia/odczyt.py`, `opracowania/zlecenia/schematy/odczyt.schema.json`, `opracowania/tests/test_odczyt.py`, `opracowania/tests/dane/operat_przyklad/odczyt_wniosek.json`
- Modify: `opracowania/zlecenia/schematy/zlecenie.schema.json` (sekcja `dokumenty`), `opracowania/tests/conftest.py` (fixtures: `pdf_z_tekstem`, `pdf_bez_tekstu` – PyMuPDF; `karta_operat` – nowa karta operatu w `tmp_path`; `karta_operat_po_wniosku` – po zastosowaniu `odczyt_wniosek.json`)

**Interfaces:**
- Consumes: `karta.ustaw_wartosc`, `karta.dodaj_wiersz`, `kody.normalizuj_kod`, `liczby.parse_liczba`, `wymagania.wczytaj_wymagania`.
- Produces:
  - `RODZAJE_DOKUMENTOW = ("wniosek_o_zezwolenie","wykaz_odpadow","opis_procesu","rzut","plan_zagospodarowania","karta_charakterystyki","dtr","badanie","procedura","poprzednie_opracowanie","odpowiedz_email","tabela_kontrahenta","wizja","inne")`
  - `dodaj_dokument(karta, katalog: Path, plik: Path, *, skad: str, data_otrzymania: str, rodzaj: str | None = None) -> str` – kopiuje do `katalog/pliki/` z nazwą w NFC, zwraca `D01`, `D02`…; ten sam plik (SHA-256) drugi raz → zwraca istniejące id.
  - `przygotuj_do_odczytu(karta, katalog: Path) -> list[dict]` – dla nieprzeczytanych: `odczyt/<id>.txt` (`pdftotext -layout`; DOCX przez python-docx; XLSX – arkusze jako TSV); strony PDF z tekstem < 200 znaków → `odczyt/<id>-<n>.jpg` (`pdftoppm -jpeg -r 150 -scale-to 2200`). Zwraca `[{"dokument","tekst","obrazy":[...]}]`.
  - `zastosuj_odczyt(karta, odczyt: dict, *, teraz: str) -> list[str]` – zwraca id zmienionych pozycji; ustawia `dokumenty[i].przeczytany = true`.
- Format odczytu (schemat): `{"dokument": "D01", "rodzaj": <RODZAJE>, "nazwa_zakladu": str|null, "data_dokumentu": "RRRR-MM-DD"|null, "wartosci": [{"pozycja","wartosc","jednostka","strona","pewnosc":"wysoka|srednia|niska","cytat"}], "wiersze": [{"pozycja","dane":{...},"strona","pewnosc"}], "uwagi_jakosci": [{"opis","do_kontrahenta":bool}]}`.
- Źródło z rodzaju: `badanie` → B; `odpowiedz_email`, `tabela_kontrahenta` → K; `wizja` → I; pozostałe → P. `poprzednie_opracowanie` → P ze stanem `do_potwierdzenia`. Wartości tekstowe liczb przechodzą przez `parse_liczba`; dwuznaczne → `pewnosc="niska"`. Kolumna `kod` przez `normalizuj_kod`.

- [ ] **Step 1: Napisz testy**

```python
def test_dodaj_dokument_nfc(tmp_path):               # nazwa "Wniosek_zezwolenie.pdf" w NFD → plik w pliki/ w NFC
def test_ten_sam_plik_dwa_razy_jedno_id(tmp_path):
def test_przygotuj_pdf_z_tekstem(tmp_path, pdf_z_tekstem):   # .txt zawiera tekst, brak .jpg
def test_przygotuj_skan_daje_obrazy(tmp_path, pdf_bez_tekstu): # co najmniej 1 .jpg, bok ≤ 2200 px
def test_zastosuj_odczyt_wniosku(karta_operat):      # fixture odczyt_wniosek.json → odpady.wykaz 3 wiersze, kody kanoniczne, zrodlo "P"
def test_odczyt_dwa_razy_bez_zmian(karta_operat):     # drugi zastosuj_odczyt: brak "sprzeczne", liczba wierszy bez zmian
def test_ten_sam_odpad_rozny_zapis_kodu_jeden_wiersz(karta_operat):  # "150101" w D01 i "15.01.01" w D02, ta sama masa → 1 wiersz, potwierdzony
def test_poprzednie_opracowanie_do_potwierdzenia(karta_operat):
def test_liczba_dwuznaczna_niepewna(karta_operat):    # "500,000" → stan "niepewne"
def test_odczyt_zly_format_odrzucony(karta_operat):    # jsonschema.ValidationError, karta niezmieniona
```

Fixture `odczyt_wniosek.json` (zanonimizowany, „Zakład Przykładowy sp. z o.o.”): trzy odpady – `15 01 01` (stałe, P, 7 Mg chwilowo, 2000 Mg/rok, MM1), `15 01 02` (stałe, P, 2 Mg, 7000 Mg/rok, MM1), `13 02 05*` (ciekłe, P, 4 Mg, 10 Mg/rok, MM2); `odpady.masa_laczna_chwilowa` = 13 Mg.

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj** `odczyt.py` i schemat.
- [ ] **Step 4: Uruchom testy** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Zlecenia: rejestr dokumentów i zastosowanie odczytu"`

---

### Task 5: Kontrole jakości

**Files:**
- Create: `opracowania/zlecenia/kontrole/__init__.py`, `masy.py`, `odpady2020.py`, `ozw.py`, `wspolne.py`, `opracowania/tests/test_kontrole_masy.py`, `test_kontrole_odpady2020.py`, `test_kontrole_ozw.py`, `test_kontrole_wspolne.py`

**Interfaces:**
- Consumes: karta (Task 2), `liczby.przelicz`.
- Produces:
  - `@dataclass Wynik: regula: str; przepis: str; pozycja: str; stan: str; opis: str; wartosc: float | None = None; limit: float | None = None; dla_kontrahenta: bool = False` – `stan` ∈ {`zgodne`,`przekroczenie`,`niespojnosc`,`brak_danych`,`uwaga`}.
  - `uruchom_kontrole(karta: dict, *, teraz: str) -> list[Wynik]` – wybiera moduły wg `metryka.rodzaj` (operat: masy, odpady2020, wspolne; ozw: ozw, wspolne).
  - `odpady2020.odleglosc_19(q_strefy: float, sasiad_typ: str, q_sasiada: float | None) -> int`

Reguły (dokładnie; `dla_kontrahenta=True` tylko dla M1–M3, O2, W1, W2):
- **M1** suma `masa_chwilowa` wiersza `odpady.wykaz` ≠ `odpady.masa_laczna_chwilowa` (tolerancja 0,001 Mg) → `niespojnosc`; **M2** to samo dla rocznej; **M3** `masa_laczna_chwilowa` > `masa_max_z_wymiarow` → `niespojnosc`; **M4** odpad z `masa_chwilowa` > `masa_roczna` → `uwaga`; **M5** jedna `uwaga` z listą odpadów niebezpiecznych (kody z `*`) – informacja dla użytkownika.
- **§ 5 ust. 3 pkt 1**: łączna masa stałych odpadów palnych ≤ 50 Mg (lub objętość ≤ 200 m3) → `uwaga` „odrębna strefa z odpadami stałymi nie jest wymagana z § 5 ust. 1”.
- **§ 7**: miejsce w budynku, `masa_odpadow` > 50 lub `objetosc_odpadow` > 200, `kondygnacja` ≠ 1 → `przekroczenie`.
- **§ 8**: miejsce poza budynkiem; limit 2000 m2 (`grupa_tworzywa`) albo 4000 m2; powiększenia nie sumują się, bierze się największe dopuszczalne: +1000 m2 (`droga_pozarowa_dwustronna` i `szerokosc_strefy` ≤ 45), +50 % (`ochrona == "polstale"`), +100 % (`ochrona == "stale_samoczynne"`).
- **§ 11**: sekcja ≤ 400 m2; +50 % (`droga_wzdluz_zaladunku` lub `q` ≤ 500 lub `polstale`), +100 % (`stale_samoczynne`); bez sumowania.
- **§ 12**: `rozpietosc_sekcji` ≤ 20 m przy `dostep_z_dwoch_bokow`, inaczej ≤ 10 m.
- **§ 13**: `oddzielenie == "pas"` → `szerokosc_pasa` ≥ 2 m przy `kontenery_stalowe`, inaczej ≥ 5 m.
- **§ 17**: poza budynkiem; limit 4 m (`sposob == "stosy"` lub `grupa_tworzywa`), inaczej 6 m; przy limicie 4 m i `stabilne_skupisko` → 6 m; `stale_samoczynne` → bez limitu (`uwaga` „wysokość ustalana indywidualnie, § 17 ust. 3”).
- **§ 18**: w budynku; `odleglosc_od_przekrycia` > 1 m (h ≤ 3), > 1,5 m (3 < h ≤ 6), > 2 m (h > 6) – nierówność ostra.
- **§ 19 ust. 1** (tabela): wiersze Q strefy ≤ 1000 / ≤ 4000 / > 4000; kolumny ZL, IN, PM lub strefa z odpadami: Q ≤ 1000 / 1000 < Q ≤ 4000 / Q > 4000; wartości: `[[8,8,8,15,20],[15,15,15,15,20],[20,20,20,20,20]]`. Brak `q` strefy → `brak_danych`.
- **§ 19 ust. 4 pkt 1**: `odleglosc_granica` ≥ 4 m, chyba że `sciana_od_granicy` (ust. 5). **§ 19 ust. 6**: `odleglosc_las` ≥ 20 m.
- Brak danej potrzebnej regule → `brak_danych` z nazwą brakującej kolumny (nigdy cichy pominięty wynik).
- **O1** substancja bez źródła parametrów albo pył bez `ozw.badania_pylow` → `uwaga`; **O2** `kubatura` różna od `dlugosc*szerokosc*wysokosc` o > 2 % → `niespojnosc` (dla kontrahenta); **O3** wentylacja mechaniczna bez `wydajnosc` lub bez `praca` → `brak_danych`.
- **W1** różne `nazwa_zakladu` w dokumentach po `casefold()` i zwinięciu spacji → `niespojnosc` (dla kontrahenta), z listą wariantów i dokumentów.
- **W2** karta charakterystyki z `data_dokumentu` starszą niż `PROG_LAT_KARTY = 5` lat od `teraz` → `uwaga` (dla kontrahenta: prośba o aktualne wydanie); próg do potwierdzenia przez użytkownika w Task 9 (stała w `wspolne.py`).

- [ ] **Step 1: Napisz testy** – po jednym teście na każdą regułę z wartością na granicy, np.:

```python
def test_par8_tworzywa_limit_2000():          # 2000 → zgodne; 2001 → przekroczenie, limit == 2000
def test_par8_powiekszenia_nie_sumuja_sie():   # tworzywa, dwustronna droga (szer. 40) i półstałe → limit == 3000
def test_par12_rozpietosc_10_i_20():           # 10 bez dostępu → zgodne; 10.5 → przekroczenie; 20 z dostępem → zgodne
def test_par18_nierownosc_ostra():             # h=3, odległość 1.0 → przekroczenie; 1.01 → zgodne
def test_par19_tabela():                       # odleglosc_19(900,"PM",1500) == 15; odleglosc_19(4500,"ZL",None) == 20; (2000,"strefa_odpadow",500) == 15
def test_par19_brak_q_brak_danych():
def test_M1_suma_mas_niespojnosc():            # wykaz 7+2+4=13, łączna 12 → niespojnosc, dla_kontrahenta
def test_O2_kubatura():
def test_W1_nazwa_zakladu():
def test_W2_stara_karta_charakterystyki():      # data 2020-01-10, teraz 2026-12-11 → uwaga, dla_kontrahenta
def test_brak_kolumny_daje_brak_danych():
```

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj moduły kontroli.** Każdy `Wynik` ma `przepis` w postaci „§ 12 rozp. MSWiA z 19.02.2020 (Dz. U. z 2020 r. poz. 296)” albo „kontrola spójności”.
- [ ] **Step 4: Uruchom testy** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Zlecenia: kontrole mas, wymagań rozporządzenia 2020 i spójności"`

---

### Task 6: Tabela Excel dla kontrahenta

**Files:**
- Create: `opracowania/zlecenia/excel.py`, `opracowania/tests/test_excel.py`
- Modify: `opracowania/tests/conftest.py` (fixture `karta_operat_aktualizacja` – tryb `aktualizacja`, wartości z poprzedniego opracowania w stanie `do_potwierdzenia`)

**Interfaces:**
- Consumes: `wymagania.pozycje_dla`, `karta.dodaj_wiersz`, `karta.ustaw_wartosc`, `odczyt.dodaj_dokument`, `liczby.parse_liczba`, `kody.normalizuj_kod`.
- Produces:
  - `utworz_tabele(karta: dict, katalog: Path, *, teraz: str) -> Path` – plik `katalog/02 dla kontrahenta/<Kontrahent> – dane do <operatu|OZW> v<n>.xlsx` (n kolejne).
  - `wczytaj_tabele(karta: dict, katalog: Path, plik: Path, *, teraz: str) -> list[str]` – rejestruje plik jako dokument `tabela_kontrahenta` i zwraca id zmienionych pozycji.
  - `class BladTabeli(ValueError)`.

Układ: arkusz „Informacje” (krótka instrukcja: co wpisać, jednostki, że można dodawać wiersze); po jednym arkuszu na pozycję `tabela` z `forma == "excel"` (tylko kolumny `dla_kontrahenta`), nazwa arkusza = `nazwa` pozycji (≤ 31 znaków); arkusz „Dane ogólne” dla pozycji `wartosc`/`tak_nie`/`wybor` z `forma == "excel"`; listy wyboru (walidacja danych) z `opcje`; nagłówek z jednostką w nawiasie; wiersze wypełnione tym, co już jest w karcie (stan inny niż `brak`). Ukryty arkusz `_mapa`: kolumny `arkusz`, `kolumna` (litera), `pozycja`, `klucz_kolumny`, `wersja_karty`. Tryb aktualizacji: każda kolumna danych podwojona – „wg opracowania z <data>” (wypełniona wartościami z poprzedniego opracowania, zablokowana) i „stan obecny” (pusta). Wczytanie: arkusze rozpoznawane przez `_mapa` po kolejności i nagłówkach, nie po nazwie; puste wiersze pomijane; w trybie aktualizacji puste „stan obecny” = potwierdzenie wartości „wg opracowania”; wartości ze źródłem `K`.

- [ ] **Step 1: Napisz testy**

```python
def test_tabela_operatu_arkusze(tmp_path, karta_operat):   # arkusze: Informacje, Dane ogólne, wykaz odpadów, miejsca magazynowania; _mapa ukryta
def test_tylko_kolumny_dla_kontrahenta(tmp_path, karta_operat):  # brak kolumny "q" i "odleglosc_las" w arkuszu miejsc
def test_wypelnienie_wstepne(tmp_path, karta_operat):      # po odczycie wniosku 3 wiersze odpadów już w arkuszu
def test_obieg_zwrotny(tmp_path, karta_operat):            # wpisz masę 2,5 i dodaj wiersz → wczytaj: wartości z K, nowy wiersz w karcie
def test_puste_wiersze_pominiete(tmp_path, karta_operat):
def test_zmieniona_nazwa_arkusza_dziala(tmp_path, karta_operat):
def test_brak_mapy_blad_bez_zapisu(tmp_path, karta_operat): # BladTabeli z "Brak arkusza _mapa"; karta == kopia sprzed wywołania
def test_aktualizacja_puste_stan_obecny_potwierdza(tmp_path, karta_operat_aktualizacja):  # do_potwierdzenia → otrzymano
def test_aktualizacja_zmiana_daje_sprzeczne(tmp_path, karta_operat_aktualizacja):
```

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj `excel.py`** (openpyxl; wczytanie najpierw w całości do pamięci i walidacja, zapis do karty dopiero po sukcesie).
- [ ] **Step 4: Uruchom testy** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Zlecenia: tabela Excel dla kontrahenta i jej wczytanie"`

---

### Task 7: E-maile

**Files:**
- Create: `opracowania/zlecenia/email.py`, `opracowania/zlecenia/szablony/email.txt.j2`, `opracowania/zlecenia/szablony/email.html.j2`, `opracowania/tests/test_email.py`
- Modify: `opracowania/zlecenia/schematy/zlecenie.schema.json` (sekcja `korespondencja`)

**Interfaces:**
- Consumes: `wymagania.pozycje_dla`, `kontrole.Wynik`, karta.
- Produces:
  - `zloz_email(karta: dict, kontrole: list[Wynik], *, teraz: str, zalacznik_excel: str | None, termin: str | None = None) -> dict` – `{"temat","tekst","html","punkty":[{"nr","pozycja","rodzaj","przypomnienie"}],"zalaczniki":[...]}`; `rodzaj` ∈ {`brak`,`niespojnosc`,`potwierdzenie`,`jakosc`}.
  - `zapisz_szkic(karta, email: dict, *, draft_id: str, watek: str | None, teraz: str) -> str` – dopisuje do `korespondencja` (`stan: "szkic"`), zwraca id `E01`…
  - `oznacz_wyslany(karta, id_korespondencji: str, *, data: str) -> None`.

Treść (szablony; teksty dokładnie):
- Temat: `{Operat przeciwpożarowy | Ocena zagrożenia wybuchem} – {zaklad} – prośba o dane` (w trybie aktualizacji: `Aktualizacja – …`). Kolejne e-maile idą jako odpowiedź w wątku (temat ustala Gmail).
- Wstęp pierwszy (nowe): „Dzień dobry,\n\nw związku z przygotowaniem {operatu przeciwpożarowego | oceny zagrożenia wybuchem} dla {zaklad} ({adres}) uprzejmie proszę o przekazanie poniższych informacji i dokumentów.”
- Wstęp pierwszy (aktualizacja): „…w związku z aktualizacją {operatu… | oceny…} z {data poprzedniego} dla {zaklad} uprzejmie proszę o informację, co zmieniło się od tego czasu, oraz o potwierdzenie lub poprawienie danych w załączonej tabeli.”
- Wstęp kolejny: „Dzień dobry,\n\ndziękuję za przesłane materiały: {lista nazw dokumentów otrzymanych od ostatniego wysłanego e-maila}. Do przygotowania opracowania potrzebne są jeszcze:”
- Sekcje w kolejności: „Brakujące informacje i dokumenty”, „Niespójności w przekazanych danych” (każda z wartościami i dokumentami obu źródeł), „Do potwierdzenia”, „Uwagi do przesłanych dokumentów”; numeracja ciągła przez wszystkie sekcje; punkt już wysłany wcześniej (w korespondencji ze stanem `wyslany`) i nadal otwarty ma dopisek „(przypomnienie)”.
- Pozycje warunkowe z `dotyczy is None`: „Jeżeli {warunek w słowach} – {opis_dla_kontrahenta}”.
- Termin (gdy podany): „Uprzejmie proszę o przesłanie materiałów do {termin}.” przed zakończeniem.
- Zakończenie: „Dokumenty można przesłać w odpowiedzi na tę wiadomość{ albo przez link: {link_przesylania}}.{ Dane do tabel proszę wpisać w załączonym pliku Excel – można dodawać wiersze.}\n\nZ poważaniem” (podpis dodaje Gmail).
- Pomijane: forma `wizja`/`uzytkownik`; stany `otrzymano`, `nie_dotyczy`, `decyzja`; wyniki kontroli z `dla_kontrahenta == False`.

- [ ] **Step 1: Napisz testy**

```python
def test_pierwszy_email_operatu(karta_operat_po_wniosku):  # brak punktów o kodach odpadów (już są); jest punkt "budynki.rzuty"; brak "wizja.*" i "uzytkownik.*"
def test_niespojnosc_mas_w_emailu(...):                    # M1 → sekcja "Niespójności…" z "7 + 2 + 4 = 13 Mg" i "12 Mg"
def test_przekroczenie_nie_trafia_do_emaila(...):          # § 12 przekroczenie → brak w tekście
def test_przypomnienie(...):                               # punkt z E01 (wyslany) nadal brak → "(przypomnienie)"
def test_szkic_nie_liczy_sie_jako_wyslany(...):             # E01 w stanie "szkic" → bez "(przypomnienie)"
def test_kolejny_email_dziekuje_za_dokumenty(...):          # wymienia dokumenty otrzymane po dacie wysłania E01
def test_aktualizacja_wstep_i_zmiany(...):                  # temat zaczyna się od "Aktualizacja"; punkt "aktualizacja.zmiany"
def test_warunkowe_jezeli(...):                             # bez wykazu odpadów: "Jeżeli magazynowane są ciekłe odpady palne – …"
def test_html_i_tekst_te_same_punkty(...):
```

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj `email.py` i szablony** (Jinja2, `autoescape` dla HTML).
- [ ] **Step 4: Uruchom testy** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Zlecenia: składanie e-maili do kontrahenta"`

---

### Task 8: stan-prac.md, CLI i przebieg od początku do końca

**Files:**
- Create: `opracowania/zlecenia/stan.py`, `opracowania/zlecenia/cli.py`, `opracowania/zlecenia/__main__.py`, `opracowania/tests/test_stan.py`, `opracowania/tests/test_cli_e2e.py`, `opracowania/README.md`

**Interfaces:**
- Consumes: wszystko z Task 2–7.
- Produces:
  - `stan.generuj_stan_prac(karta: dict, kontrole: list[Wynik]) -> str` – sekcje: „Metryka”, „Decyzje użytkownika”, „Przyjęte dane” (z oznaczeniem źródła i dokumentem), „Otwarte: braki”, „Otwarte: sprzeczności”, „Otwarte: do potwierdzenia”, „Do ustalenia przez autora” (formy `wizja`, `uzytkownik`), „Wyniki kontroli” (przekroczenia, brak danych).
  - CLI `python -m zlecenia <polecenie> <katalog> …`; każde polecenie zmieniające kartę zapisuje `zlecenie.json` i odświeża `stan-prac.md`; `--teraz` opcjonalne (domyślnie bieżący czas – jedyne miejsce z `datetime.now()`); wyjście JSON na stdout z `--json`.

| Polecenie | Argumenty | Działanie |
|---|---|---|
| `nowe` | `--rodzaj --tryb --zaklad --adres --kontrahent --kontakt (wielokrotnie) --folder-dropbox` | tworzy katalog i kartę |
| `pozycje` | `[--otwarte]` | pozycje dla zlecenia z id, stanem, opisem, kolumnami – dla Claude przy odczycie |
| `dokument` | `--plik --skad --data [--rodzaj]` | `dodaj_dokument` |
| `przygotuj` | – | `przygotuj_do_odczytu` |
| `odczyt` | `<plik.json>` | `zastosuj_odczyt` |
| `excel` / `excel-wczytaj` | – / `<plik.xlsx>` | Task 6 |
| `ustaw` | `--pozycja --wartosc [--jednostka] --zrodlo [--dokument] [--uzasadnienie]` | wartość od użytkownika |
| `decyzja` | `--pozycja (--wartosc \| --wariant) --uzasadnienie` | `karta.decyzja` |
| `nie-dotyczy` | `--pozycja --uzasadnienie` | `karta.nie_dotyczy` |
| `kontrole` | – | wyniki do `kontrole.json` i na stdout |
| `email` | `[--excel <plik>] [--termin RRRR-MM-DD]` | `email.json` |
| `email-szkic` / `email-wyslany` | `--draft-id [--watek]` / `--id --data` | rejestr korespondencji |
| `stan` | – | `stan-prac.md` |
| `wymagania-md` | `--rodzaj` | Markdown listy |

- [ ] **Step 1: Napisz testy** `test_stan.py` (sekcje obecne; sprzeczność pokazuje obie wartości z dokumentami) i `test_cli_e2e.py`:

```python
def test_przebieg_operatu(tmp_path):
    # nowe → dokument (PDF testowy) → odczyt (fixture) → kontrole → excel → email
    # asercje: zlecenie.json waliduje się; stan-prac.md istnieje; email.json["punkty"] niepuste;
    # plik .xlsx w "02 dla kontrahenta"; kontrole.json zawiera wynik reguły M1
def test_blad_ma_kod_wyjscia_i_komunikat(tmp_path):   # odczyt złego pliku → exit code 2, komunikat po polsku na stderr, karta bez zmian
```

- [ ] **Step 2: Uruchom** → FAIL.
- [ ] **Step 3: Zaimplementuj** `stan.py`, `cli.py`, `__main__.py`, `README.md` (instalacja, polecenia, gdzie są dane, zasada „nic nie jest wysyłane”).
- [ ] **Step 4: Uruchom cały zestaw** `cd opracowania && python -m pytest -q` → wszystkie PASS.
- [ ] **Step 5: Commit** `git commit -m "Zlecenia: stan prac, polecenia CLI, test przebiegu"`

---

### Task 9: Umiejętność prowadząca i próba na prawdziwym zleceniu

Wymaga: zatwierdzonych przez użytkownika `docs/wymagania-operat.md` i `docs/wymagania-ozw.md` oraz działającego obiegu z Task 1.

**Files:**
- Create: `.claude/skills/zlecenia-ppoz/SKILL.md`
- Modify: `opracowania/README.md` (odwołanie do umiejętności)

**Interfaces:**
- Consumes: CLI (Task 8), `opracowania/docs/obieg-plikow.md` (Task 1), standard `ozw-dzpw`.

Treść umiejętności (frontmatter `name: zlecenia-ppoz`, opis: „Prowadzenie zlecenia OZW lub operatu ppoż.: założenie, dokumenty od kontrahenta, kontrole, tabela Excel, szkic e-maila.”). Przebiegi:
- **„nowe zlecenie …”**: ustal rodzaj, tryb, zakład, adres, kontrahenta, kontakty; folder `/<RRRR>/<Kontrahent>/<opracowanie i miesiąc>/` (pokaż ścieżkę i zapytaj); `create_folder` dla folderu i podfolderów 01–05; zapytaj o link do przesyłania plików → po zgodzie `create_file_request` na `01 od kontrahenta`; `nowe`; poproś o dokumenty startowe (operat: wniosek, wykaz kodów z ilościami, opis procesu; aktualizacja: poprzednie opracowanie – znajdź w folderze kontrahenta i potwierdź wydanie); dalej jak „przyszły dokumenty”; zapisz `zlecenie.json` i `stan-prac.md` do Dropboxa.
- **„przyszły dokumenty od …”**: pobierz `zlecenie.json` z Dropboxa; nowe pliki z `01 od kontrahenta` oraz wiadomości od kontaktów i domeny kontrahenta od daty założenia (Gmail) – zapisz załączniki do `01 od kontrahenta` i lokalnie (`dokument`); linki zewnętrzne wypisz użytkownikowi; sprawdź w wątku, czy szkic został wysłany → `email-wyslany`; `przygotuj`; przeczytaj każdy tekst/obraz i zapisz odczyt w formacie `odczyt.schema.json` (tylko id z `pozycje`; każda wartość ze stroną i cytatem; niepewne → `pewnosc: niska`; transkrypcje nagrań zawsze `niska`); `odczyt`; zwrócona tabela → `excel-wczytaj`; `kontrole`; pokaż użytkownikowi sprzeczności i przekroczenia – nie rozstrzygaj; `excel` (gdy są pozycje do tabeli) → `email` → `create_draft` (odbiorcy = kontakty, `includeSignature: true`, odpowiedź w wątku, gdy jest; załącznik Excel) → `email-szkic`; zapisz pliki do Dropboxa.
- **„status …”**: `stan-prac.md` w skrócie: co przyszło, czego brakuje, co sprzeczne, ostatni e-mail.
- **Decyzje użytkownika** („przyjmij…”, „nie dotyczy…”) → `decyzja` / `nie-dotyczy` / `ustaw`.
- Zasady: nigdy `send_message`; dane klientów tylko w `.work/` i Dropboxie; pliki w NFC; oznaczenia źródeł i stany jak w Global Constraints; styl tekstów dla kontrahenta – forma „Państwo”, bez żargonu.

- [ ] **Step 1: Napisz `SKILL.md`** według powyższego, z dokładnymi nazwami poleceń CLI i narzędzi MCP z `obieg-plikow.md`.
- [ ] **Step 2: Próba z użytkownikiem.** Użytkownik wskazuje jedno zakończone zlecenie operatu w Dropboxie (np. `/2026/CEDO/Operat ppoż/`). Przeprowadź „nowe zlecenie” i „przyszły dokumenty” w folderze testowym `/2026/_test programu zleceń/<nazwa>/` (pliki źródłowe tylko czytane), szkic e-maila zaadresowany **do użytkownika**, nie do kontrahenta.
- [ ] **Step 3: Weryfikacja** – przekaż użytkownikowi szkic e-maila, tabelę Excel i `stan-prac.md`; zapisz jego uwagi w `opracowania/docs/proba-1.md` (bez danych klienta: tylko uwagi o działaniu). Kryteria ze spec pkt 8: e-mail do wysłania bez przeróbek merytorycznych; brak pytań o dane, które już przyszły; rozbieżności wyłapane.
- [ ] **Step 4: Commit** `git add .claude/skills/zlecenia-ppoz opracowania && git commit -m "Zlecenia: umiejętność prowadząca i pierwsza próba"`

---

## Poza tym planem (kolejne plany)

- Etap 3 – podkłady graficzne (PDF wektorowy, DXF, skan; warstwy OZW i operatu; warstwa `WSKAZANIA`).
- Etap 4 – wersja robocza: audyt dokumentu bazowego w aktualizacji, standard operatu, baza parametrów z arkuszy `Gęstość*.xlsx`, obliczenia (ΔP, zasięgi, Qd), Word ze wzorca i edycja w miejscu z kartą aktualizacji, sprawdzanie przywołań w API Sejmu.
