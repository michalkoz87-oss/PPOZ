from conftest import TERAZ, nowa_karta_operatu, zarejestruj
from zlecenia import karta as K
from zlecenia.kontrole import Wynik, uruchom_kontrole
from zlecenia.odczyt import zastosuj_odczyt
from zlecenia.stan import SEKCJE, generuj_stan_prac

ROZP = "§ 8 rozp. MSWiA z 19.02.2020 (Dz. U. z 2020 r. poz. 296)"


def _stan(karta, kontrole=None):
    if kontrole is None:
        kontrole = uruchom_kontrole(karta, teraz=TERAZ)
    return generuj_stan_prac(karta, kontrole)


def _sekcja(md: str, tytul: str) -> str:
    poczatek = md.index(f"\n## {tytul}\n") + len(f"\n## {tytul}\n")
    koniec = md.find("\n## ", poczatek)
    return md[poczatek:] if koniec == -1 else md[poczatek:koniec]


def _drugi_dokument(karta, katalog, *, masa_laczna=15, masa_wiersza=8):
    """Wykaz odpadów (D02) z inną masą łączną i inną masą w wierszu 15 01 01 / MM1 niż wniosek."""
    zarejestruj(karta, katalog, "wykaz.pdf", rodzaj="wykaz_odpadow")
    zastosuj_odczyt(karta, {
        "dokument": "D02", "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None, "data_dokumentu": None,
        "uwagi_jakosci": [],
        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": masa_laczna, "jednostka": "Mg",
                      "strona": 1, "pewnosc": "wysoka"}],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": masa_wiersza}}],
    }, teraz=TERAZ)


def test_sekcje_obecne_w_kolejnosci(karta_operat_po_wniosku):
    md = _stan(karta_operat_po_wniosku)
    assert md.startswith("# Stan prac – Operat przeciwpożarowy – Zakład Przykładowy sp. z o.o.\n")
    pozycje = [md.index(f"\n## {s}\n") for s in SEKCJE]
    assert pozycje == sorted(pozycje)
    assert SEKCJE == ("Metryka", "Decyzje użytkownika", "Przyjęte dane", "Otwarte: braki", "Otwarte: sprzeczności",
                      "Otwarte: do potwierdzenia", "Do ustalenia przez autora", "Wyniki kontroli")


def test_metryka_z_dokumentami(karta_operat_po_wniosku):
    sekcja = _sekcja(_stan(karta_operat_po_wniosku), "Metryka")
    assert "Zakład Przykładowy sp. z o.o." in sekcja and "/2026/Przykładowy/operat" in sekcja
    assert "| D01 | wniosek.pdf | wniosek_o_zezwolenie | 10.12.2026 |" in sekcja


def test_sprzecznosc_pokazuje_obie_wartosci_z_dokumentami(karta_operat_po_wniosku, katalog_zlecenia):
    _drugi_dokument(karta_operat_po_wniosku, katalog_zlecenia)
    sekcja = _sekcja(_stan(karta_operat_po_wniosku), "Otwarte: sprzeczności")
    assert "`odpady.masa_laczna_chwilowa`" in sekcja
    assert "1. 13 Mg [P] – wniosek.pdf, s. 3" in sekcja
    assert "2. 15 Mg [P] – wykaz.pdf, s. 1" in sekcja


def test_sprzeczny_wiersz_pokazuje_rozne_kolumny(karta_operat_po_wniosku, katalog_zlecenia):
    _drugi_dokument(karta_operat_po_wniosku, katalog_zlecenia)
    sekcja = _sekcja(_stan(karta_operat_po_wniosku), "Otwarte: sprzeczności")
    assert "wiersz 15 01 01 / MM1" in sekcja
    assert "1. Masa magazynowana w tym samym czasie (Mg): 7 [P] – wniosek.pdf, s. 2" in sekcja
    assert "2. Masa magazynowana w tym samym czasie (Mg): 8 [P] – wykaz.pdf, s. 1" in sekcja
    assert "--wiersz" in sekcja


def test_przyjete_dane_ze_zrodlem(karta_operat_po_wniosku):
    sekcja = _sekcja(_stan(karta_operat_po_wniosku), "Przyjęte dane")
    assert "- Rodzaj zezwolenia (`operat.rodzaj_zezwolenia`): zbieranie [P] – wniosek.pdf, s. 1" in sekcja
    assert ("- Maksymalna łączna masa odpadów magazynowanych w tym samym czasie (`odpady.masa_laczna_chwilowa`): "
            "13 Mg [P] – wniosek.pdf, s. 3") in sekcja
    assert "| 15 01 01 | Opakowania z papieru i tektury |" in sekcja
    assert "| 2 000 |" in sekcja and "[P] wniosek.pdf, s. 2 |" in sekcja


