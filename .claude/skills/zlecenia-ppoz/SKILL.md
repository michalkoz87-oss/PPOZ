---
name: zlecenia-ppoz
description: Prowadzenie zlecenia OZW lub operatu ppoż.: założenie, dokumenty od kontrahenta, kontrole, tabela Excel, szkic e-maila.
---

# Zlecenie OZW / operatu ppoż. – zbieranie danych

Prowadzisz kartę danych zlecenia programem `python -m zlecenia` (opis poleceń: `opracowania/README.md`).
Program zbiera dane, sprawdza je i składa treść e-maila; Ty czytasz dokumenty, przenosisz pliki między
Dropboxem, Gmailem i katalogiem roboczym oraz pokazujesz użytkownikowi, co wymaga jego decyzji.

## Zasady

1. **Nigdy nie wysyłaj e-maili.** Tylko `mcp__Gmail__create_draft`; nie używaj `send_message`, `reply`,
   `forward`. Wysyła zawsze użytkownik.
2. **Nie rozstrzygaj sprzeczności ani przekroczeń.** Pokaż je z wartościami i dokumentami; rozstrzyga
   użytkownik (`decyzja`, `nie-dotyczy`, `ustaw`). Nie zmieniaj danych odczytanych z dokumentu „na oko”.
3. **Dane klientów tylko w `.work/zlecenia/<zlecenie>/` i w Dropboxie** – nigdy w repozytorium, w commitach
   ani w plikach testowych. Nazwy plików i ścieżki Dropboxa w NFC.
4. **Źródła danych:** `I` wizja lokalna, `P` dokumentacja (wniosek, poprzednie opracowanie), `B` badanie,
   `O` obliczenie własne, `K` informacja Zleceniodawcy (także odpowiedź w e-mailu bez dokumentu), `Z` założenie
   robocze. Stany pozycji: `brak`, `otrzymano`, `niepewne`, `do_potwierdzenia`, `sprzeczne`, `nie_dotyczy`,
   `decyzja`.
5. **Teksty dla kontrahenta** składa program (forma „Państwo”, bez żargonu). Nie przerabiaj ich merytorycznie;
   poprawki brzmienia – tylko za zgodą użytkownika.
6. **Każdy zapis do Dropboxa** (folder, plik, link do przesyłania) poprzedź listą tego, co powstanie, i zgodą
   użytkownika – jedna zgoda na partię zapisów w danym kroku.
7. Program odpowiada na błąd kodem 2 i komunikatem „Błąd: …” – karta zostaje bez zmian. Popraw przyczynę
   (np. plik odczytu) i powtórz; nie omijaj programu ręczną edycją `zlecenie.json`.

## Przygotowanie sesji

- Jeżeli `python -c "import zlecenia"` się nie udaje: `cd opracowania && pip install -e .`
- Katalog roboczy zlecenia: `K=.work/zlecenia/<RRRR>-<kontrahent>-<operat|ozw>` (bez spacji).
- Sesja jest ulotna: stan zlecenia między sesjami jest w Dropboxie (`karta/`), nie w `.work/`.

## Obieg plików (sprawdzony – `opracowania/docs/obieg-plikow.md`)

| Potrzeba | Narzędzie |
|---|---|
| Lista folderu | `mcp__Dropbox__list_folder` (`path`, `recursive: false`) |
| Pobranie pliku z Dropboxa | `mcp__Dropbox__get_files` (`file_ids: ["id:…"]`, do 10) → kopia w `/mnt/user-data/connector-downloads/<uuid>/…`; nazwę oryginalną podaje wynik. **Nie** `download_link` (proxy blokuje). |
| Utworzenie folderu | `mcp__Dropbox__create_folder` – każdy poziom osobno, rodzic musi istnieć |
| Zapis tekstu (JSON, MD) | `mcp__Dropbox__create_file` – **tylko tworzy**, nie nadpisuje; dlatego karta w wersjach z czasem w nazwie |
| Pliki binarne (xlsx, docx, pdf) | do Dropboxa **nie da się** zapisać z sesji – Excel idzie jako załącznik szkicu; kopię do `02 dla kontrahenta/` robi użytkownik |
| Wiadomości | `mcp__Gmail__search_threads`, `mcp__Gmail__get_thread` (adresy kopiuj tylko z `get_thread`) |
| Załącznik z Gmaila | `mcp__Gmail__download_gmail_attachment` (`messageId`, `filename` albo `attachmentIndex`); limit 12 MB |
| Szkic | `mcp__Gmail__create_draft` – załącznik `{"content": "sha256:<hex>:<ścieżka bezwzględna>", "filename": …, "mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}` |

