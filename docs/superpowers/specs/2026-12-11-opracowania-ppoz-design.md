# Program do zbierania danych i przygotowywania opracowań ppoż. – projekt

Data: 11.12.2026
Status: projekt do akceptacji
Katalog kodu: `opracowania/` w repozytorium PPOZ (obok aplikacji egzaminacyjnej, niezależny od niej)

## 1. Cel i powód

Użytkownik – rzeczoznawca ds. zabezpieczeń przeciwpożarowych – sporządza OZW, DZPW, IBP, operaty
przeciwpożarowe, ekspertyzy techniczne i scenariusze pożarowe. Najwięcej czasu zabierają mu:

1. **zebranie danych dobrej jakości** od kontrahenta (dokumenty przychodzą niekompletne, niespójne,
   w różnych formatach, trzeba je wielokrotnie dopytywać);
2. **przygotowanie podkładów graficznych** (rzuty i plany sytuacyjne z projektu do dalszego rysowania).

Program ma odciążyć go w obu miejscach i na końcu złożyć **wersję roboczą** opracowania (część opisowa
i graficzna) do jego akceptacji. Użytkownik pozostaje autorem: sprawdza, poprawia, podpisuje.

## 2. Jak wygląda praca z programem

Program działa w rozmowie z Claude (Claude Code, sesja na repozytorium PPOZ). Stałą logikę wykonują
skrypty Python z testami, a Claude czyta dokumenty, ocenia je i pisze teksty według standardów
użytkownika.

```
„nowe zlecenie: operat, Firma X, ul. …, kontakt jan@firmax.pl”
   → folder zlecenia w Dropboxie, link do przesyłania plików, karta danych,
     tabela Excel dla kontrahenta, szkic e-maila w Gmailu (nie wysłany)

„przyszły dokumenty od Firmy X”
   → odczyt nowych plików (Dropbox + załączniki z wątku w Gmailu), uzupełnienie karty ze źródłami,
     kontrole jakości, lista rozbieżności, kolejny szkic e-maila tylko z otwartymi punktami

„status zleceń” / „status Firmy X”
   → co przyszło, czego brakuje, co sprzeczne, kiedy poszedł ostatni e-mail

„przygotuj wersję roboczą”
   → dokument Word, rysunki DXF + PDF z warstwami, obliczenia, lista założeń [Z]
     i braków [DO UZUPEŁNIENIA]
```

Użytkownik może w każdej chwili poprawić wartość w karcie („Qd przyjmij z mojego obliczenia”,
„strefa 2 w promieniu 1 m”) – decyzja trafia do karty i obowiązuje dalej.

## 3. Cele, nie-cele, anty-cele

**Cele**

- Dla każdego rodzaju opracowania znana lista wymaganych danych, ze stanem każdej pozycji.
- Szkice e-maili do kontrahenta: pierwszy (pełna lista potrzeb) i kolejne (tylko otwarte punkty,
  z potwierdzeniem tego, co przyszło), gotowe do wysłania po przejrzeniu.
- Kontrola jakości danych, nie tylko ich obecności: rozbieżności między dokumentami, braki wewnątrz
  dokumentu, niewłaściwe jednostki, wartości nieprawdopodobne.
- Podkład graficzny z PDF / DWG / skanu, oczyszczony i w skali, z warstwami właściwymi dla
  opracowania; wyjście DXF (GstarCAD) i PDF z warstwami.
- Wersja robocza części opisowej w Word, w układzie i stylu wzorca użytkownika.

**Pierwsza wersja obejmuje: OZW i operat przeciwpożarowy** (najczęstsze zlecenia), **w obu trybach:
nowe opracowanie i aktualizacja istniejącego** (aktualizacji jest dużo – pkt 6.12). DZPW, IBP,
ekspertyza i scenariusz pożarowy – później, na tym samym szkielecie.

**Nie-cele (na teraz)**

- Wysyłanie e-maili przez program. Program tworzy wyłącznie szkice; wysyła użytkownik.
- Osobna aplikacja z własnym interfejsem; panel stanu zleceń (może dojść później – dane będą w plikach).
- Automatyczna wektoryzacja skanów.
- Podpisywanie, składanie wniosków do PSP.

**Anty-cele (porażka, nawet jeśli „działa”)**

- Program wpisuje wiarygodnie brzmiącą wartość tam, gdzie danych nie ma. Brak = `[DO UZUPEŁNIENIA: co]`,
  niepewne = `[DO POTWIERDZENIA]`, założenie = `[Z]` (żółte podświetlenie w Word).
- Wartość bez źródła. Każda dana ma oznaczenie `[I]` / `[P]` / `[B]` / `[O]` / `[K]` / `[Z]` i wskazanie
  dokumentu (plik, strona).
- Program sam rozstrzyga rozbieżność między dokumentami. Rozbieżność trafia na listę i czeka na decyzję.
- Wzorzec użytkownika (wcześniejsze opracowanie) staje się źródłem parametrów bieżącego obiektu.
  Wzorzec to wyłącznie układ i styl. (Wyjątek: w aktualizacji poprzednie wydanie opracowania dla tego
  samego obiektu jest źródłem danych do potwierdzenia – pkt 6.12.)