def test_braki_i_do_ustalenia_przez_autora(karta_operat_po_wniosku):
    md = _stan(karta_operat_po_wniosku)
    braki, autor = _sekcja(md, "Otwarte: braki"), _sekcja(md, "Do ustalenia przez autora")
    assert "`budynki.rzuty`" in braki and "`operat.rodzaj_zezwolenia`" not in braki
    assert "`wizja.najblizsza_jrg`" not in braki and "`uzytkownik.stan_prawny_wt`" not in braki
    assert "`wizja.najblizsza_jrg`" in autor and "`uzytkownik.stan_prawny_wt`" in autor
    assert "`miejsca.sasiedztwo`" in autor


def test_brak_warunkowy_ma_warunek():
    md = _stan(nowa_karta_operatu())
    braki = _sekcja(md, "Otwarte: braki")
    linia = next(l for l in braki.splitlines() if "`ciekle.rozlewisko`" in l)
    assert "o ile w zakładzie są magazynowane odpady ciekłe palne" in linia


def test_decyzje_uzytkownika(karta_operat_po_wniosku, katalog_zlecenia):
    karta = karta_operat_po_wniosku
    _drugi_dokument(karta, katalog_zlecenia)
    K.decyzja(karta, "odpady.masa_laczna_chwilowa", wariant=2, uzasadnienie="wykaz aktualniejszy", teraz=TERAZ)
    K.decyzja_wiersza(karta, "odpady.wykaz", ["15 01 01", "MM1"], wariant=1, uzasadnienie="zgodnie z wnioskiem",
                      teraz=TERAZ)
    K.nie_dotyczy(karta, "samonagrzewanie.zabezpieczenie", uzasadnienie="brak odpadów samonagrzewających się",
                  teraz=TERAZ)
    md = _stan(karta)
    decyzje = _sekcja(md, "Decyzje użytkownika")
    assert "`odpady.masa_laczna_chwilowa`): 15 Mg – wykaz aktualniejszy" in decyzje
    assert "wiersz 15 01 01 / MM1: wariant z wniosek.pdf – zgodnie z wnioskiem" in decyzje
    assert "`samonagrzewanie.zabezpieczenie`): nie dotyczy – brak odpadów samonagrzewających się" in decyzje
    assert "(brak)" in _sekcja(md, "Otwarte: sprzeczności")
    assert "15 Mg [P] – wykaz.pdf, s. 1 (decyzja)" in _sekcja(md, "Przyjęte dane")


def test_do_potwierdzenia_w_aktualizacji(karta_operat_aktualizacja):
    sekcja = _sekcja(_stan(karta_operat_aktualizacja), "Otwarte: do potwierdzenia")
    assert "`odpady.masa_laczna_chwilowa`): 9 Mg [P] – operat 2023.pdf, s. 4" in sekcja
    assert "wiersz 15 01 01 / MM1" in sekcja and "wiersz 15 01 02 / MM1" in sekcja


def test_wyniki_kontroli_grupowane(karta_operat_po_wniosku):
    kontrole = [
        Wynik("§ 8", ROZP, "miejsca.wykaz", "przekroczenie", "MM1: powierzchnia 2500 m2 > 2000 m2", 2500, 2000),
        Wynik("§ 17", ROZP, "miejsca.wykaz", "brak_danych", "MM1: brak: wysokosc_skladowania"),
        Wynik("§ 12", ROZP, "miejsca.wykaz", "zgodne", "MM2: rozpiętość 8 m ≤ 10 m"),
    ]
    sekcja = _sekcja(_stan(karta_operat_po_wniosku, kontrole), "Wyniki kontroli")
    assert "Zgodne: 1." in sekcja
    przekroczenia = sekcja.index("### Przekroczenia")
    brak = sekcja.index("### Brak danych")
    assert przekroczenia < sekcja.index("MM1: powierzchnia 2500 m2 > 2000 m2") < brak
    assert "- § 17 (`miejsca.wykaz`): MM1: brak: wysokosc_skladowania" in sekcja
    assert "rozpiętość 8 m" not in sekcja


def test_puste_sekcje():
    md = _stan(nowa_karta_operatu(), [])
    for tytul in ("Decyzje użytkownika", "Przyjęte dane", "Otwarte: sprzeczności", "Otwarte: do potwierdzenia",
                  "Wyniki kontroli"):
        assert _sekcja(md, tytul).strip() == "(brak)", tytul


def test_wiersz_nie_dotyczy_w_decyzjach_i_klucz_bez_miejsca(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.nie_dotyczy_wiersza(k, "odpady.wykaz", ["15 01 02", "MM1"], uzasadnienie="nieprzyjmowany", teraz=TERAZ)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "17 01 01", "miejsce": None, "masa_chwilowa": 1},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, pewnosc="niska", teraz=TERAZ)
    md = _stan(k)
    assert "wiersz 15 01 02 / MM1: nie dotyczy – nieprzyjmowany" in _sekcja(md, "Decyzje użytkownika")
    assert "15 01 02" not in _sekcja(md, "Przyjęte dane")
    assert "wiersz 17 01 01 / –" in _sekcja(md, "Otwarte: do potwierdzenia") and "None" not in md