Karta w Dropboxie: `<folder zlecenia>/karta/zlecenie-<RRRRMMDD-HHMMSS>.json.gz.b64` – po każdym przebiegu
`python -m zlecenia eksport $K` (wynik: ścieżka pliku), potem `create_file` z treścią tego pliku (jedna linia
tekstu) pod tą samą nazwą w `karta/`; aktualna = najnowsza nazwa. `stan-prac.md` nie zapisuj – powstaje z karty.
Na początku przebiegu w nowej sesji: `list_folder` na `karta/`, `get_files` najnowszego `zlecenie-*`, potem
`python -m zlecenia import $K <pobrany plik>` (przyjmuje też starsze `zlecenie-*.json`). Po zapisie sprawdź
kopię: pobierz ją i porównaj z plikiem lokalnym (`cmp`).

**Okno pobierania z Dropboxa:** `get_files` działa tylko w ciągu 30 minut od ostatniej wiadomości użytkownika –
zaczynaj przebieg od pobrania wszystkich potrzebnych plików; po odmowie poproś użytkownika o krótką wiadomość.

## Przebieg: „nowe zlecenie …”

1. Ustal z użytkownikiem: rodzaj (`operat` / `ozw`), tryb (`nowe` / `aktualizacja`), zakład i adres,
   kontrahenta, adresy e-mail osób kontaktowych.
2. Zaproponuj folder `/<RRRR>/<Kontrahent>/<Opracowanie> <miesiąc rzymski> <RRRR>/` (np.
   `/2026/Przykładowy/Operat ppoż XII 2026/`) – pokaż ścieżkę i zapytaj. Po zgodzie: `create_folder` dla
   brakujących poziomów oraz podfolderów `01 od kontrahenta`, `02 dla kontrahenta`, `03 podkłady`,
   `04 wersja robocza`, `05 wizja lokalna`, `karta`.