- E-mail, którego kontrahent bez wiedzy ppoż. nie zrozumie, albo który pyta o coś, co już przysłał.
- Dane klientów w repozytorium Git.

## 4. Ograniczenia

- **Standardy pracy użytkownika obowiązują**: `ozw-dzpw` (OZW/DZPW), `ibp`, `ekspertyza-ppoz`
  (wtyczki zsynchronizowane z organizacji). Program ich nie powiela – lista danych, zasady oznaczania,
  styl zdań i kontrola końcowa pochodzą z nich. Dla operatu standardu nie ma – powstaje w ramach
  tego projektu (pkt 6.10).
- **Prywatność**: dokumenty i dane kontrahentów są wyłącznie w Dropboxie użytkownika i chwilowo
  w kontenerze sesji (katalog roboczy wykluczony w `.gitignore`). Do repozytorium trafia tylko kod,
  listy wymagań, szablony bez danych klientów i dane testowe zanonimizowane.
- **Kontener jest ulotny**: stan zlecenia musi żyć w Dropboxie (karta danych zapisywana po każdej
  zmianie), nie w kontenerze.
- **Sieć**: dozwolone m.in. `api.sejm.gov.pl`, `isap.sejm.gov.pl`, PyPI. Pobieranie plików z Dropboxa
  idzie przez jednorazowe linki `*.dl.dropboxusercontent.com` – na liście dozwolonych są tylko dwie
  konkretne subdomeny, więc obieg plików trzeba sprawdzić na starcie (pkt 7, etap 0).
- **Narzędzia w kontenerze**: Python 3.13, python-docx, openpyxl, PyYAML, Pillow, LibreOffice
  (`soffice`, render Word → PDF), poppler (`pdftoppm`, `pdftotext`). Do doinstalowania: PyMuPDF,
  ezdxf, opencv-python-headless. LibreDWG nie jest dostępny w apt.
- **Warunki techniczne**: WT 2002 utraciły moc 21.09.2026; od 1.12.2026 obowiązuje rozporządzenie
  Ministra Finansów i Gospodarki z dnia 20 listopada 2026 r. (Dz. U. z 2026 r. poz. 1579, „WT 2026”).
  Przepisy przejściowe § 393–394: dla zamierzeń z wnioskiem, pozwoleniem, zgłoszeniem lub legalizacją
  sprzed 1.12.2026 stosuje się WT 2002 w brzmieniu z 20.09.2026. Numeracja paragrafów działu VI
  WT 2026 jest inna niż w WT 2002 – repozytorium ma konkordancję (`content/reference/WT_konkordancja_*.md`).
  Karta zlecenia ma pole „stan prawny WT” (WT 2026 / WT 2002 wg przepisów przejściowych); program
  podpowiada wartość, decyduje użytkownik; kontrole i przywołania w dokumencie stosują wybrany stan.
- **Przywołania przepisów** sprawdzane w API Sejmu (ELI) przy każdej wersji roboczej; repozytorium
  ma już rejestr aktów i narzędzie (`content/acts_eli.json`, `tools/fetch_acts.py`) do ponownego użycia.

## 5. Warianty

| Wariant | Opis | Za | Przeciw |
|---|---|---|---|
| **A. Program z Claude** *(wybrany)* | skrypty Python (karta, wymagania, kontrole, grafika, Word, Excel) + umiejętność prowadząca Claude przez zlecenie; Gmail i Dropbox przez podłączone konektory | korzysta z istniejących standardów i konektorów; najszybsza pierwsza użyteczna wersja; Claude dobrze czyta nieuporządkowane PDF-y i skany, a to jest główny problem użytkownika | brak osobnego okna z listą zleceń; część wyników zależy od modelu – dlatego wszystko, co regułowe, robią skrypty |
| B. Osobna aplikacja | własny interfejs, formularze, OAuth do Gmaila i Dropboxa, AI przez klucz API | mógłby jej używać pracownik bez Claude | tygodnie pracy nad interfejsem zanim cokolwiek pomoże; czytanie dokumentów i tak wymaga AI |
| C. A + panel stanu | wariant A z generowaną stroną stanu zleceń | widok wszystkich zleceń naraz | panel da się dołożyć do A w każdej chwili – nie na start |

Użytkownik wybrał wariant A.

## 6. Rozwiązanie

### 6.1 Podział odpowiedzialności