def test_pozycja_dokumentu_pokazuje_pliki(karta_operat_po_wniosku, katalog_zlecenia):
    k = karta_operat_po_wniosku
    for nazwa in ("rzut parteru.pdf", "rzut piętra.pdf"):
        d = zarejestruj(k, katalog_zlecenia, nazwa, rodzaj="rzut")
        zastosuj_odczyt(k, {"dokument": d, "rodzaj": "rzut", "nazwa_zakladu": None, "data_dokumentu": None,
                            "uwagi_jakosci": [], "wartosci": [], "wiersze": []}, teraz=TERAZ)
    przyjete = _sekcja(_stan(k), "Przyjęte dane")
    assert "- Rzuty budynków (`budynki.rzuty`): rzut parteru.pdf, rzut piętra.pdf" in przyjete


def test_aktualizacja_zmiana_oznaczona(karta_operat_aktualizacja, katalog_zlecenia):
    k = karta_operat_aktualizacja
    zarejestruj(k, katalog_zlecenia, "odp.txt", rodzaj="odpowiedz_email")
    zastosuj_odczyt(k, {"dokument": "D02", "rodzaj": "odpowiedz_email", "nazwa_zakladu": None,
                        "data_dokumentu": None, "uwagi_jakosci": [],
                        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": 12, "jednostka": "Mg",
                                      "strona": None, "pewnosc": "wysoka"}], "wiersze": []}, teraz=TERAZ)
    sekcja = _sekcja(_stan(k), "Otwarte: sprzeczności")
    assert "(`odpady.masa_laczna_chwilowa`) – zmiana względem poprzedniego opracowania" in sekcja


def test_metryka_z_pozycji_uzytkownika(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.ustaw_wartosc(k, "uzytkownik.autor", "mgr inż. A. Przykładowy", jednostka=None, zrodlo="Z", dokument=None,
                    strona=None, autor="uzytkownik", teraz=TERAZ)
    metryka = _sekcja(_stan(k), "Metryka")
    assert "Autor: mgr inż. A. Przykładowy;" in metryka


def test_poprzednie_opracowanie_bez_pliku():
    k = nowa_karta_operatu(tryb="aktualizacja")
    k["metryka"]["poprzednie_opracowanie"] = {"dokument": None, "data": "2023-05-10"}
    metryka = _sekcja(_stan(k, []), "Metryka")
    assert "- Poprzednie opracowanie: z 10.05.2023 (plik niezarejestrowany)" in metryka


def test_poprzednie_opracowanie_bez_daty(karta_operat_aktualizacja):
    karta_operat_aktualizacja["metryka"]["poprzednie_opracowanie"]["data"] = None
    metryka = _sekcja(_stan(karta_operat_aktualizacja, []), "Metryka")
    assert "- Poprzednie opracowanie: operat 2023.pdf (data nieustalona)" in metryka


def test_wiersz_niejednoznaczny_z_poleceniem(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": "MM2", "masa_chwilowa": 1},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": None, "masa_chwilowa": 3},
                   klucz=["kod", "miejsce"], zrodlo="K", dokument="D01", strona=3, teraz=TERAZ)
    sekcja = _sekcja(_stan(k), "Otwarte: do potwierdzenia")
    linia = next(l for l in sekcja.splitlines() if "15 01 02 / –" in l)
    assert "kilka pasujących wierszy" in linia and "ustaw" in linia and "nie-dotyczy" in linia


def test_uwagi_do_dokumentow_z_numerami(karta_operat_po_wniosku):
    tekst = generuj_stan_prac(karta_operat_po_wniosku, uruchom_kontrole(karta_operat_po_wniosku, teraz=TERAZ))
    assert "- D01/1 wniosek.pdf: Brak podpisu i daty na stronie tytułowej wniosku. (do kontrahenta)" in tekst


def test_wpis_autora_w_decyzjach_i_oznaczony_w_przyjetych_danych(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "N"}, zrodlo="O",
                        uzasadnienie="ocena autora", teraz=TERAZ)
    md = _stan(k)
    decyzje = _sekcja(md, "Decyzje użytkownika")
    assert ("- Wykaz odpadów (`odpady.wykaz`), wiersz 15 01 01 / MM1: Palny (P) / niepalny (N) = N [O] – ocena autora "
            "(w dokumentach: P – wniosek.pdf)") in decyzje
    wiersz = next(l for l in _sekcja(md, "Przyjęte dane").splitlines() if l.startswith("| 15 01 01 |"))
    assert "| N [O] |" in wiersz
