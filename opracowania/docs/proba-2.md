# Próba 2 – to samo zlecenie po poprawkach, poczta firmowa (grudzień 2026)

Cel jak w próbie 1 (spec, pkt 8), a ponadto porównanie z pytaniami, które autor naprawdę wysłał kontrahentowi.
Stan zlecenia odtworzony na dzień przed tymi pytaniami: wszystko, co przyszło od kontrahenta i jego konsultanta
środowiskowego do tego dnia. Korespondencja ze skrzynki firmowej (tylko odczyt), szkic zaadresowany na adres
firmowy użytkownika. Dane klienta są tylko w karcie (`.work/`) – ten plik opisuje wyłącznie działanie programu.

## Przebieg

- Dokumenty (6): arkusz Excel kontrahenta (załącznik e-maila konsultanta), treść tego e-maila (uwagi do arkusza),
  opis przedsięwzięcia, plan zagospodarowania z projektu muru, wydruk wątku e-mail z wcześniejszej konsultacji
  (2025), operat kolaudacyjny muru.
- `nowe` → `dokument` ×6 → `przygotuj` → odczyt ×6 → `kontrole` → `excel` → `email` → szkic Gmail (skrzynka
  firmowa) → `email-szkic`. Wszystkie polecenia przeszły bez błędu (jeden plik odczytu poprawiony po komunikacie
  schematu – pole spoza schematu w wierszu).
- Arkusz odczytany wg reguły roboczej O1: wiersze z zakładki zgodnej z wykazem miejsc, masy z drugiej zakładki po
  samym kodzie (`miejsce: null` tam, gdzie oznaczenie sekcji jest inne) – każdy kod występuje w pierwszej zakładce
  raz, więc program dopasował masy do jedynego wiersza. Rozbieżność oznaczeń – uwaga do kontrahenta.
- Wydruk wątku z 2025 r.: źródło przy wartości (`zrodlo`) – masy `K` (informacja kontrahenta przekazana w wątku),
  zbiornik przeciwpożarowy `P` (wcześniejsze ustalenia autora).

## Wynik względem kryteriów

| Kryterium | Wynik | Dlaczego |
|---|---|---|
| E-mail do wysłania bez zmian merytorycznych | prawie | 25 punktów (próba 1: 28); brakuje pytań, które autor zadał (O15); punkty o odpadach ciekłych palnych i samonagrzewaniu warunkowe, bo autor nie ustalił jeszcze palności (O16) |
| Bez pytań o dane już otrzymane | tak | brak zdublowanych wierszy i wierszy „kod / –”, palność nie jest pytana; wykaz odpadów nie ma punktu „brakujące dane” |
| Niespójności wychwycone | tak | rozbieżność oznaczeń miejsc między zakładkami – uwaga do kontrahenta; masy z wątku z 2025 r. (kg) zgodne z arkuszem (Mg); brak sprzeczności i wierszy niejednoznacznych; W1 nie zgłosił różnicy w cudzysłowach |

## Porównanie z pytaniami autora

Autor wysłał kontrahentowi trzy pytania (zanim cokolwiek wysłał program):

1. jak całkowicie odłączyć napięcie w obu magazynach odpadów; czy jest przeciwpożarowy wyłącznik prądu (obowiązek
   przy kubaturze ponad 1 000 m³) i gdzie – zaznaczony na planie; jeżeli go nie ma – który wyłącznik główny;
2. jeżeli nie ma przeciwpożarowego wyłącznika prądu – czy i kiedy zostanie wykonany;
3. czy budynki z odpadami mają sprawną instalację odgromową.

Żadnego z nich nie ma w e-mailu programu – lista wymagań nie ma takich pozycji (O15). Gotowy operat zawiera opis
wyłączenia napięcia (wyłącznik główny w rozdzielni, rysunek jego położenia) i stanu instalacji elektrycznej
jednego z miejsc. Dopytanie autora o pracę magazynów tylko na pierwszej zmianie odpowiada punktowi 22 programu
(godziny pracy i obsada).

Program pyta o wiele więcej (wniosek, masy łączne, budynki, rzuty, urządzenia, woda, gaśnice, drogi, IBP) – część
tych danych autor miał z wizji lokalnej i wcześniejszych ustaleń, których próba nie odtwarza.

## Odpowiedzi kontrahenta (kopia karty)