| Element | Kto | Dlaczego |
|---|---|---|
| Lista wymaganych danych dla rodzaju opracowania | plik danych w repo | stała, przeglądalna, testowalna |
| Karta danych zlecenia, stany pozycji, historia | skrypt | musi być powtarzalna i odporna na pomyłki modelu |
| Odczyt dokumentów, ekstrakcja wartości ze źródłem | Claude | dokumenty są nieuporządkowane |
| Kontrole jakości (sumy, jednostki, zakresy, spójność) | skrypt | regułowe |
| Ocena merytoryczna, pytania do kontrahenta, teksty | Claude wg standardów | wymaga rozumienia |
| Treść e-maila (lista punktów) | skrypt składa z karty; Claude redaguje wstęp i ton | punkty muszą odpowiadać karcie 1:1 |
| Tabela Excel dla kontrahenta i jej wczytanie | skrypt | struktura stała |
| Obliczenia (ΔP, Qd, wentylacja, masy) | skrypt z tabelą do załącznika | zgodnie ze standardem OZW |
| Podkład graficzny i warstwy | skrypt; Claude pomaga rozpoznać warstwy i skalę | geometria musi być dokładna |
| Dokument Word | skrypt budujący ze wzorca + teksty Claude | style i numeracja wzorca |

### 6.2 Zlecenie i jego przechowywanie

Folder zlecenia w Dropboxie zgodnie z dotychczasowym układem użytkownika `/<RRRR>/<Kontrahent>/<opracowanie>/`
(np. `/2026/Kelvion/operat Sikorskiego IX 2026/`; dokładny wzór nazwy w konfiguracji). Gdy folder
kontrahenta już istnieje, program pracuje w nim i szuka tam poprzednich opracowań (tryb aktualizacji).

```
/<RRRR>/<Kontrahent>/<opracowanie i miesiąc>/
   zlecenie.json              karta danych – jedyne źródło prawdy
   stan-prac.md               generowany: decyzje, parametry, otwarte punkty (format ze standardów)
   01 od kontrahenta/         pliki przesłane linkiem lub zapisane z załączników
   02 dla kontrahenta/        wysłane tabele Excel (wersjonowane)
   03 podkłady/               podkłady oczyszczone (DXF, PDF)
   04 wersja robocza/         Word, PDF podglądu, rysunki DXF/PDF, obliczenia
   05 wizja lokalna/          zdjęcia, notatki, transkrypcje
```

Przy zakładaniu zlecenia program tworzy w Dropboxie link do przesyłania plików (file request) na
`01 od kontrahenta/` – po potwierdzeniu użytkownika, zgodnie z zasadami konektora.

### 6.3 Karta danych (`zlecenie.json`)

- **Metryka**: rodzaj opracowania, tryb (nowe / aktualizacja / rozszerzenie), zakład i adres (pisownia
  z dokumentów klienta), kontrahent i osoba kontaktowa (e-mail), autor, osoba podpisująca, daty,
  identyfikator wątku Gmail, link do przesyłania plików.
- **Rejestr dokumentów**: każdy otrzymany plik – nazwa, skąd (Dropbox / e-mail z datą), rodzaj
  (rzut, karta charakterystyki, DTR, wniosek o zezwolenie…), data odczytu, uwagi o jakości.
- **Oznaczenia źródeł**: `[I]` inwentaryzacja / wizja lokalna, `[P]` dokumentacja (projekt, DTR, karta
  charakterystyki, wniosek o zezwolenie, poprzednie opracowanie), `[B]` badanie laboratoryjne, `[O]`
  obliczenie własne, **`[K]` informacja Zleceniodawcy** (tabela Excel, odpowiedź e-mailem – bez
  dokumentu; w tekście: „Wg informacji uzyskanych od Zleceniodawcy…”), `[Z]` założenie robocze.
  `[K]` trzeba dopisać do standardów `ozw-dzpw`, `ibp`, `ekspertyza-ppoz` (propozycja zmiany dla użytkownika).
- **Pozycje danych**: identyfikator z listy wymagań, wartość, jednostka, źródło (`I/P/B/O/K/Z`),
  dokument i strona, stan, historia zmian (kto/co/kiedy – „odczyt”, „kontrahent”, „decyzja użytkownika”).
  Pozycje mogą być wielokrotne (np. lista substancji, lista miejsc magazynowania odpadów, lista pomieszczeń).
- **Stany pozycji**: `brak`, `otrzymano`, `niepewne`, `do_potwierdzenia`, `sprzeczne` (dwa źródła,
  różne wartości – obie zapisane), `nie_dotyczy` (z uzasadnieniem), `decyzja` (rozstrzygnięte przez
  użytkownika).
- **Komunikacja**: lista wysłanych e-maili (data, które punkty obejmował) – żeby kolejny e-mail nie
  pytał drugi raz o to samo bez zaznaczenia, że to przypomnienie.

Schemat karty opisany formalnie (JSON Schema) i walidowany przy każdym zapisie.

### 6.4 Listy wymaganych danych

Jeden plik na rodzaj opracowania (`opracowania/wymagania/ozw.yaml`, `operat.yaml`). Każda pozycja:

- identyfikator, nazwa fachowa;
- **opis dla kontrahenta** – językiem zrozumiałym bez wiedzy ppoż., z podpowiedzią formy
  („rzut parteru z wymiarami, najlepiej DWG lub PDF z programu CAD, nie skan”);
- obowiązkowa / warunkowa (warunek, np. „tylko gdy magazynowane są odpady ciekłe”);
- podstawa (przepis lub punkt standardu użytkownika);
- forma pozyskania: dokument / tabela Excel / pytanie / wizja lokalna (wizja lokalna nie trafia
  do e-maila, tylko na listę dla użytkownika);
