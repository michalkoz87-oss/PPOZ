# Dane wymagane – Operat przeciwpożarowy

Plik generowany z `zlecenia/wymagania/operat.yaml` poleceniem `python -m zlecenia wymagania-md --rodzaj operat` – zmiany wprowadza się w pliku YAML.

Formy pozyskania: dokument; tabela Excel; pytanie w e-mailu; wizja lokalna; uzupełnia autor. Pozycje „wizja lokalna” i „uzupełnia autor” nie trafiają do e-maili.

| id | nazwa | forma | obowiązkowa | warunek | podstawa | opis dla kontrahenta |
|---|---|---|---|---|---|---|
| `operat.wniosek` | Wniosek o wydanie (zmianę) zezwolenia | dokument | tak |  | art. 42 ust. 4b i art. 43 ust. 1 pkt 4 (ust. 2 pkt 5) ustawy o odpadach | Wniosek o wydanie (lub zmianę) zezwolenia na zbieranie albo przetwarzanie odpadów, razem z załącznikami – w wersji, która zostanie złożona w urzędzie. Masy odpadów w operacie muszą być zgodne z wnioskiem; jeżeli wniosek jest jeszcze w przygotowaniu, proszę o wersję roboczą z tą informacją. |
| `operat.rodzaj_zezwolenia` | Rodzaj zezwolenia | pytanie w e-mailu | tak |  | art. 41 ust. 1 i art. 42 ust. 4b ustawy o odpadach | Jakiego zezwolenia dotyczy wniosek: na zbieranie odpadów, na przetwarzanie odpadów, czy pozwolenia na wytwarzanie odpadów uwzględniającego także ich zbieranie lub przetwarzanie. |
| `operat.organ_wlasciwy` | Organ właściwy do wydania zezwolenia | pytanie w e-mailu | tak |  | art. 42 ust. 4b pkt 1 lit. a i b ustawy o odpadach | Do jakiego urzędu zostanie złożony wniosek o zezwolenie: urząd marszałkowski, regionalny dyrektor ochrony środowiska czy starostwo powiatowe (od tego zależy, kto może wykonać operat). |
| `operat.zzr_zdr` | Zakład o zwiększonym lub dużym ryzyku wystąpienia poważnej awarii (ZZR/ZDR) | pytanie w e-mailu | tak |  | art. 41a ust. 8 pkt 1 ustawy o odpadach | Czy zakład jest zakładem o zwiększonym albo dużym ryzyku wystąpienia poważnej awarii przemysłowej (ZZR lub ZDR – zgłoszony do komendanta wojewódzkiego PSP i wojewódzkiego inspektora ochrony środowiska)? |
| `odpady.wykaz` | Wykaz odpadów | tabela Excel | tak |  | art. 43 ust. 1 pkt 2 i pkt 4 lit. a–b (ust. 2 pkt 2 i pkt 5 lit. a–b) ustawy o odpadach; § 4 rozp. 2020 | Wykaz wszystkich odpadów objętych wnioskiem – w załączonej tabeli Excel: kod i nazwa odpadu, postać (stałe czy ciekłe), największa masa magazynowana w tym samym czasie i masa w ciągu roku (w Mg) oraz miejsce i sposób magazynowania (luzem, w kontenerach, big-bagach, beczkach itp.). Jeżeli ten sam odpad leży w kilku miejscach – osobny wiersz dla każdego miejsca. |
| `odpady.masa_laczna_chwilowa` | Maksymalna łączna masa odpadów magazynowanych w tym samym czasie | tabela Excel | tak |  | art. 43 ust. 1 pkt 4 lit. b (ust. 2 pkt 5 lit. b) ustawy o odpadach | Największa łączna masa wszystkich odpadów, które mogą być magazynowane w tym samym czasie (w Mg) – tak jak we wniosku o zezwolenie. |
| `odpady.masa_laczna_roczna` | Maksymalna łączna masa odpadów magazynowanych w ciągu roku | tabela Excel | tak |  | art. 43 ust. 1 pkt 4 lit. b (ust. 2 pkt 5 lit. b) ustawy o odpadach | Największa łączna masa wszystkich odpadów, które mogą być magazynowane w ciągu roku (w Mg) – tak jak we wniosku o zezwolenie. |
| `odpady.masa_max_z_wymiarow` | Największa masa odpadów wynikająca z wymiarów miejsc magazynowania | tabela Excel | tak |  | art. 43 ust. 1 pkt 4 lit. c (ust. 2 pkt 5 lit. c) ustawy o odpadach | Największa masa odpadów, jaka fizycznie zmieści się w tym samym czasie w miejscach magazynowania (wynikająca z ich wymiarów), w Mg – wartość podana we wniosku o zezwolenie. |
| `odpady.pojemnosc_calkowita` | Całkowita pojemność miejsc magazynowania | tabela Excel | tak |  | art. 43 ust. 1 pkt 4 lit. d (ust. 2 pkt 5 lit. d) ustawy o odpadach | Całkowita pojemność instalacji, budynku lub innego miejsca magazynowania odpadów wyrażona w Mg – wartość podana we wniosku o zezwolenie. |
| `miejsca.wykaz` | Miejsca magazynowania odpadów | tabela Excel | tak |  | § 5–19 rozp. 2020 | Wykaz miejsc magazynowania odpadów – w załączonej tabeli Excel: oznaczenie miejsca (takie samo jak w wykazie odpadów i na planie), czy jest w budynku, czy poza budynkiem (plac, wiata), kondygnacja, powierzchnia w m2, sposób magazynowania, największa wysokość składowania w m i czy miejsce jest chronione urządzeniami gaśniczymi. |
| `miejsca.sasiedztwo` | Sąsiedztwo stref z odpadami (budynki, strefy, granice) | uzupełnia autor | tak |  | § 19 rozp. 2020 |  |
| `budynki.wykaz` | Budynki na terenie zakładu | tabela Excel | tak |  | § 5–7 i § 19 rozp. 2020 | Wykaz budynków na terenie zakładu – w załączonej tabeli Excel: nazwa, powierzchnia zabudowy, wysokość, liczba kondygnacji, konstrukcja (np. stalowa, żelbetowa, murowana), przeznaczenie. Jeżeli są dostępne – dane z projektu budowlanego albo z ostatniego przeglądu budynku. |
| `budynki.rzuty` | Rzuty budynków | dokument | tak |  | § 5–7 rozp. 2020 (część graficzna operatu) | Rzut każdej kondygnacji budynków, w których są magazynowane lub przetwarzane odpady, z wymiarami – najlepiej plik DWG albo PDF wygenerowany z programu CAD (nie skan). |
| `teren.plan_zagospodarowania` | Plan zagospodarowania terenu | dokument | tak |  | § 8–19 i § 43 rozp. 2020 (część graficzna operatu) | Mapa lub plan zagospodarowania terenu zakładu z zaznaczonymi budynkami, miejscami magazynowania odpadów, drogami i granicami działki – najlepiej DWG albo PDF z programu CAD; jeżeli jest tylko mapa do celów projektowych lub zrzut z geoportalu, też proszę o przesłanie. |
| `urzadzenia.ssp` | System sygnalizacji pożarowej | pytanie w e-mailu | tak |  | § 34 rozp. 2020 | Czy w budynkach jest system sygnalizacji pożarowej (czujki, centrala), a jeżeli tak – czy jest połączony z monitoringiem do straży pożarnej? |
| `urzadzenia.ssp_protokol` | Protokół z przeglądu systemu sygnalizacji pożarowej | dokument | tak | w budynkach jest system sygnalizacji pożarowej | § 34 rozp. 2020 | Proszę o protokół z ostatniego przeglądu systemu sygnalizacji pożarowej. |
| `urzadzenia.stale_gasnicze` | Stałe i półstałe urządzenia gaśnicze | pytanie w e-mailu | tak | miejsca magazynowania odpadów są chronione urządzeniami gaśniczymi | § 35–36 rozp. 2020 | Rodzaj urządzeń gaśniczych chroniących miejsca magazynowania odpadów (np. tryskacze, zraszacze, instalacja pianowa, działka wodne). |
| `urzadzenia.stale_gasnicze_protokol` | Protokół z przeglądu urządzeń gaśniczych | dokument | tak | miejsca magazynowania odpadów są chronione urządzeniami gaśniczymi | § 35–36 rozp. 2020 | Proszę o protokół z ostatniego przeglądu urządzeń gaśniczych chroniących miejsca magazynowania odpadów. |
| `urzadzenia.oddymianie` | Urządzenia oddymiające | pytanie w e-mailu | tak | odpady są magazynowane w budynku | § 37 rozp. 2020 | Klapy dymowe lub inne urządzenia oddymiające nad miejscami magazynowania odpadów: czy są, a jeżeli tak – czy otwierają się samoczynnie (od czujek), czy tylko ręcznie? |
| `urzadzenia.hydranty_wewnetrzne` | Hydranty wewnętrzne | pytanie w e-mailu | tak | odpady są magazynowane w budynku | § 19 rozp. MSWiA z dnia 7 czerwca 2010 r. (stosowany na podstawie § 3 rozp. 2020) | Czy w pomieszczeniach z odpadami są hydranty wewnętrzne (szafki hydrantowe z wężem)? |
| `urzadzenia.hydranty_wewnetrzne_opis` | Liczba i średnica hydrantów wewnętrznych | pytanie w e-mailu | tak | odpady są magazynowane w budynku i są hydranty wewnętrzne | § 19 rozp. MSWiA z dnia 7 czerwca 2010 r. (stosowany na podstawie § 3 rozp. 2020) | Ile jest hydrantów wewnętrznych i jakiej są średnicy (25 czy 52)? |
| `instalacje.wylacznik_pradu` | Przeciwpożarowy wyłącznik prądu | pytanie w e-mailu | tak | odpady są magazynowane w budynku | § 4 ust. 2 pkt 2 rozp. MSWiA z dnia 7 czerwca 2010 r. (wyłącznik wg warunków technicznych) | Czy jest przeciwpożarowy wyłącznik prądu? Jeżeli go nie ma – którym wyłącznikiem (np. głównym w rozdzielni) można całkowicie odłączyć napięcie w pomieszczeniach z odpadami? |
| `instalacje.wylacznik_pradu_miejsce` | Miejsce wyłącznika prądu na planie | dokument | tak | odpady są magazynowane w budynku | § 4 ust. 2 pkt 2 rozp. MSWiA z dnia 7 czerwca 2010 r. (wyłącznik wg warunków technicznych) | Proszę zaznaczyć na planie zagospodarowania terenu (może być odręcznie), gdzie jest przeciwpożarowy wyłącznik prądu, a jeżeli go nie ma – wyłącznik, którym można odłączyć napięcie w pomieszczeniach z odpadami. |
| `instalacje.elektryczna` | Instalacja elektryczna w pomieszczeniach z odpadami | pytanie w e-mailu | tak | odpady są magazynowane w budynku | art. 62 ust. 1 pkt 2 Prawa budowlanego (kontrola instalacji elektrycznej co najmniej raz na 5 lat) | Instalacja elektryczna w pomieszczeniach z odpadami: czy jest, a jeżeli tak – czy jest sprawna i używana? |
| `instalacje.elektryczna_protokol` | Protokół z pomiarów instalacji elektrycznej | dokument | tak | odpady są magazynowane w budynku i w pomieszczeniach z odpadami jest instalacja elektryczna | art. 62 ust. 1 pkt 2 Prawa budowlanego (kontrola instalacji elektrycznej co najmniej raz na 5 lat) | Proszę o protokół z ostatnich pomiarów instalacji elektrycznej. |
| `instalacje.odgromowa` | Instalacja odgromowa | pytanie w e-mailu | tak | odpady są magazynowane w budynku | art. 62 ust. 1 pkt 2 Prawa budowlanego (kontrola instalacji piorunochronnej co najmniej raz na 5 lat) | Instalacja odgromowa (piorunochronna) na obiektach z odpadami: czy jest, a jeżeli tak – czy jest sprawna? |
| `instalacje.odgromowa_protokol` | Protokół z pomiarów instalacji odgromowej | dokument | tak | odpady są magazynowane w budynku i na obiektach z odpadami jest instalacja odgromowa | art. 62 ust. 1 pkt 2 Prawa budowlanego (kontrola instalacji piorunochronnej co najmniej raz na 5 lat) | Proszę o protokół z ostatnich pomiarów instalacji odgromowej. |
| `woda.zrodla` | Zaopatrzenie w wodę do zewnętrznego gaszenia pożaru | tabela Excel | tak |  | § 41–42 rozp. 2020 | Źródła wody do gaszenia pożaru – w załączonej tabeli Excel: hydranty zewnętrzne (z wydajnością z ostatniego pomiaru), zbiorniki przeciwpożarowe (pojemność), stawy lub inne źródła oraz ich odległość od miejsc magazynowania odpadów. |
| `woda.protokol_hydrantow` | Protokół z badania wydajności hydrantów zewnętrznych | dokument | tak | są hydranty zewnętrzne | § 41–42 rozp. 2020 | Proszę o protokół z ostatniego badania wydajności hydrantów zewnętrznych. |
| `gasnice.wykaz` | Gaśnice i punkty sprzętu gaśniczego | tabela Excel | tak |  | § 38 rozp. 2020 | Gaśnice i inny sprzęt gaśniczy (koce gaśnicze, gaśnice przewoźne) – w załączonej tabeli Excel: rodzaj (np. GP-6x ABC, GT-5, AF-25), liczba i miejsce. Może być kopia ostatniego protokołu z przeglądu gaśnic. |
| `dojazd.drogi_pozarowe` | Drogi pożarowe i dojazd | pytanie w e-mailu | tak |  | § 43 rozp. 2020 | Którędy straż pożarna dojedzie do miejsc magazynowania odpadów: wjazdy na teren zakładu, utwardzone drogi wewnętrzne (szerokość, nawierzchnia) – najlepiej zaznaczone na planie zagospodarowania terenu. |
| `ciekle.sposob_magazynowania` | Sposób magazynowania odpadów ciekłych palnych | pytanie w e-mailu | tak | w zakładzie są magazynowane odpady ciekłe palne | § 20–27 rozp. 2020 | W czym i gdzie są magazynowane odpady ciekłe (np. oleje, emulsje, rozpuszczalniki): beczki, mauzery (IBC), zbiorniki – ich pojemność i liczba, czy są na placu, pod wiatą, w budynku, czy w wydzielonym magazynie. |
| `ciekle.rozlewisko` | Rozwiązanie ograniczające rozlewisko | pytanie w e-mailu | tak | w zakładzie są magazynowane odpady ciekłe palne | § 28–32 rozp. 2020 | Czym jest zabezpieczony wyciek odpadów ciekłych: wanny wychwytowe, taca, obwałowanie, krawężnik, studzienka – z wymiarami (długość, szerokość, wysokość krawędzi) albo pojemnością. |
| `samonagrzewanie.zabezpieczenie` | Zabezpieczenie odpadów samonagrzewających się | pytanie w e-mailu | tak | w zakładzie są magazynowane odpady, które mogą ulegać samonagrzewaniu | § 40 rozp. 2020 | Jak zakład zapobiega samonagrzewaniu się odpadów: czy jest mierzona temperatura pryzm (czym i jak często), jak długo odpady leżą na placu, czy są przerzucane? |
| `samonagrzewanie.instrukcja` | Instrukcja postępowania z odpadami samonagrzewającymi się | dokument | tak | w zakładzie są magazynowane odpady, które mogą ulegać samonagrzewaniu | § 40 rozp. 2020 | Proszę o kopię instrukcji postępowania z odpadami samonagrzewającymi się, jeżeli zakład ją ma (a jeżeli nie ma – o informację o tym). |
| `organizacja.ibp` | Instrukcja bezpieczeństwa pożarowego | pytanie w e-mailu | tak |  | § 39 rozp. 2020 | Czy zakład ma instrukcję bezpieczeństwa pożarowego? |
| `organizacja.ibp_kopia` | Kopia instrukcji bezpieczeństwa pożarowego | dokument | tak | zakład ma instrukcję bezpieczeństwa pożarowego | § 39 rozp. 2020 | Proszę o kopię instrukcji bezpieczeństwa pożarowego (lub informację, kiedy była ostatnio aktualizowana). |
| `organizacja.godziny_pracy` | Godziny pracy zakładu | pytanie w e-mailu | tak |  | § 35 ust. 1 rozp. 2020 (stała obsługa urządzeń) | W jakich godzinach pracuje zakład (zmiany, weekendy)? |
| `organizacja.liczba_osob` | Liczba osób przebywających jednocześnie na terenie | pytanie w e-mailu | tak |  | § 35 ust. 1 rozp. 2020 (stała obsługa urządzeń) | Ile osób jednocześnie przebywa na terenie zakładu? |
| `organizacja.dozor` | Ochrona lub dozór poza godzinami pracy | pytanie w e-mailu | tak |  | § 35 ust. 1 rozp. 2020 (stała obsługa urządzeń) | Czy poza godzinami pracy jest ochrona lub dozór? |
| `uzytkownik.stan_prawny_wt` | Stan prawny warunków technicznych (WT 2026 / WT 2002) | uzupełnia autor | tak |  | § 393–394 WT 2026 (Dz. U. z 2026 r. poz. 1579) |  |
| `uzytkownik.autor` | Autor opracowania | uzupełnia autor | tak |  |  |  |
| `uzytkownik.osoba_podpisujaca` | Osoba podpisująca (tytuł, nr uprawnień) | uzupełnia autor | tak |  | art. 42 ust. 4b pkt 1 ustawy o odpadach |  |
| `wizja.zdjecia` | Zdjęcia z wizji lokalnej | wizja lokalna | tak |  |  |  |
| `wizja.najblizsza_jrg` | Najbliższa jednostka ratowniczo-gaśnicza i odległość | wizja lokalna | tak |  |  |  |
| `aktualizacja.zmiany` | Zmiany od poprzedniego opracowania | pytanie w e-mailu | tak | opracowanie jest aktualizacją poprzedniego |  | Co zmieniło się od poprzedniego operatu: nowe lub usunięte rodzaje odpadów, zmiany mas, nowe miejsca magazynowania, przebudowy budynków, nowe urządzenia przeciwpożarowe, zmiana sposobu magazynowania. |