3. Zapytaj, czy utworzyć link do przesyłania plików. Tylko po zgodzie:
   `mcp__Dropbox__create_file_request` (`title`: „<Zakład> – dokumenty do <operatu|OZW>”, `destination`:
   folder `01 od kontrahenta`, bez terminu). Podaj użytkownikowi `url` i to, że link zamyka się w Dropboxie
   (https://help.dropbox.com/share/create-file-request).
4. `python -m zlecenia nowe $K --rodzaj … --tryb … --zaklad "…" --adres "…" --kontrahent "…"
   --kontakt a@… [--kontakt b@…] --folder-dropbox "<folder>" [--link-przesylania <url>]` – link trafi do
   zakończenia e-maili („albo przez link: …”). Link utworzony później, wątek Gmail albo poprzednie opracowanie
   bez pliku: `python -m zlecenia metryka $K [--link-przesylania …] [--watek …] [--poprzednie-data RRRR-MM-DD]`
   (odczyt dokumentu rodzaju `poprzednie_opracowanie` z `data_dokumentu` ustawia je sam).
5. Poproś o dokumenty startowe – operat: wniosek o zezwolenie, wykaz kodów odpadów z ilościami, opis procesu;
   OZW: karty charakterystyki, opis procesu, rzuty. W trybie aktualizacji znajdź poprzednie opracowanie w
   folderze kontrahenta (`mcp__Dropbox__search` / `list_folder`) i **potwierdź z użytkownikiem wydanie**
   (data, plik) – potem rejestruj je z `--rodzaj poprzednie_opracowanie`.
6. Gdy dokumenty są – przebieg „przyszły dokumenty”. Jeden kompletny pierwszy e-mail po odczytaniu dokumentów
   startowych (bez osobnej rundy pytań).

## Przebieg: „przyszły dokumenty od …”

1. Odtwórz kartę z Dropboxa (`import`, jak wyżej), jeżeli `$K/zlecenie.json` nie istnieje.
2. **Zbierz pliki:**
   - `01 od kontrahenta/`: pliki, których nazw nie ma w `dokumenty` karty → `get_files`.
   - Gmail: `search_threads` z `from:(<kontakt1> OR <kontakt2> OR @<domena kontrahenta>) after:<data założenia>`
     (domena z adresów kontaktów; pomiń domeny publiczne: gmail.com, wp.pl, o2.pl, onet.pl, interia.pl itp.),
     potem `get_thread` każdego wątku. Załączniki → `download_gmail_attachment`. Odpowiedź w treści wiadomości
     (dane bez dokumentu) zapisz jako plik tekstowy `odpowiedz-<RRRR-MM-DD>.txt` i rejestruj z
     `--rodzaj odpowiedz_email` (źródło `K`).
   - Linki zewnętrzne (WeTransfer, Google Drive itp.) wypisz użytkownikowi do ręcznego pobrania.
3. Rejestruj każdy plik: `python -m zlecenia dokument $K --plik <ścieżka> --skad "<e-mail RRRR-MM-DD od …
   | Dropbox 01 od kontrahenta>" --data <data otrzymania> [--rodzaj <rodzaj>]`. Rodzaje: `wniosek_o_zezwolenie`,
   `wykaz_odpadow`, `opis_procesu`, `rzut`, `plan_zagospodarowania`, `karta_charakterystyki`, `dtr`, `badanie`,
   `procedura`, `poprzednie_opracowanie`, `odpowiedz_email`, `tabela_kontrahenta`, `wizja`, `inne`.
   Tabela Excel zwrócona przez kontrahenta (plik z arkuszem `_mapa`) idzie **nie** przez odczyt, tylko
   `python -m zlecenia excel-wczytaj $K <plik.xlsx>` (sam ją rejestruje).
4. **Wysłane szkice:** dla wpisów korespondencji w stanie `szkic` sprawdź `get_thread` wątku
   (`metryka.watek_gmail`): wiadomość od użytkownika z tym tematem = wysłany →
   `python -m zlecenia email-wyslany $K --id E0n --data <RRRR-MM-DD>`.
5. `python -m zlecenia przygotuj $K` – tekst w `$K/odczyt/Dnn.txt`, obrazy stron bez tekstu
   `$K/odczyt/Dnn-<strona>.jpg`; dokument z „uwagą” (np. DWG) obejrzyj albo poproś o PDF.
6. `python -m zlecenia pozycje $K --json` – **wszystkie** pozycje z id, stanem, kolumnami tabel i warunkami
   (odczyt wpisuje także pozycje już otrzymane; `--otwarte` służy tylko do przeglądu braków).
7. **Odczyt każdego dokumentu** – przeczytaj cały tekst i obrazy (Read), zapisz `$K/odczyt/Dnn.json` wg
   `opracowania/zlecenia/schematy/odczyt.schema.json` i wykonaj `python -m zlecenia odczyt $K $K/odczyt/Dnn.json`:
   - tylko id z listy `pozycje` (także pozycje już otrzymane – drugi dokument potwierdza albo daje sprzeczność);
   - każda wartość ze `strona` i `cytat` (dosłowny fragment); liczby tak jak w dokumencie („2 000”, „1,5”),
     z jednostką z dokumentu – program przeliczy;
   - wiersze tabel w `wiersze` z kluczami kolumn z `pozycje`; pierwsza kolumna klucza obowiązkowa (np. `kod`
     w `odpady.wykaz`), pozostałe tylko gdy dokument je podaje (wykaz bez miejsc → `miejsce: null`, program
     dopasuje wiersz albo oznaczy go jako niepewny); kod odpadu tak, jak zapisany;
   - **pozycja typu `dokument`** (np. `budynki.rzuty`): rodzaj dokumentu z kroku 3 zalicza swoją pozycję sam
     (wniosek → `operat.wniosek`, rzut → `budynki.rzuty`/`ozw.rzuty`, plan → `teren.plan_zagospodarowania`,
     karta charakterystyki, opis procesu, DTR, procedura w OZW); gdy plik innego rodzaju (np. `inne`) jest takim
     dokumentem – wpis w `wartosci` z `wartosc` = nazwa pliku, `strona` 1. Kilka plików to nie sprzeczność.
     Tak samo protokoły i kopie, o które e-mail prosi osobnym punktem (np. `instalacje.elektryczna_protokol`,
     `urzadzenia.ssp_protokol`, `woda.protokol_hydrantow`, `organizacja.ibp_kopia`, plan z zaznaczonym
     wyłącznikiem → `instalacje.wylacznik_pradu_miejsce`); odpowiedź na pytanie o stan (np. „instalacja
     sprawna”) nie zalicza prośby o protokół;
   - ponowny odczyt tego samego dokumentu (poprawiony JSON) zastępuje poprzedni – nie trzeba nic usuwać;
     wpisy użytkownika w wierszach zostają; gdy poprawiony odczyt nie ma już wiersza z wpisem, program usuwa
     wiersz i wypisuje „Uwaga: …” – pokaż ją użytkownikowi;
   - niepewny odczyt (nieczytelny skan, wartość wywnioskowana) → `pewnosc: "niska"`; transkrypcje nagrań
     zawsze `niska`;
   - `nazwa_zakladu` i `data_dokumentu` (karty charakterystyki – data wydania); `uwagi_jakosci` (brak podpisu,
     nieczytelne strony, skan zamiast PDF z CAD; `do_kontrahenta: true`, gdy kontrahent może to poprawić);
   - nie wpisuj niczego, czego dokument nie mówi;
   - **źródło przy wartości:** gdy w dokumencie są dane z różnych źródeł (np. wydruk korespondencji: ustalenia
     autora i odpowiedzi kontrahenta), dodaj do wartości albo wiersza `"zrodlo"` (`O`, `K`, `Z` …) – inaczej
     źródło wynika z rodzaju dokumentu;
   - **dwie części jednego dokumentu z różnymi oznaczeniami miejsc** (np. zakładka z wykazem miejsc i zakładka
     z masami, w której te same odpady mają inne oznaczenia): wiersze twórz z części zgodnej z wykazem miejsc
     i planem; masy z drugiej części wpisz po samym kodzie (`miejsce: null`) tylko dla kodów, które w części
     zgodnej występują raz – program dopasuje jedyny wiersz; kodu z kilku miejsc nie przypisuj. Rozbieżność
     opisz w `uwagi_jakosci` (`do_kontrahenta: true`): które odpady, jakie oznaczenia w obu częściach,
     „do czasu Państwa odpowiedzi przyjmuję miejsca z …”. Reguła zatwierdzona przez użytkownika (2026-12-12).
     Oznaczenie spoza wykazu miejsc pokaże też kontrola M6;
   - **odpowiedź z nazwami budynków zamiast oznaczeń miejsc** (np. „magazyn olejów” zamiast MMO2): przypisz
     wiersz miejsca tylko, gdy wynika to z kodów odpadów albo wcześniejszej korespondencji, z `pewnosc: "niska"`
     i uwagą (`do_kontrahenta: false`), skąd przypisanie;
   - XLSX: wartość komórki scalonej jest w każdym wierszu zakresu z dopiskiem „[scalona z B2]”.
   - **odpowiedź na uwagę do dokumentu** (np. kontrahent potwierdził miejsca albo przesłał pełny plan): pokaż
     użytkownikowi, której uwagi dotyczy (numer z `stan-prac.md`, np. D01/1); po jego zgodzie
     `python -m zlecenia uwaga-zamknij $K --dokument D01 --nr 1 --uzasadnienie "…"` – uwagi niezamknięte
     wracają w kolejnym e-mailu jako przypomnienie.
8. `python -m zlecenia kontrole $K`, potem przeczytaj `$K/stan-prac.md`. **Pokaż użytkownikowi** sprzeczności
   (z numerami wariantów), przekroczenia, braki danych do kontroli – i czekaj na jego decyzje; nie rozstrzygaj.
   Operat: jeżeli wszystkie odpady są niepalne (kolumna „palne” = N we wszystkich wierszach), zwróć uwagę, że
   wg art. 41a ust. 8 pkt 2 ustawy o odpadach operat może nie być wymagany – decyzja użytkownika.
   Puste kolumny „palne” i „samonagrzewanie” wykazu odpadów: przypomnij, że ustala je użytkownik (polecenie
   niżej, „Decyzje użytkownika”); nie wpisuj ich sam, także gdy dokument kontrahenta je podaje – wtedy pokaż
   jego wartości jako propozycję.
9. `python -m zlecenia excel $K --json`, gdy są otwarte pozycje w formie tabeli Excel (wynik: ścieżka pliku).
10. `python -m zlecenia email $K [--excel "<plik>"] [--termin RRRR-MM-DD] --json` → `$K/email.json`
    (`temat`, `tekst`, `html`, `do`, `watek`, `zalaczniki`, `ostrzezenia`). Pokaż użytkownikowi temat i treść.
    Ostrzeżenia („Uwaga: …”, np. palność albo samonagrzewanie nieustalone w żadnym wierszu wykazu odpadów)
    pokaż przed szkicem: użytkownik ustala te kolumny albo świadomie zostawia punkty „Jeżeli …”.
11. Szkic: `mcp__Gmail__create_draft` z `to` = `do`, `subject` = `temat`, `body` = `tekst`, `htmlBody` = `html`,
    `includeSignature: true`, załącznik Excel (sha256 pliku: `sha256sum`), a gdy jest wątek – `replyToMessageId`
    = id ostatniej wiadomości wątku (z `get_thread`). Potem
    `python -m zlecenia email-szkic $K --draft-id <id> --watek <threadId>`.
12. Zapisz do Dropboxa (po zgodzie): `eksport` i nowy `karta/zlecenie-….json.gz.b64` (jak wyżej). Przypomnij,
    że tabelę Excel do `02 dla kontrahenta/` trzeba skopiować ręcznie (jest w szkicu jako załącznik).
13. Podsumuj: co przyszło, co odczytano, co jest sprzeczne lub przekroczone, link do szkicu (`viewUrl`).

## Przebieg: „status …”

Odtwórz kartę (jeżeli trzeba), `python -m zlecenia stan $K` i streść `stan-prac.md`: co przyszło (dokumenty),
czego brakuje, co sprzeczne / do potwierdzenia, wyniki kontroli, ostatni e-mail (stan, data).

## Decyzje użytkownika

- „przyjmij wartość z wykazu” / „przyjmij 15 Mg” →
  `python -m zlecenia decyzja $K --pozycja <id> (--wariant N | --wartosc "…" [--jednostka …] --zrodlo …) --uzasadnienie "…"`
- sprzeczny wiersz tabeli → `decyzja … --pozycja odpady.wykaz --wiersz "15 01 01|MM1" --wariant N --uzasadnienie "…"`
- „nie dotyczy …” → `python -m zlecenia nie-dotyczy $K --pozycja <id> [--wiersz "15 01 01|MM1"] --uzasadnienie "…"`
  (z `--wiersz` wyłącza jeden wiersz tabeli, np. kod odpadu już nieprzyjmowany albo wiersz z niejednoznacznym
  miejscem; brakującą część klucza zapisuje się jako `–`, np. `"17 01 01|–"`)
- informacja od użytkownika (telefon, wizja, założenie) →
  `python -m zlecenia ustaw $K --pozycja <id> --wartosc "…" [--jednostka …] --zrodlo K|I|Z|O --uzasadnienie "…"`
- stan prawny WT, autor, osoba podpisująca – pozycje `uzytkownik.*` przez `ustaw` (`--zrodlo Z`).
- **palność i samonagrzewanie odpadów ustala autor** (kontrahent nie jest o nie pytany) – po ustaleniu:
  `python -m zlecenia ustaw $K --pozycja odpady.wykaz --wiersz "15 01 01" [--wiersz "15 01 02" …]
  --kolumna palne --wartosc P|N --zrodlo O --uzasadnienie "…"` (tak samo `--kolumna samonagrzewanie --wartosc
  tak|nie`); `--wiersz` z samym kodem obejmuje wszystkie miejsca tego kodu, `"<kod>|–"` – tylko wiersz bez
  miejsca. Tak samo inne kolumny autora (np. `miejsca.wykaz` – `woda_par41`). Wpis w kolumnie autora zastępuje
  wartości z dokumentów bez sprzeczności.
- **kolumny kontrahenta** (np. masa, miejsce, sposób) przez `ustaw … --wiersz … --kolumna …` – tylko informacja
  od użytkownika (telefon, wizja): wpis jest zwykłym wkładem; inna wartość w dokumencie (także późniejszym)
  daje sprzeczność do rozstrzygnięcia `decyzja … --wiersz … --wariant N`.
- wiersz „klucz niejednoznaczny” (dane bez miejsca pasujące do kilku wierszy; kontrahent nie jest o niego
  pytany, nie trafia do tabeli Excel ani do kontroli): gdy użytkownik wskaże miejsce – `ustaw … --wiersz
  "<kod>|<miejsce>" --kolumna masa_chwilowa --wartosc "…" --zrodlo …`, potem `nie-dotyczy … --wiersz "<kod>|–"`.

Numery wariantów i id pozycji są w `stan-prac.md` (sekcja „Otwarte: sprzeczności”). Po decyzjach zapisz nową
wersję karty do Dropboxa.