W kopii karty pierwszy e-mail oznaczono jako wysłany i zarejestrowano odpowiedzi z dwóch kolejnych dni: treść
odpowiedzi o wyłącznikach i instalacjach, plan całego terenu z zaznaczonym wyłącznikiem głównym (PNG), odpowiedź
o pracy magazynów. E-mail z przypomnieniem:

- nie pyta już o godziny pracy (punkt 22) ani o położenie dwóch miejsc (z odpowiedzi – pewność niska, bo
  kontrahent używa nazw budynków, nie oznaczeń miejsc; przypisanie potwierdził gotowy operat);
- pytania o oddymianie i hydranty straciły warunek „jeżeli odpady są magazynowane w budynku”;
- pozostałe punkty z dopiskiem „(przypomnienie)”.

## Obserwacje (Claude)

- **O15. Brak pozycji o instalacjach w miejscach magazynowania.** Proponowane nowe pozycje operatu (do zatwierdzenia –
  listy danych są zatwierdzone): (a) przeciwpożarowy wyłącznik prądu – czy jest i gdzie (na planie), a jeżeli nie
  ma – którym wyłącznikiem można całkowicie odłączyć napięcie w miejscu magazynowania (warunek: miejsce
  w budynku); (b) instalacja elektryczna w miejscach magazynowania – czy jest i czy jest sprawna; (c) instalacja
  odgromowa budynków z odpadami – czy jest i czy jest sprawna.
- **O16. Pytania warunkowe od palności.** Dopóki autor nie wpisze palności, punkty o odpadach ciekłych palnych
  i samonagrzewaniu mają postać „Jeżeli w zakładzie są…”, choć z wykazu wynika, że oleje są. Umiejętność każe
  ustalić palność przed e-mailem (krok 8); do rozważenia: ostrzeżenie polecenia `email`, gdy kolumna „palne” jest
  pusta we wszystkich wierszach.
- **O17. Odpowiedź częściowa zalicza pozycję.** „Godziny pracy i obsada” – odpowiedź tylko o zmianie (bez liczby osób
  i dozoru) zdjęła cały punkt (ta sama klasa co O11).
- **O18. Podziękowanie w e-mailu z przypomnieniem** wymienia wewnętrzne nazwy plików z odpowiedziami
  (`odpowiedz-RRRR-MM-DD.txt`) i pomija odpowiedź otrzymaną w dniu wysłania poprzedniego e-maila (porównanie dat
  „po dniu wysłania”). Do poprawy: dla odpowiedzi e-mail „odpowiedź z <data>”, porównanie „w dniu wysłania lub
  później”.
- **O19. Uwagi do dokumentów nie wracają w przypomnieniu.** Rozbieżność oznaczeń miejsc i brakujące numery pozycji
  wykazu – bez odpowiedzi, a e-mail z przypomnieniem ich nie powtarza (uwaga trafia do kontrahenta raz).
- **O20. Punkt o urządzeniach gaśniczych** nadal obok kolumny „Urządzenia gaśnicze” tabeli miejsc, dopóki ochrona
  miejsc jest nieznana (O6 – złagodzone warunkiem, nie usunięte).
- Działało: skrzynka firmowa (wyszukiwanie wątków, treść, załącznik PNG 5 MB, szkic z podpisem), źródło przy
  wartości, reguła odczytu dwóch zakładek, scalone komórki w tekście arkusza, krótszy punkt o brakujących
  kolumnach („dla wszystkich wierszy”), wstęp z nazwą w nawiasie, pytania warunkowe bez powtórzeń.

## Decyzje użytkownika (2026-12-12)

- O15: trzy nowe pozycje operatu – przeciwpożarowy wyłącznik prądu (z zaznaczeniem na planie), instalacja
  elektryczna w pomieszczeniach z odpadami, instalacja odgromowa; pytane, gdy odpady są (albo mogą być)
  magazynowane w budynku.
- Reguła odczytu dwóch zakładek z różnymi oznaczeniami miejsc (O1) – na stałe.
- Różnica sumy mas poszczególnych odpadów i masy łącznej (M1, M2) – w obie strony tylko uwaga dla autora.
- Lista wymaganych danych operatu (`docs/wymagania-operat.md`) po zmianach z prób 1 i 2 – zatwierdzona.
- Poprawione po decyzji: O18 – podziękowanie wymienia odpowiedzi e-mail z datą („odpowiedź z 03.07.2026”),
  a za nowe uznaje dokumenty, których nie znał wysłany e-mail (lista dokumentów zapisana przy szkicu; wpisy
  sprzed zmiany – po dacie); O19 – uwagi do kontrahenta wracają jako przypomnienie, dopóki użytkownik ich nie
  zamknie (`uwaga-zamknij`, numery uwag w `stan-prac.md`).