## Kolumny tabel

### `odpady.wykaz` – Wykaz odpadów

Wiersz identyfikują kolumny: kod, miejsce.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `kod` | Kod odpadu | tekst |  |  | tak |
| `nazwa` | Nazwa odpadu | tekst |  |  | tak |
| `postac` | Postać | wybor |  | stałe / ciekłe | tak |
| `palne` | Palny (P) / niepalny (N) | wybor |  | P / N | nie |
| `masa_chwilowa` | Masa magazynowana w tym samym czasie | liczba | Mg |  | tak |
| `masa_roczna` | Masa w ciągu roku | liczba | Mg |  | tak |
| `miejsce` | Miejsce magazynowania (oznaczenie) | tekst |  |  | tak |
| `sposob` | Sposób magazynowania | tekst |  |  | tak |
| `samonagrzewanie` | Może się samonagrzewać | tak_nie |  |  | nie |

### `miejsca.wykaz` – Miejsca magazynowania odpadów

Wiersz identyfikują kolumny: oznaczenie.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `oznaczenie` | Oznaczenie miejsca | tekst |  |  | tak |
| `polozenie` | Położenie | wybor |  | budynek / poza_budynkiem | tak |
| `kondygnacja` | Kondygnacja (1 = parter) | liczba |  |  | tak |
| `powierzchnia` | Powierzchnia | liczba | m2 |  | tak |
| `grupa_tworzywa` | Odpady z tworzyw sztucznych lub gumy | tak_nie |  |  | nie |
| `ochrona` | Urządzenia gaśnicze | wybor |  | brak / polstale / stale_samoczynne | tak |
| `woda_par41` | Woda do celów ppoż. zgodnie z § 41 ust. 1 i 3 (przy urządzeniu półstałym) | tak_nie |  |  | nie |
| `droga_pozarowa_dwustronna` | Droga pożarowa z dwóch stron strefy | tak_nie |  |  | nie |
| `szerokosc_strefy` | Szerokość strefy | liczba | m |  | nie |
| `sekcja_max_powierzchnia` | Największa powierzchnia sekcji magazynowej | liczba | m2 |  | nie |
| `droga_wzdluz_zaladunku` | Droga pożarowa wzdłuż boku załadunku sekcji | tak_nie |  |  | nie |
| `droga_przeciwlegly_bok` | Droga pożarowa także wzdłuż boku przeciwległego do załadunku | tak_nie |  |  | nie |
| `dostep_z_dwoch_bokow` | Dostęp do sekcji z dwóch przeciwległych boków | tak_nie |  |  | nie |
| `rozpietosc_sekcji` | Rozpiętość sekcji w głąb od załadunku | liczba | m |  | nie |
| `oddzielenie` | Oddzielenie sekcji | wybor |  | sciana / pas | nie |
| `kontenery_stalowe` | Odpady w kontenerach stalowych | tak_nie |  |  | nie |
| `szerokosc_pasa` | Szerokość pasa wolnego terenu | liczba | m |  | nie |
| `sposob` | Sposób magazynowania | wybor |  | stosy / pryzmy / kontenery / big_bag / inne | tak |
| `stabilne_skupisko` | Stabilne skupisko (zbelowane lub w opakowaniach) | tak_nie |  |  | nie |
| `wysokosc_skladowania` | Największa wysokość składowania | liczba | m |  | tak |
| `odleglosc_od_przekrycia` | Odległość od przekrycia dachu lub sufitu | liczba | m |  | nie |
| `masa_odpadow` | Masa odpadów palnych w miejscu | liczba | Mg |  | nie |
| `objetosc_odpadow` | Objętość odpadów palnych w miejscu | liczba | m3 |  | nie |
| `odleglosc_granica` | Odległość od granicy działki | liczba | m |  | nie |
| `sciana_od_granicy` | Ściana oddzielenia od strony granicy | tak_nie |  |  | nie |
| `odleglosc_las` | Odległość od lasu | liczba | m |  | nie |
| `q` | Gęstość obciążenia ogniowego strefy | liczba | MJ/m2 |  | nie |