- przypisane kontrole jakości.

**OZW** – lista z karty danych wejściowych standardu `ozw-dzpw` (substancje, pyły i ich badania,
proces, pomieszczenia i wentylacja, organizacja, urządzenia w strefach, grafika, materiał z wizji).

**Operat** – lista budowana z rozporządzenia MSWiA z dnia 19 lutego 2020 r. (Dz. U. z 2020 r.
poz. 296, § 5–40) i ustawy o odpadach (tekst jednolity Dz. U. z 2026 r. poz. 1328), m.in.:

- czy operat jest wymagany (art. 41a ust. 8: odpady wyłącznie niepalne, zakład ZZR/ZDR) i kto może go
  wykonać (art. 42 ust. 4b pkt 1 lit. a/b – zależnie od organu właściwego);
- rodzaje i kody odpadów, palne / niepalne, stałe / ciekłe, skłonność do samonagrzewania;
- masy wg art. 43 ust. 1 pkt 4 lit. b–d (maksymalna chwilowa i roczna każdego rodzaju i łącznie,
  największa możliwa wynikająca z wymiarów, pojemność całkowita w Mg) – **muszą być zgodne
  z wnioskiem o zezwolenie**;
- miejsca magazynowania: w budynku (strefa PM / inna, kondygnacja) lub poza budynkiem; powierzchnie
  stref pożarowych z odpadami, sekcje magazynowe (rozpiętość, oddzielenia ścianami lub pasami
  wolnego terenu), wysokości składowania, odległości od przekrycia, od budynków i granic;
- ściany oddzielenia przeciwpożarowego; gęstość obciążenia ogniowego;
- urządzenia przeciwpożarowe (§ 34–37: SSP, stałe urządzenia gaśnicze, pianowe dla cieczy),
  przeciwpożarowe zaopatrzenie w wodę (§ 38), zabezpieczenie odpadów samonagrzewających (§ 40);
- odpady ciekłe: sposób magazynowania, sekcje, odległości, rozwiązania ograniczające rozlewisko (§ 20–32);
- drogi pożarowe, dostęp, najbliższa JRG.

Listę operatu zatwierdza użytkownik przed pierwszym użyciem (część standardu operatu, pkt 6.10).

### 6.5 Odczyt dokumentów

0. **Dokumenty startowe**: zakładając zlecenie, użytkownik przekazuje to, co już ma – dla operatu
   zwykle wniosek o zezwolenie, wykaz kodów odpadów z ilościami i opis procesu; w aktualizacji także
   poprzednie opracowanie. Program czyta je **przed pierwszym e-mailem**, wypełnia kartę i rozstrzyga
   pozycje warunkowe (odpady ciekłe, niebezpieczne, samonagrzewające, ZZR/ZDR). Dzięki temu pierwszy
   e-mail jest jeden, kompletny i zawiera tylko pozycje, które dotyczą obiektu; pozycja nierozstrzygnięta
   zostaje jako pytanie z warunkiem („jeżeli magazynowane są odpady ciekłe – …”).
1. **Skąd brać**: folder `01 od kontrahenta/` w Dropboxie oraz wszystkie wiadomości w Gmailu od
   osób kontaktowych zlecenia i z domeny kontrahenta od daty założenia zlecenia (nie tylko jeden wątek;
   lista osób kontaktowych w karcie – np. projektant, technolog). Linki do zewnętrznych usług
   (WeTransfer, Google Drive i in.) program wypisuje użytkownikowi do ręcznego pobrania do folderu
   zlecenia. Materiał z wizji lokalnej (zdjęcia, notatki) użytkownik wrzuca do `05 wizja lokalna/`;
   transkrypcje nagrań (np. Plaud) traktowane jako niepewne – nazwy, numery i oznaczenia do weryfikacji.
2. Skrypt pobiera nowe pliki (Dropbox `01 od kontrahenta/` + załączniki z Gmaila), dopisuje
   je do rejestru, przygotowuje wersje do czytania: tekst (`pdftotext`), strony jako obrazy
   (`pdftoppm -jpeg -r 150`, maks. 2200 × 2200 px), arkusze Excel (w tym zwrócona tabela kontrahenta –
   wczytywana skryptem, bez interpretacji).
3. Claude czyta i zwraca wartości w ustalonym formacie (pozycja, wartość, jednostka, plik, strona,
   pewność). Skrypt zapisuje je do karty – nie nadpisuje wartości innego źródła, tylko oznacza `sprzeczne`.
4. Uwagi o jakości dokumentu (np. „rzut bez wymiarów”, „karta charakterystyki bez sekcji 9”,
   „skan nieczytelny w części opisowej”) trafiają do rejestru i do e-maila.

### 6.6 Kontrole jakości (skrypt)

Uruchamiane po każdym odczycie i przed wersją roboczą. Przykłady reguł:

- **Operat**: suma mas poszczególnych rodzajów a masa łączna – każda różnica jako uwaga dla autora (decyzja
  użytkownika 2026-12-12; we wnioskach masa łączna bywa mniejsza od sumy); masa chwilowa ≤ największa możliwa
  z wymiarów; zgodność mas z wnioskiem o zezwolenie; powierzchnia strefy, wysokość składowania,
  rozpiętość sekcji, odległości – zestawione z limitami z rozporządzenia 2020 (wynik: zgodne / przekroczenie
  o ile / brak danych do oceny); spójność kodów odpadów z kwalifikacją palne/niepalne.
- **OZW**: każda substancja ma parametry z kolumną „źródło danych” wg hierarchii standardu (badanie →
  karta charakterystyki → baza → `[Z]`); pył bez badań oznaczony wprost; wentylacja ma wydajność
  w m³/h i tryb pracy; kubatura = wymiary; jednostki (m³ a m³/h, g/m³ a kg/m³, kPa a bar).
- **Wspólne**: powierzchnie z tekstu ↔ z rysunku (gdy oba są); nazwa zakładu i adres jednolite
  we wszystkich dokumentach; daty dokumentów (np. karta charakterystyki starsza niż X lat – próg
  ustala użytkownik).

Wynik kontroli: lista punktów z odnośnikiem do pozycji karty i dokumentu.

### 6.7 E-maile

- **Szkic w Gmailu**, nigdy wysyłka. Odbiorca = kontakt ze zlecenia; podpis z Gmaila użytkownika.
  Kolejne e-maile jako odpowiedź w tym samym wątku.
- Układ:
  1. krótki wstęp (czego dotyczy, po co dane);
  2. potwierdzenie, co już otrzymano (kolejne e-maile);
  3. **ponumerowana lista**: czego brakuje → co jest niespójne (z wartościami z obu źródeł) →
     co trzeba potwierdzić; każdy punkt z opisu dla kontrahenta, z formą („najlepiej DWG”);
  4. informacja o załączonej tabeli Excel i linku do przesyłania plików;
  5. prośba o termin (termin proponuje użytkownik lub domyślnie brak).
- Punkty listy składa skrypt z karty (1:1 ze stanami pozycji); Claude redaguje wstęp i dopasowuje
  ton. Styl: rzeczowo, uprzejmie, bez żargonu, forma „Państwo”.
- Pozycje „wizja lokalna” i decyzje należące do użytkownika nie trafiają do e-maila.
- **Tryb aktualizacji**: e-mail nie pyta o wszystko od nowa. Prosi o wskazanie zmian od poprzedniego
  opracowania (z datą) i o potwierdzenie stanu z załączonej tabeli, wypełnionej danymi z poprzedniego
  opracowania; pyta wprost o typowe zmiany (nowe odpady / substancje, zmiana mas, nowe miejsca
  magazynowania lub stanowiska, przebudowy, zmiana wentylacji).

### 6.8 Tabela Excel dla kontrahenta

- Arkusze zależne od rodzaju: operat – wykaz odpadów (kod, nazwa, postać, masa chwilowa / roczna,
  miejsce magazynowania), miejsca magazynowania (wymiary, wysokość składowania, sposób); OZW –
  wykaz substancji (nazwa handlowa, ilość jednorazowa i w obiegu, postać, temperatura), pomieszczenia
  i wentylacja, urządzenia w strefach.
- Wypełniona z góry tym, co już wiadomo; kolumny z listami wyboru i opisem; ukryty arkusz z
  identyfikatorami pozycji, żeby zwrócona tabela wczytywała się skryptem bez zgadywania.
- W trybie aktualizacji kolumny „wg opracowania z [data]” (wypełnione) i „stan obecny” (do potwierdzenia
  lub poprawy przez kontrahenta); wiersze można dodawać.
- Wersjonowana w `02 dla kontrahenta/`.

### 6.9 Podkłady graficzne

**Wejście i obróbka**

| Źródło | Obróbka | Wynik |
|---|---|---|
| PDF z projektu (najczęstsze) | ekstrakcja wektorów (PyMuPDF); jeżeli PDF ma warstwy (OCG) z eksportu CAD – wybór warstw (bez wymiarów, mebli, opisów); jeżeli nie – filtrowanie po grubości, kolorze i typie linii; tekst opisów pomieszczeń zachowany na osobnej warstwie | czysty podkład wektorowy |
| DWG | konwersja do DXF i wybór warstw po nazwach; w pierwszej wersji DWG zapisuje do DXF użytkownik w GstarCAD (LibreDWG niedostępny w apt – wykonawca może sprawdzić inne konwertery) | czysty podkład wektorowy |
| Skan | prostowanie, odszumienie, progowanie (OpenCV), kalibracja skali | raster jako warstwa tła – bez wektoryzacji |

- **Skala**: odczyt z tabelki rysunku lub wymiaru; użytkownik potwierdza na znanym wymiarze;
  wynik kalibracji zapisany w karcie. Orientacja jak w pliku źródłowym.
- Podkład zawsze trafia do akceptacji użytkownika (PDF podglądu) przed dalszymi warstwami.

