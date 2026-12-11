# Dane wymagane – Ocena zagrożenia wybuchem

Plik generowany z `zlecenia/wymagania/ozw.yaml` poleceniem `python -m zlecenia wymagania-md --rodzaj ozw` – zmiany wprowadza się w pliku YAML.

Formy pozyskania: dokument; tabela Excel; pytanie w e-mailu; wizja lokalna; uzupełnia autor. Pozycje „wizja lokalna” i „uzupełnia autor” nie trafiają do e-maili.

| id | nazwa | forma | obowiązkowa | warunek | podstawa | opis dla kontrahenta |
|---|---|---|---|---|---|---|
| `ozw.substancje` | Substancje palne | tabela Excel | tak |  | § 37 ust. 1 rozp. 2010; PN-EN IEC 60079-10-1, PN-EN 60079-10-2; standard ozw-dzpw – karta danych | Wykaz wszystkich substancji i mieszanin palnych używanych, wytwarzanych lub magazynowanych w zakładzie (gazy, ciecze, pyły – np. rozpuszczalniki, farby, gaz ziemny, LPG, mąka, pył drzewny) – w załączonej tabeli Excel: nazwa handlowa, główny składnik palny, postać, ilość jednorazowo na stanowisku lub w magazynie i ilość w obiegu (np. na dobę), temperatura pracy i magazynowania oraz pomieszczenie. |
| `ozw.karty_charakterystyki` | Karty charakterystyki | dokument | tak |  | standard ozw-dzpw – karta danych (substancje) | Karty charakterystyki wszystkich substancji i mieszanin palnych używanych lub magazynowanych w zakładzie (aktualne wydania, z sekcją 9). |
| `ozw.badania_pylow` | Wyniki badań parametrów wybuchowości pyłów | dokument | tak | w zakładzie występują pyły palne | PN-EN 60079-10-2; standard ozw-dzpw – karta danych (pyły) | Wyniki badań laboratoryjnych pyłów występujących w zakładzie: dolna granica wybuchowości (DGW), maksymalne ciśnienie wybuchu (Pmax), wskaźnik Kst, minimalna energia zapłonu (MEZ), minimalna temperatura zapłonu obłoku i warstwy (MTZ), grupa wybuchowości IIIA/IIIB/IIIC – albo informacja, że takich badań nie ma. |
| `ozw.opis_procesu` | Opis procesu technologicznego | dokument | tak |  | § 37 ust. 1 rozp. 2010; standard ozw-dzpw – karta danych (proces) | Opis procesu technologicznego: co jest produkowane, jakie są etapy, na jakich urządzeniach i w których pomieszczeniach – może być fragment projektu technologicznego, instrukcji lub pozwolenia zintegrowanego. |
| `ozw.dtr` | Dokumentacja techniczno-ruchowa urządzeń | dokument | tak |  | standard ozw-dzpw – karta danych (proces) | Dokumentacja techniczno-ruchowa (DTR) lub instrukcje producenta urządzeń, w których występują substancje palne (np. kabiny lakiernicze, suszarnie, mieszalniki, silosy, instalacje odpylające) – wystarczą strony z danymi technicznymi i oznaczeniami. |
| `ozw.miejsca_emisji` | Miejsca uwalniania substancji palnych | pytanie w e-mailu | tak |  | PN-EN IEC 60079-10-1 i PN-EN 60079-10-2 (źródła emisji) | W których miejscach substancje palne wydostają się albo mogą się wydostać na zewnątrz urządzeń: przesypywanie, przelewanie, otwieranie opakowań, napełnianie zbiorników, czyszczenie filtrów, pobieranie próbek – i jak często to się dzieje (ciągle, kilka razy na zmianę, rzadko). |
| `ozw.pomieszczenia` | Pomieszczenia i wentylacja | tabela Excel | tak |  | PN-EN IEC 60079-10-1 (wentylacja); standard ozw-dzpw – karta danych (pomieszczenia) | Pomieszczenia, w których występują substancje palne – w załączonej tabeli Excel: wymiary, kubatura, rodzaj wentylacji (naturalna czy mechaniczna), wydajność wentylacji mechanicznej w m3/h, czy pracuje ciągle czy okresowo oraz czy jest detekcja gazów lub par. Jeżeli jest projekt wentylacji – proszę o jego przesłanie. |
| `ozw.procedury` | Procedury i instrukcje | dokument | tak |  | § 7 rozporządzenia MG z dnia 8 lipca 2010 r. (DZPW); standard ozw-dzpw – karta danych (organizacja) | Procedury sprzątania (zwłaszcza usuwania pyłu), instrukcje stanowiskowe dla stanowisk z substancjami palnymi oraz wzór zezwolenia na prace pożarowo niebezpieczne (spawanie, cięcie) – jeżeli takie dokumenty są. |
| `ozw.urzadzenia_ex` | Urządzenia w wykonaniu przeciwwybuchowym | tabela Excel | tak |  | § 7 rozporządzenia MG z dnia 8 lipca 2010 r.; standard ozw-dzpw – karta danych (urządzenia) | Urządzenia elektryczne i mechaniczne w pomieszczeniach z substancjami palnymi (silniki, oprawy oświetleniowe, wentylatory, czujniki) – w załączonej tabeli Excel, z oznaczeniem z tabliczki znamionowej (np. „Ex II 2G Ex db IIB T4”). Najprościej zrobić zdjęcia tabliczek znamionowych i przesłać je razem z tabelą. |
| `ozw.filtroodpylacze` | Instalacje odpylające i ich zabezpieczenia | pytanie w e-mailu | tak | w zakładzie występują pyły palne | PN-EN 60079-10-2; standard ozw-dzpw – karta danych (proces) | Czy są filtry, cyklony lub odpylacze (wewnątrz czy na zewnątrz budynku) – z DTR – oraz czy mają zabezpieczenia przeciwwybuchowe: membrany odciążające, systemy tłumienia wybuchu, zasuwy lub zawory odcinające. |
| `ozw.ladowanie_baterii` | Ładowanie akumulatorów | pytanie w e-mailu | tak |  | PN-EN IEC 60079-10-1 (wodór z ładowania akumulatorów kwasowych) | Czy w zakładzie są ładowane akumulatory wózków widłowych lub innych pojazdów – a jeżeli tak, czy są to akumulatory kwasowe (ołowiowe) czy litowo-jonowe, gdzie stoją prostowniki i ile jest stanowisk. |
| `ozw.rzuty` | Rzuty pomieszczeń | dokument | tak |  | standard ozw-dzpw – karta danych (grafika) | Rzut każdej kondygnacji budynku z wymiarami i rozmieszczeniem urządzeń – najlepiej plik DWG albo PDF wygenerowany z programu CAD (nie skan); jeżeli są wcześniejsze rysunki stref zagrożenia wybuchem – także one. |
| `uzytkownik.stan_prawny_wt` | Stan prawny warunków technicznych (WT 2026 / WT 2002) | uzupełnia autor | tak |  | § 393–394 WT 2026 (Dz. U. z 2026 r. poz. 1579) |  |
| `uzytkownik.autor` | Autor opracowania | uzupełnia autor | tak |  |  |  |
| `uzytkownik.osoba_podpisujaca` | Osoba podpisująca (tytuł, nr uprawnień) | uzupełnia autor | tak |  |  |  |
| `wizja.zdjecia` | Zdjęcia z wizji lokalnej (z opisem miejsca) | wizja lokalna | tak |  | standard ozw-dzpw – karta danych (materiał z wizji) |  |
| `wizja.najblizsza_jrg` | Najbliższa jednostka ratowniczo-gaśnicza i odległość | wizja lokalna | tak |  |  |  |
| `aktualizacja.zmiany` | Zmiany od poprzedniego opracowania | pytanie w e-mailu | tak | opracowanie jest aktualizacją poprzedniego | standard ozw-dzpw – Etap 2 (audyt dokumentu bazowego) | Co zmieniło się od poprzedniej oceny zagrożenia wybuchem: nowe lub wycofane substancje, nowe urządzenia i stanowiska, przebudowy pomieszczeń, zmiany wentylacji. |