### `miejsca.sasiedztwo` – Sąsiedztwo stref z odpadami (budynki, strefy, granice)

Wiersz identyfikują kolumny: miejsce, obiekt.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `miejsce` | Miejsce magazynowania | tekst |  |  | nie |
| `obiekt` | Sąsiedni obiekt | tekst |  |  | nie |
| `typ` | Rodzaj sąsiada | wybor |  | ZL / IN / PM / strefa_odpadow | nie |
| `q` | Gęstość obciążenia ogniowego sąsiada | liczba | MJ/m2 |  | nie |
| `odleglosc` | Odległość | liczba | m |  | nie |

### `budynki.wykaz` – Budynki na terenie zakładu

Wiersz identyfikują kolumny: nazwa.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `nazwa` | Nazwa budynku | tekst |  |  | tak |
| `powierzchnia` | Powierzchnia zabudowy | liczba | m2 |  | tak |
| `wysokosc` | Wysokość | liczba | m |  | tak |
| `kondygnacje` | Liczba kondygnacji nadziemnych | liczba |  |  | tak |
| `konstrukcja` | Konstrukcja | tekst |  |  | tak |
| `przeznaczenie` | Przeznaczenie | tekst |  |  | tak |
| `kategoria` | Kategoria zagrożenia | wybor |  | ZL / PM / IN | nie |
| `strefy_pozarowe` | Strefy pożarowe | tekst |  |  | nie |

### `woda.zrodla` – Zaopatrzenie w wodę do zewnętrznego gaszenia pożaru

Wiersz identyfikują kolumny: rodzaj, oznaczenie.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `rodzaj` | Rodzaj źródła | wybor |  | hydrant zewnętrzny / zbiornik przeciwpożarowy / naturalne źródło wody / inne | tak |
| `oznaczenie` | Oznaczenie lub położenie | tekst |  |  | tak |
| `wydajnosc` | Wydajność | liczba | dm3/s |  | tak |
| `pojemnosc` | Pojemność | liczba | m3 |  | tak |
| `odleglosc` | Odległość od miejsca magazynowania | liczba | m |  | tak |

### `gasnice.wykaz` – Gaśnice i punkty sprzętu gaśniczego

Wiersz identyfikują kolumny: rodzaj, miejsce.

| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |
|---|---|---|---|---|---|
| `rodzaj` | Rodzaj gaśnicy lub sprzętu | tekst |  |  | tak |
| `liczba` | Liczba | liczba | szt. |  | tak |
| `miejsce` | Miejsce | tekst |  |  | tak |