**Warstwy opracowania** (nazwy warstw stałe, ten sam zestaw w DXF i w PDF):

- wspólne: `PODKLAD`, `OPISY`, `FORMATKA`;
- OZW: `STREFY_EX_0/1/2`, `STREFY_EX_20/21/22` (zasięgi z karty), `URZADZENIA`, `LEGENDA_STREF`;
- operat: `STREFY_POZAROWE_ODPADY`, `SEKCJE_MAGAZYNOWE`, `PASY_WOLNEGO_TERENU`, `ODLEGLOSCI`
  (linie wymiarowe do budynków i granic), `DROGI_POZAROWE`, `HYDRANTY_WODA`, `URZADZENIA_PPOZ`.

Program rysuje te elementy, dla których karta ma geometrię lub wymiary (np. zasięg strefy wokół
wskazanego źródła emisji, sekcja o podanych wymiarach w wskazanym miejscu). Gdzie geometrii brak,
tworzy pustą warstwę i dopisuje pozycję do listy „do narysowania” – nie zgaduje położenia.

**Wskazywanie położenia**: użytkownik zaznacza w GstarCAD na warstwie `WSKAZANIA` punkty (źródła
emisji, hydranty) i obrysy (miejsca magazynowania, sekcje) z krótkim opisem tekstowym przy każdym
obiekcie, który łączy go z pozycją karty (np. „E1”, „MM2”); program odczytuje DXF i zapisuje geometrię
do karty. Proste przypadki można też podać w rozmowie („strefa wokół wlewu zbiornika w pom. 0.12”).

**Ręczne poprawki rysunków**: program nigdy nie nadpisuje pliku, który użytkownik edytował. Każde
generowanie tworzy nową wersję pliku; za podstawę bierze ostatnią wersję użytkownika i wymienia
w niej wyłącznie warstwy programu (lista wyżej), pozostawiając warstwy i obiekty dodane ręcznie.

**Wyjście**: DXF z warstwami (do GstarCAD) i PDF z warstwami (OCG) do poprawek w programie PDF
i do druku. Formatka i tabelka rysunkowa z szablonu użytkownika; dane tabelki (zakład, temat,
autor, data, numer rysunku, skala) z karty – jednolicie na wszystkich arkuszach. Graficzne zasady
z istniejących standardów (np. minimalny zakres rysunku OZW: obrys, urządzenia, strefy z zasięgiem,
legenda stref).

### 6.10 Część opisowa i standard operatu

- Dokument Word budowany skryptem ze **wzorca użytkownika** (wcześniejsze opracowanie danego rodzaju):
  style, nagłówki, marginesy, numeracja, układ rozdziałów. Treść wzorca nie jest kopiowana.
- Treść: dane z karty (tabele generowane skryptem), teksty rozdziałów pisane przez Claude według
  standardu danego opracowania (styl zdań, zasady merytoryczne, oznaczenia źródeł).
- Znaczniki `[DO UZUPEŁNIENIA: …]`, `[DO POTWIERDZENIA]`; założenia `[Z]` podświetlone na żółto.
- Obliczenia w skryptach; tabela dane → wzór → wynik do załącznika. Metody (ustalenie użytkownika):
  - **ΔP** – wg załącznika do rozporządzenia MSWiA z dnia 7 czerwca 2010 r. („Wytyczne w zakresie
    określania przyrostu ciśnienia w pomieszczeniu…”, § 37 ust. 8; Dz. U. z 2023 r. poz. 822);
  - **zasięgi stref** – wg normy: PN-EN IEC 60079-10-1:2021-09 (gazy, pary), PN-EN 60079-10-2:2015-06
    (pyły); wydania sprawdzane w rejestrze norm repozytorium (`content/norms_pkn.json`);
  - **gęstość obciążenia ogniowego** – wg PN-B-02852:2001; układ arkusza jak w plikach użytkownika
    `Gęstość*.xlsx` (dla każdego miejsca magazynowania: kod, nazwa, masa, udział palny %, wartość
    opałowa MJ/kg, powierzchnia → Qd MJ/m²; osobno wykaz odpadów: palność P/N, wartość opałowa,
    Mg/rok, masa w jednym czasie);
  - **parametry przyjmowane przez użytkownika** (wartości opałowe materiałów i kodów odpadów itp.):
    baza zbudowana z ok. 20 arkuszy `Gęstość*.xlsx` w Dropboxie (2025–2026), z zaznaczeniem rozrzutu
    między zleceniami; użytkownik zatwierdza bazę przed użyciem; w dokumencie wartości z bazy mają
    źródło (norma / karta charakterystyki / przyjęcie autora `[Z]`).
- Podstawy prawne sprawdzone w API Sejmu przy każdej wersji; WT przywoływane wg pola „stan prawny WT”
  z karty.
- **Poprawki po ręcznej edycji**: dopóki użytkownik nie edytował wersji roboczej, program może ją
  przebudować z karty. Od pierwszej ręcznej edycji (użytkownik oznacza wersję jako „w edycji”) program
  nie przebudowuje dokumentu – zmiany z karty wprowadza w miejscu jako śledzone zmiany Word, żeby
  użytkownik widział i akceptował każdą z nich; wcześniejsze poprawki zostają.
