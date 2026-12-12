# Zlecenia – zbieranie danych do opracowań ppoż.

Program prowadzi kartę danych zlecenia (operat przeciwpożarowy, ocena zagrożenia wybuchem): rejestruje
dokumenty od kontrahenta, wpisuje odczytane z nich dane ze źródłem i stroną, wykrywa sprzeczności, sprawdza
dane z przepisami, przygotowuje tabelę Excel dla kontrahenta i treść e-maila o brakujące dane.

**Program niczego nie wysyła.** E-mail powstaje jako treść (`email.json`), z której Claude tworzy w Gmailu
*szkic* – wysyła zawsze użytkownik. Sprzeczności między dokumentami nie są rozstrzygane automatycznie:
rozstrzyga użytkownik poleceniem `decyzja`.

## Instalacja

Python 3.13, `pdftotext` i `pdftoppm` (poppler) do przygotowania PDF.

```bash
cd opracowania
pip install -e ".[test]"
python -m pytest -q
```

## Gdzie są dane

- Katalog zlecenia (roboczy, lokalny): `.work/zlecenia/<zlecenie>/` – katalog `.work/` jest wyłączony z gita.
  Dane klientów nie trafiają do repozytorium; dane testowe w `tests/dane/` są zanonimizowane.
- Dropbox: folder zlecenia z podfolderami `01 od kontrahenta`, `02 dla kontrahenta`, `03 podkłady`,
  `04 wersja robocza`, `05 wizja lokalna`. Ograniczenia zapisu do Dropboxa z sesji: `docs/obieg-plikow.md`.

Zawartość katalogu zlecenia:

| Plik / folder | Co zawiera |
|---|---|
| `zlecenie.json` | karta danych (schemat `zlecenia/schematy/zlecenie.schema.json`) |
| `stan-prac.md` | generowany przy każdej zmianie karty: metryka, decyzje, przyjęte dane, otwarte punkty, wyniki kontroli |
| `pliki/` | kopie zarejestrowanych dokumentów |
| `odczyt/` | tekst dokumentów (`D01.txt`) i obrazy stron bez tekstu (`D01-3.jpg`) do odczytu |
| `kontrole.json` | wyniki ostatnich kontroli |
| `email.json` | ostatnio złożony e-mail (temat, tekst, HTML, punkty, odbiorcy, załączniki, ostrzeżenia dla autora) |
| `02 dla kontrahenta/` | tabele Excel dla kontrahenta, wersjonowane (`v1`, `v2`…) |

Oznaczenia źródeł danych: `I` wizja lokalna, `P` dokumentacja (w tym wniosek i poprzednie opracowanie),
`B` badanie laboratoryjne, `O` obliczenie własne, `K` informacja Zleceniodawcy, `Z` założenie robocze.

## Polecenia

`python -m zlecenia <polecenie> <katalog> [opcje]`. Każde polecenie przyjmuje `--json` (wynik w JSON na stdout)
i `--teraz RRRR-MM-DDTGG:MM:SS` (domyślnie bieżący czas). Błąd: komunikat na stderr, kod wyjścia 2, karta
bez zmian.