## Decyzje użytkownika po przeglądzie końcowym (2026-12-12)

- O16: polecenie `email` ostrzega autora („Uwaga: …”, pole `ostrzezenia` w `email.json`; do e-maila nie trafia),
  gdy palność albo samonagrzewanie nie są ustalone w żadnym wierszu wykazu odpadów.
- O17: pozycje złożone rozdzielone, żeby częściowa odpowiedź nie zamykała całego punktu. Pytanie o stan i prośba
  o dokument osobno: `urzadzenia.ssp` + `urzadzenia.ssp_protokol`, `urzadzenia.stale_gasnicze` +
  `urzadzenia.stale_gasnicze_protokol`, `urzadzenia.hydranty_wewnetrzne` + `urzadzenia.hydranty_wewnetrzne_opis`
  (liczba i średnica), `instalacje.wylacznik_pradu` + `instalacje.wylacznik_pradu_miejsce` (plan),
  `instalacje.elektryczna` + `instalacje.elektryczna_protokol`, `instalacje.odgromowa` +
  `instalacje.odgromowa_protokol`, `woda.zrodla` + `woda.protokol_hydrantow` (gdy w tabeli jest hydrant
  zewnętrzny), `samonagrzewanie.zabezpieczenie` + `samonagrzewanie.instrukcja`, `organizacja.ibp` +
  `organizacja.ibp_kopia`. „Godziny pracy i obsada” → `organizacja.godziny_pracy`, `organizacja.liczba_osob`,
  `organizacja.dozor`. Prośba o dokument zależy od odpowiedzi: po „brak” znika, przed odpowiedzią ma postać
  „Jeżeli …” (bez części warunku, która już jest spełniona).
- O20: pytanie o rodzaj urządzeń gaśniczych i protokół z ich przeglądu – dopiero gdy tabela miejsc wskaże
  miejsce chronione; dopóki ochrona miejsc jest nieznana, pyta o nią tylko kolumna tabeli miejsc.
- Lista OZW bez zmian.

## Do poprawy przy pierwszym zleceniu (decyzja użytkownika 2026-12-12)

- Zapisy jednostek „MG” i „MPa” są programowi nieznane – odczyt jest odrzucany z komunikatem (nic nie zapisuje
  się błędnie).
- Nierozpoznana wartość kolumny „ochrona” liczy się w kontrolach § 8 i § 11 jak „brak” (surowsze przekroczenie
  zamiast braku danych); kontrola § 5 przyjmuje inne zapisy palności niż warunki listy wymagań.
- § 19 ust. 1: przy pustym sąsiedztwie miejsc kontrola nie daje wyniku (powinien być jeden „brak danych”).
- Teksty dla kontrahenta: „(przypomnienie)” także wtedy, gdy zmienił się rodzaj prośby; nazwy arkuszy Excela
  ucinane w środku wyrażenia; listy wyboru w Excelu pokazują wartości kodowe (`poza_budynkiem`, `polstale`).
- Numer wersji tabeli Excel liczony od v1 w każdej nowej sesji i po imporcie karty (z folderu lokalnego, nie
  z korespondencji w karcie).
- Nowy dokument dla pozycji albo wiersza w stanie „decyzja” lub „nie dotyczy” trafia tylko do wariantów i historii
  – `stan-prac.md` go nie pokazuje.
- `uwaga-zamknij` działa po numerze kolejnym, bez potwierdzenia treści i bez cofnięcia; uwaga zamknięta, a potem
  inaczej sformułowana w nowym odczycie, wraca jako nowa.
- Umiejętność ufa lokalnej kopii karty, nawet gdy w Dropboxie jest nowsza.
- Stan wiersza „niejednoznaczny” nie jest opisany w schemacie karty.
- Pozycje złożone, które zostały jednym punktem: `samonagrzewanie.zabezpieczenie` (pomiar temperatury, czas
  składowania, przerzucanie); w OZW `ozw.procedury`, `ozw.filtroodpylacze` (urządzenia, DTR i zabezpieczenia),
  `ozw.ladowanie_baterii` – podzielić, jeżeli w pierwszym zleceniu odpowiedź będzie częściowa.