## Kolumny tabel

### `ozw.substancje` – Substancje palne

Wiersz identyfikują kolumny: nazwa.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `nazwa` | Nazwa handlowa | tekst |  |  | tak |
| `substancja_palna` | Główny składnik palny | tekst |  |  | tak |
| `postac` | Postać | wybor |  | gaz / ciecz / pył | tak |
| `ilosc_jednorazowa` | Ilość jednorazowo | liczba |  |  | tak |
| `ilosc_w_obiegu` | Ilość w obiegu | liczba |  |  | tak |
| `jednostka` | Jednostka ilości (kg / dm3 / m3) | tekst |  |  | tak |
| `temperatura_pracy` | Temperatura pracy | liczba | C |  | tak |
| `temperatura_magazynowania` | Temperatura magazynowania | liczba | C |  | tak |
| `pomieszczenie` | Pomieszczenie lub stanowisko | tekst |  |  | tak |

### `ozw.pomieszczenia` – Pomieszczenia i wentylacja

Wiersz identyfikują kolumny: nazwa.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `nazwa` | Pomieszczenie | tekst |  |  | tak |
| `dlugosc` | Długość | liczba | m |  | tak |
| `szerokosc` | Szerokość | liczba | m |  | tak |
| `wysokosc` | Wysokość | liczba | m |  | tak |
| `kubatura` | Kubatura | liczba | m3 |  | tak |
| `wentylacja` | Wentylacja | wybor |  | naturalna / mechaniczna / brak | tak |
| `wydajnosc` | Wydajność wentylacji mechanicznej | liczba | m3/h |  | tak |
| `praca` | Praca wentylacji | wybor |  | ciągła / okresowa | tak |
| `detekcja` | Detekcja gazów lub par | tak_nie |  |  | tak |

### `ozw.urzadzenia_ex` – Urządzenia w wykonaniu przeciwwybuchowym

Wiersz identyfikują kolumny: urzadzenie, pomieszczenie.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `urzadzenie` | Urządzenie | tekst |  |  | tak |
| `pomieszczenie` | Pomieszczenie | tekst |  |  | tak |
| `oznaczenie_ex` | Oznaczenie Ex z tabliczki | tekst |  |  | tak |