| Polecenie | Opcje | Działanie |
|---|---|---|
| `nowe` | `--rodzaj operat\|ozw --tryb nowe\|aktualizacja --zaklad --adres --kontrahent --kontakt (można powtórzyć) --folder-dropbox [--link-przesylania]` | zakłada katalog i kartę (istniejącej nie nadpisuje) |
| `metryka` | `[--link-przesylania] [--watek] [--poprzednie-dokument Dnn] [--poprzednie-data RRRR-MM-DD]` | pokazuje albo zmienia link do przesyłania, wątek Gmail i poprzednie opracowanie (to ostatnie ustawia też odczyt dokumentu rodzaju `poprzednie_opracowanie`) |
| `pozycje` | `[--otwarte]` | pozycje wymagane dla zlecenia: id, stan, opis, kolumny tabel |
| `dokument` | `--plik --skad --data RRRR-MM-DD [--rodzaj]` | rejestruje plik (ten sam plik drugi raz – to samo id) |
| `przygotuj` | – | tekst i obrazy stron nieprzeczytanych dokumentów do `odczyt/` |
| `odczyt` | `<plik.json>` | wpisuje odczyt dokumentu (schemat `zlecenia/schematy/odczyt.schema.json`) |
| `excel` | – | tabela Excel dla kontrahenta |
| `excel-wczytaj` | `<plik.xlsx>` | wczytuje tabelę zwróconą przez kontrahenta (dane ze źródłem `K`) |
| `ustaw` | `--pozycja --wartosc [--jednostka] --zrodlo [--dokument] [--uzasadnienie]` | wartość od użytkownika |
| `ustaw` (tabela) | `--pozycja --wiersz "15 01 01" [--wiersz …] --kolumna --wartosc --zrodlo [--uzasadnienie]` | wpis w kolumnie wierszy; `--wiersz "15 01 01"` obejmuje wszystkie wiersze kodu, `"15 01 01\|–"` tylko wiersz bez miejsca; w kolumnie autora (np. `palne`, `samonagrzewanie`) nadpisuje wartość z dokumentu bez sprzeczności, w kolumnie kontrahenta (np. `masa_chwilowa`) jest zwykłym wkładem i różnica z dokumentem daje sprzeczność; wpisy zostają przy ponownym odczycie |
| `decyzja` | `--pozycja (--wartosc … --zrodlo \| --wariant N) [--wiersz "15 01 01\|MM1"] --uzasadnienie` | rozstrzygnięcie pozycji albo wiersza tabeli; numery wariantów jak w `stan-prac.md` |
| `nie-dotyczy` | `--pozycja [--wiersz "15 01 01\|MM1"] --uzasadnienie` | pozycja albo wiersz tabeli nie dotyczy obiektu |
| `kontrole` | – | kontrole mas, rozporządzenia MSWiA z 19.02.2020 i spójności → `kontrole.json` |
| `email` | `[--excel <plik>] [--termin RRRR-MM-DD]` | treść e-maila do kontrahenta → `email.json`; „Uwaga: …” dla autora (np. nieustalona palność) |
| `email-szkic` | `--draft-id [--watek]` | zapisuje w korespondencji szkic utworzony w Gmailu |
| `email-wyslany` | `--id E01 --data RRRR-MM-DD` | oznacza e-mail jako wysłany (kolejny e-mail dopisze „przypomnienie”) |
| `uwaga-zamknij` | `--dokument D01 --nr 1 --uzasadnienie` | zamyka uwagę do dokumentu (numer jak w `stan-prac.md`, np. D01/1); uwagi do kontrahenta wracają w przypomnieniach, dopóki nie są zamknięte |
| `stan` | – | odświeża `stan-prac.md` |
| `eksport` | – | pakuje kartę do `karta/zlecenie-<RRRRMMDD-HHMMSS>.json.gz.b64` (jedna linia tekstu do zapisu w Dropboxie) |
| `import` | `<plik>` | odtwarza kartę z `.json.gz.b64` albo `.json` (istniejącej nie nadpisuje) |
| `wymagania-md` | `--rodzaj operat\|ozw` | lista wymaganych danych w Markdown (bez katalogu) |

Listy wymaganych danych są w `zlecenia/wymagania/*.yaml`; po zmianie odśwież dokumentację:

```bash
python -m zlecenia wymagania-md --rodzaj operat > docs/wymagania-operat.md
python -m zlecenia wymagania-md --rodzaj ozw > docs/wymagania-ozw.md
```

## Typowy przebieg

```bash
K=.work/zlecenia/przyklad-operat
python -m zlecenia nowe $K --rodzaj operat --tryb nowe --zaklad "…" --adres "…" --kontrahent "…" \
    --kontakt biuro@… --folder-dropbox "/2026/…"
python -m zlecenia dokument $K --plik wniosek.pdf --skad "e-mail 10.12.2026" --data 2026-12-10 \
    --rodzaj wniosek_o_zezwolenie
python -m zlecenia przygotuj $K            # Claude czyta odczyt/D01.txt i obrazy stron
python -m zlecenia pozycje $K --otwarte --json
python -m zlecenia odczyt $K odczyt-D01.json
python -m zlecenia kontrole $K             # sprzeczności i przekroczenia: do decyzji użytkownika
python -m zlecenia excel $K
python -m zlecenia email $K --excel "$K/02 dla kontrahenta/… v1.xlsx" --termin 2026-12-18
# Claude tworzy szkic w Gmailu z email.json, potem:
python -m zlecenia email-szkic $K --draft-id <id szkicu> --watek <id wątku>
```

W odczycie pozycji typu „dokument” (np. `operat.wniosek`) wpisuje się wartość z nazwą pliku – inaczej
pozycja zostaje brakiem i e-mail poprosi o dokument, który już jest.

Pytanie o stan i prośba o dokument to osobne pozycje (np. `instalacje.elektryczna` i
`instalacje.elektryczna_protokol`), żeby częściowa odpowiedź nie zamykała obu. Prośba o dokument zależy od
odpowiedzi (warunek `{pozycja: …, jedna_z: […]}`): po odpowiedzi „brak” znika, przed odpowiedzią ma postać
„Jeżeli …”. Warunek `nieznane: false` przy pochodnej wyłącza pozycję, dopóki fakt nie jest znany (np. pytanie
o urządzenia gaśnicze – dopóki ochrony miejsc nie podała tabela miejsc).

## Prowadzenie zlecenia z Claude

Przebiegi „nowe zlecenie”, „przyszły dokumenty od …”, „status …” i decyzje użytkownika (z Dropboxem i Gmailem)
opisuje umiejętność `.claude/skills/zlecenia-ppoz/SKILL.md`.