- Na końcu: aktualizacja spisu treści, render do PDF (LibreOffice), przegląd stron, lista kontroli
  końcowej ze standardu z wynikiem.
- **Standard operatu** (nowy, wzorowany na pozostałych trzech): metryka i tryb, lista danych (pkt 6.4),
  układ rozdziałów (z wzorca operatu użytkownika), zasady merytoryczne, kontrola końcowa.
  Przygotowuje go wykonawca jako projekt, zatwierdza użytkownik. Powstaje jako umiejętność w repozytorium
  (`.claude/skills/operat-ppoz/SKILL.md`), w tym samym formacie co pozostałe standardy, żeby użytkownik
  mógł go później przenieść do wtyczek organizacji.

### 6.11 Umiejętność prowadząca (workflow)

Plik umiejętności projektu (`.claude/skills/zlecenia-ppoz/SKILL.md`) opisuje dla Claude: polecenia
z pkt 2, kolejność kroków, które skrypty wywołać, kiedy pytać użytkownika, odwołania do standardów
`ozw-dzpw`, `operat` (nowy) i pozostałych. Umiejętność nie zawiera logiki, którą da się zapisać
w skrypcie.

### 6.12 Tryb aktualizacji

Aktualizacji OZW i operatów jest dużo, więc tryb wchodzi do pierwszej wersji.

- **Wejście**: poprzednie opracowanie (Word; jeżeli jest tylko PDF – jako źródło danych i wzorzec
  układu, a nowy plik budowany jak w trybie „nowe”) i jego rysunki. Program szuka ich w folderze
  kontrahenta w Dropboxie i prosi użytkownika o potwierdzenie, które to wydanie.
- **Poprzednie opracowanie jest źródłem danych** (wyjątek od zasady „wzorzec to tylko układ”) – wartości
  z niego dostają źródło `[P]` z odwołaniem do wydania i stan `do_potwierdzenia`, dopóki kontrahent
  nie potwierdzi, że się nie zmieniły.
- **Audyt dokumentu bazowego** (etap 2 standardu `ozw-dzpw`), przed jakąkolwiek zmianą: nieaktualne
  przepisy i normy (w tym WT), niespójności wewnętrzne, rozbieżności tekst ↔ rysunki, literówki
  w nazwach. Lista do decyzji użytkownika; bez decyzji nic się nie zmienia.
- **Word w miejscu**: zachowane style, numeracja i układ oryginału; zmiany jako śledzone zmiany Word;
  karta aktualizacji zaraz po stronie tytułowej (lp., data, zakres zmian z numerami punktów,
  opracował(a), podpis).
- **Rysunki**: aktualizacja istniejących arkuszy (DXF, jeżeli jest; inaczej PDF jako podkład);
  dane tabelki (nazwa, autor, data) poprawiane na wszystkich arkuszach.
- **E-mail i tabela Excel**: wariant „co się zmieniło” (pkt 6.7, 6.8).

## 7. Kolejność budowy

0. **Sprawdzenie obiegu plików** (krótki test, przed resztą): pobranie pliku z Dropboxa do kontenera,
   zapis pliku z kontenera do Dropboxa, pobranie załącznika z Gmaila, szkic e-maila z załącznikiem
   Excel. Jeżeli któryś krok nie działa (np. host pobierania z Dropboxa poza listą dozwolonych) –
   zgłosić użytkownikowi, co trzeba zmienić w ustawieniach środowiska.
1. **Karta, listy wymagań OZW i operatu, dokumenty startowe, e-maile, tabela Excel** – pierwszy
   użyteczny etap (zlecenie od założenia do szkicu e-maila), w obu trybach: nowe i aktualizacja.
2. **Odczyt dokumentów i kontrole jakości** – obieg „przyszły dokumenty”.
3. **Podkłady graficzne** – PDF wektorowy, potem DXF, potem skan; warstwy OZW i operatu.
4. **Wersja robocza** – standard operatu, baza parametrów z arkuszy „Gęstość”, obliczenia, budowa
   Word ze wzorca (nowe) i edycja w miejscu z kartą aktualizacji (aktualizacja), rysunki z warstwami.
5. Później: DZPW, IBP, ekspertyza, scenariusz pożarowy; panel stanu zleceń.

Każdy etap kończy się sprawdzeniem na prawdziwym (zanonimizowanym w testach) zleceniu użytkownika.

## 8. Kryteria powodzenia

- Pierwszy e-mail do kontrahenta powstaje z jednego polecenia i użytkownik wysyła go bez przeróbek
  merytorycznych (najwyżej drobne zmiany tonu).
- Kolejny e-mail nie pyta o nic, co już przyszło, i wskazuje każdą rozbieżność z wartościami.
- Na zleceniu testowym program wyłapuje rozbieżności, które użytkownik wyłapałby sam.
- Podkład z typowego PDF z projektu nadaje się do dalszego rysowania w GstarCAD bez ręcznego czyszczenia
  większości warstw.
- Wersja robocza nie zawiera żadnej wartości bez źródła ani parametru przeniesionego ze wzorca.
- W aktualizacji: e-mail pyta tylko o zmiany, a Word zachowuje układ oryginału, z każdą zmianą widoczną
  jako śledzona zmiana i opisaną w karcie aktualizacji.
- Gęstość obciążenia ogniowego z programu = wynik z arkusza użytkownika dla tych samych danych.

## 9. Ustalenia użytkownika (z rozmowy)

- Główne problemy: jakość danych od kontrahenta i podkłady graficzne.
- Program przygotowuje wersje robocze do akceptacji; e-maile jako szkice gotowe do wysłania.
- Wejście graficzne: najczęściej PDF z projektu, czasem DWG, czasem skany.
- Dalsze rysowanie: w PDF lub GstarCAD → wyjście DXF + PDF z warstwami (SVG pominięty).
- Najczęstsze opracowania: OZW i operat ppoż. – od nich start. Użytkownik robi też scenariusze pożarowe.
- Gmail i Dropbox jako kanały; folder zlecenia w Dropboxie, link do przesyłania plików, tabela Excel.
- Wariant A (program z Claude).
- Aktualizacji jest dużo – tryb aktualizacji w pierwszej wersji.
- Na starcie zlecenia (operat) użytkownik ma zwykle: wniosek o zezwolenie, wykaz kodów z ilościami,
  opis procesu.
- Dane od kontrahenta bez dokumentu oznaczane `[K]`.
- ΔP wg załącznika do rozporządzenia MSWiA z 7.06.2010 r., zasięgi stref wg normy, Qd wg normy
  (PN-B-02852); przyjmowane parametry – z arkuszy „Gęstość” użytkownika.

## 10. Decyzje projektanta (do sprawdzenia przez użytkownika)

- Kod w `opracowania/` w repozytorium PPOZ (można później wydzielić do osobnego repozytorium).
- Karta danych w JSON z generowanym `stan-prac.md`.
- DWG w pierwszej wersji przez zapis do DXF w GstarCAD.
- Pozycje „wizja lokalna” nie trafiają do e-maili.
- E-maile w formie „Państwo”, kolejne jako odpowiedź w wątku.
- Położenie elementów na rysunkach wskazywane na warstwie `WSKAZANIA` w GstarCAD (pkt 6.9);
  ręczne poprawki rysunków nigdy nie są nadpisywane.
- Po ręcznej edycji Worda zmiany wprowadzane jako śledzone zmiany, bez przebudowy (pkt 6.10).
- Dokumenty zbierane ze wszystkich wiadomości od osób kontaktowych i domeny kontrahenta; linki
  zewnętrzne do ręcznego pobrania; folder `05 wizja lokalna/`.
- Pole „stan prawny WT” w karcie, decyzja użytkownika dla każdego zlecenia.
- Standard operatu jako umiejętność w repozytorium.
- Jeden kompletny pierwszy e-mail po odczytaniu dokumentów startowych (bez osobnej rundy pytań
  rozpoznawczych).
- Folder zlecenia wg dotychczasowego układu `/<RRRR>/<Kontrahent>/<opracowanie>/`.
- W aktualizacji: poprzednie wydanie jako źródło `[P]` + stan `do_potwierdzenia`; Word edytowany
  w miejscu ze śledzonymi zmianami.

## 11. Pozostawione wykonawcy

- Struktura modułów Python, nazwy plików, format wymiany Claude ↔ skrypt (byle walidowany).
- Heurystyki czyszczenia PDF bez warstw (progi grubości, kolory) – dobrane na plikach użytkownika.
- Wygląd tabeli Excel (przy zachowaniu pkt 6.8).
- Sposób testów (dane testowe zanonimizowane w repo, prawdziwe pliki tylko w Dropboxie).

## 12. Potrzebne od użytkownika przed budową

- Wskazanie, które wcześniejsze OZW i operat w Word są wzorcem układu i stylu (w Dropboxie są
  m.in. operaty CEDO, Kelvion, WALDBUD, Polst).
- Szablon formatki / tabelki rysunkowej (DWG/DXF).
- Jedno–dwa zakończone zlecenia z dokumentami od kontrahenta (do testów obiegu i kontroli).
- Zatwierdzenie bazy parametrów zbudowanej z arkuszy `Gęstość*.xlsx`.

## 13. Ryzyka

- **Obieg plików Dropbox ↔ kontener** – zależy od listy dozwolonych hostów; sprawdzane w etapie 0.
- **PDF bez warstw** – jakość czyszczenia zależna od biura projektowego; zawsze akceptacja podkładu.
- **Skany** – tylko tło rastrowe; dalsze rysowanie po stronie użytkownika.
- **Stan prawny WT** – przywołania sprawdzane przy każdej wersji, decyzja co do WT po stronie użytkownika.
- **Odczyt przez model** – błędny odczyt wartości; ograniczany przez wskazanie pliku i strony przy
  każdej wartości, oznaczanie sprzeczności zamiast nadpisywania i kontrole skryptowe.
