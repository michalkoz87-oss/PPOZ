import copy

import openpyxl
import pytest

from conftest import TERAZ, odczyt_wniosku
from zlecenia import karta as K
from zlecenia.excel import BladTabeli, utworz_tabele, wczytaj_tabele
from zlecenia.odczyt import zastosuj_odczyt


def _arkusz(wb, poczatek):
    pasujace = [ws for ws in wb.worksheets if ws.title.lower().startswith(poczatek.lower())]
    assert len(pasujace) == 1, [ws.title for ws in wb.worksheets]
    return pasujace[0]


def _naglowki(ws):
    return [c.value for c in ws[1] if c.value is not None]


def _kolumna(ws, poczatek_naglowka):
    for c in ws[1]:
        if c.value and str(c.value).startswith(poczatek_naglowka):
            return c.column
    raise AssertionError(f"brak kolumny {poczatek_naglowka}: {_naglowki(ws)}")


def _wiersz_z(ws, kolumna, wartosc):
    for r in range(2, ws.max_row + 1):
        if ws.cell(r, kolumna).value == wartosc:
            return r
    raise AssertionError(f"brak wiersza z {wartosc}")


def _po_wniosku(karta):
    zastosuj_odczyt(karta, odczyt_wniosku(), teraz=TERAZ)
    return karta


def test_nazwa_pliku_i_wersje(katalog_zlecenia, karta_operat):
    p1 = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    p2 = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    assert p1.parent == katalog_zlecenia / "02 dla kontrahenta"
    assert p1.name == "Zakład Przykładowy – dane do operatu v1.xlsx"
    assert p2.name == "Zakład Przykładowy – dane do operatu v2.xlsx"


def test_tabela_operatu_arkusze(katalog_zlecenia, karta_operat):
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    tytuly = [ws.title for ws in wb.worksheets]
    assert tytuly[:2] == ["Informacje", "Dane ogólne"]
    assert {"Wykaz odpadów", "Miejsca magazynowania odpadów"} <= set(tytuly)
    assert all(len(t) <= 31 for t in tytuly)
    assert wb["_mapa"].sheet_state == "hidden"
    assert [ws.sheet_state for ws in wb.worksheets if ws.title != "_mapa"] == ["visible"] * (len(tytuly) - 1)


def test_naglowki_z_jednostka_i_lista_wyboru(katalog_zlecenia, karta_operat):
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    ws = _arkusz(wb, "Wykaz odpadów")
    assert "Masa magazynowana w tym samym czasie (Mg)" in _naglowki(ws)
    listy = [dv.formula1 for dv in ws.data_validations.dataValidation]
    assert '"stałe,ciekłe"' in listy
    assert '"P,N"' not in listy and "Palny" not in " ".join(_naglowki(ws))   # palność ustala autor


def test_tylko_kolumny_dla_kontrahenta(katalog_zlecenia, karta_operat):
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    naglowki = " ".join(_naglowki(_arkusz(wb, "Miejsca magazynowania")))
    assert "Gęstość obciążenia ogniowego" not in naglowki and "Odległość od lasu" not in naglowki
    assert "Oznaczenie miejsca" in naglowki and "Największa wysokość składowania (m)" in naglowki


def test_bez_pozycji_spoza_excela(katalog_zlecenia, karta_operat):
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    tytuly = " ".join(ws.title for ws in wb.worksheets)
    assert "Sąsiedztwo" not in tytuly
    ogolne = [c.value for c in _arkusz(wb, "Dane ogólne")["A"]][1:]
    assert ogolne == ["odpady.masa_laczna_chwilowa", "odpady.masa_laczna_roczna", "odpady.masa_max_z_wymiarow",
                      "odpady.pojemnosc_calkowita"]


def test_wypelnienie_wstepne(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    ws = _arkusz(wb, "Wykaz odpadów")
    kody = [ws.cell(r, _kolumna(ws, "Kod odpadu")).value for r in range(2, ws.max_row + 1)]
    assert [k for k in kody if k] == ["15 01 01", "15 01 02", "13 02 05*"]
    og = _arkusz(wb, "Dane ogólne")
    r = _wiersz_z(og, 1, "odpady.masa_laczna_chwilowa")
    assert og.cell(r, _kolumna(og, "Wartość")).value == 13


def test_obieg_zwrotny(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    kod, masa = _kolumna(ws, "Kod odpadu"), _kolumna(ws, "Masa magazynowana w tym samym czasie")
    ws.cell(_wiersz_z(ws, kod, "15 01 02"), masa).value = "2,5"
    nowy = ws.max_row + 1
    for naglowek, v in (("Kod odpadu", 200139), ("Nazwa odpadu", "Tworzywa sztuczne"), ("Postać", "stałe"),
                        ("Masa magazynowana", 1), ("Masa w ciągu roku", 50),
                        ("Miejsce magazynowania", "MM3")):
        ws.cell(nowy, _kolumna(ws, naglowek)).value = v
    og = _arkusz(wb, "Dane ogólne")
    og.cell(_wiersz_z(og, 1, "odpady.masa_laczna_roczna"), _kolumna(og, "Wartość")).value = 9010
    wb.save(plik)

    zmienione = wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert {"odpady.wykaz", "odpady.masa_laczna_roczna"} <= set(zmienione)
    wiersze = karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]
    w0102 = next(w for w in wiersze if w["klucz"] == ["15 01 02", "MM1"])
    assert w0102["stan"] == "sprzeczne" and w0102["warianty"][1]["dane"]["masa_chwilowa"] == 2.5
    assert w0102["warianty"][1]["zrodlo"] == "K"
    nowy_w = next(w for w in wiersze if w["klucz"] == ["20 01 39", "MM3"])
    assert nowy_w["zrodlo"] == "K" and nowy_w["stan"] == "otrzymano"
    w0101 = next(w for w in wiersze if w["klucz"] == ["15 01 01", "MM1"])
    assert w0101["stan"] == "otrzymano" and w0101["potwierdzenia"] == []  # nietknięty wiersz nie potwierdza
    roczna = karta_operat["pozycje"]["odpady.masa_laczna_roczna"]
    assert (roczna["wartosc"], roczna["zrodlo"]) == (9010, "K")
    dok = karta_operat["dokumenty"][-1]
    assert (dok["rodzaj"], dok["przeczytany"]) == ("tabela_kontrahenta", True)


def test_puste_wiersze_pominiete(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    for r, (kod, miejsce) in ((2, ("150101", "MM1")), (5, ("150102", "MM1"))):
        ws.cell(r, _kolumna(ws, "Kod odpadu")).value = kod
        ws.cell(r, _kolumna(ws, "Miejsce magazynowania")).value = miejsce
    ws.cell(4, _kolumna(ws, "Nazwa odpadu")).value = "   "
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert [w["klucz"] for w in karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]] == \
        [["15 01 01", "MM1"], ["15 01 02", "MM1"]]


def test_zmieniona_nazwa_arkusza_dziala(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    ws.title = "Nasze odpady"
    ws.cell(2, _kolumna(ws, "Kod odpadu")).value = "15 01 01"
    ws.cell(2, _kolumna(ws, "Miejsce magazynowania")).value = "MM1"
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert len(karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]) == 1


def test_przestawione_arkusze_rozpoznane_po_naglowkach(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    wb.move_sheet(ws, offset=3)
    ws.cell(2, _kolumna(ws, "Kod odpadu")).value = "15 01 01"
    ws.cell(2, _kolumna(ws, "Miejsce magazynowania")).value = "MM1"
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert len(karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]) == 1


def test_brak_mapy_blad_bez_zapisu(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    del wb["_mapa"]
    wb.save(plik)
    przed = copy.deepcopy(karta_operat)
    with pytest.raises(BladTabeli, match="Brak arkusza _mapa"):
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert karta_operat == przed


def test_bledne_wartosci_wszystkie_w_komunikacie_bez_zapisu(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    ws.cell(2, _kolumna(ws, "Kod odpadu")).value = "15 01"
    ws.cell(2, _kolumna(ws, "Miejsce magazynowania")).value = "MM1"
    ws.cell(3, _kolumna(ws, "Kod odpadu")).value = "15 01 02"
    ws.cell(3, _kolumna(ws, "Miejsce magazynowania")).value = "MM1"
    ws.cell(3, _kolumna(ws, "Masa magazynowana")).value = "dużo"
    ws.cell(4, _kolumna(ws, "Nazwa odpadu")).value = "bez kodu"
    wb.save(plik)
    przed = copy.deepcopy(karta_operat)
    with pytest.raises(BladTabeli) as e:
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    komunikat = str(e.value)
    assert "wiersz 2" in komunikat and "wiersz 3" in komunikat and "wiersz 4" in komunikat
    assert karta_operat == przed
    assert not (katalog_zlecenia / "pliki" / plik.name).exists()


def test_zmienione_naglowki_blad(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    for ws in wb.worksheets:
        if ws.title == "Wykaz odpadów":
            ws.cell(1, 1).value = "Coś innego"
    wb.save(plik)
    with pytest.raises(BladTabeli, match="Wykaz odpadów"):
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)


def test_kod_z_utraconym_zerem(katalog_zlecenia, karta_operat):
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    ws.cell(2, _kolumna(ws, "Kod odpadu")).value = 20104
    ws.cell(2, _kolumna(ws, "Miejsce magazynowania")).value = "MM1"
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert karta_operat["pozycje"]["odpady.wykaz"]["wiersze"][0]["klucz"][0] == "02 01 04"


# --- tryb aktualizacji ----------------------------------------------------------------------------

def test_aktualizacja_kolumny_podwojone(katalog_zlecenia, karta_operat_aktualizacja):
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat_aktualizacja, katalog_zlecenia, teraz=TERAZ))
    ws = _arkusz(wb, "Wykaz odpadów")
    naglowki = _naglowki(ws)
    assert "Masa magazynowana w tym samym czasie (Mg) – wg opracowania z 10.05.2023" in naglowki
    assert "Masa magazynowana w tym samym czasie (Mg) – stan obecny" in naglowki
    wg = _kolumna(ws, "Masa magazynowana w tym samym czasie (Mg) – wg")
    ob = _kolumna(ws, "Masa magazynowana w tym samym czasie (Mg) – stan")
    r = _wiersz_z(ws, _kolumna(ws, "Kod odpadu"), "15 01 01")
    assert ws.cell(r, wg).value == 7 and ws.cell(r, ob).value is None
    assert ws.protection.sheet and ws.cell(r, wg).protection.locked and not ws.cell(r, ob).protection.locked


def test_aktualizacja_puste_stan_obecny_potwierdza(katalog_zlecenia, karta_operat_aktualizacja):
    k = karta_operat_aktualizacja
    plik = utworz_tabele(k, katalog_zlecenia, teraz=TERAZ)
    wczytaj_tabele(k, katalog_zlecenia, plik, teraz=TERAZ)
    assert [w["stan"] for w in k["pozycje"]["odpady.wykaz"]["wiersze"]] == ["otrzymano", "otrzymano"]
    assert k["pozycje"]["odpady.masa_laczna_chwilowa"]["stan"] == "otrzymano"


def test_aktualizacja_zmiana_daje_sprzeczne(katalog_zlecenia, karta_operat_aktualizacja):
    k = karta_operat_aktualizacja
    plik = utworz_tabele(k, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    r = _wiersz_z(ws, _kolumna(ws, "Kod odpadu"), "15 01 01")
    ws.cell(r, _kolumna(ws, "Masa magazynowana w tym samym czasie (Mg) – stan")).value = 11
    og = _arkusz(wb, "Dane ogólne")
    og.cell(_wiersz_z(og, 1, "odpady.masa_laczna_chwilowa"), _kolumna(og, "Wartość – stan")).value = 13
    wb.save(plik)
    wczytaj_tabele(k, katalog_zlecenia, plik, teraz=TERAZ)
    wiersze = {tuple(w["klucz"]): w for w in k["pozycje"]["odpady.wykaz"]["wiersze"]}
    assert wiersze[("15 01 01", "MM1")]["stan"] == "sprzeczne"
    assert wiersze[("15 01 01", "MM1")]["warianty"][1]["dane"]["masa_chwilowa"] == 11
    assert wiersze[("15 01 02", "MM1")]["stan"] == "otrzymano"
    assert k["pozycje"]["odpady.masa_laczna_chwilowa"]["stan"] == "sprzeczne"


def test_wiersz_nie_dotyczy_nie_trafia_do_tabeli_a_wiersz_bez_miejsca_wraca(katalog_zlecenia, karta_operat):
    from zlecenia import karta as K
    _po_wniosku(karta_operat)
    K.nie_dotyczy_wiersza(karta_operat, "odpady.wykaz", ["15 01 02", "MM1"], uzasadnienie="x", teraz=TERAZ)
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    kod = _kolumna(ws, "Kod odpadu")
    kody = [ws.cell(r, kod).value for r in range(2, ws.max_row + 1)]
    assert [x for x in kody if x] == ["15 01 01", "13 02 05*"]
    nowy = ws.max_row + 1
    ws.cell(nowy, kod).value = "170101"
    ws.cell(nowy, _kolumna(ws, "Masa magazynowana")).value = 1
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    klucze = [w["klucz"] for w in karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]]
    assert ["17 01 01", None] in klucze


def test_jednostka_w_komorce(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    kod, masa = _kolumna(ws, "Kod odpadu"), _kolumna(ws, "Masa magazynowana w tym samym czasie")
    ws.cell(_wiersz_z(ws, kod, "15 01 02"), masa).value = "2500 kg"
    ws.cell(_wiersz_z(ws, kod, "15 01 01"), masa).value = "7 m3"
    wb.save(plik)
    with pytest.raises(BladTabeli, match="m3"):
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    ws.cell(_wiersz_z(ws, kod, "15 01 01"), masa).value = "7 t"
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    wiersze = karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]
    w0102 = next(w for w in wiersze if w["klucz"] == ["15 01 02", "MM1"])
    assert w0102["warianty"][-1]["dane"]["masa_chwilowa"] == 2.5
    w0101 = next(w for w in wiersze if w["klucz"] == ["15 01 01", "MM1"])
    assert w0101["stan"] == "otrzymano"


# --- nietknięte komórki wypełnione wstępnie nie są odpowiedzią kontrahenta (I2) --------------------

def _drugi_dokument(karta, katalog):
    from conftest import zarejestruj
    d02 = zarejestruj(karta, katalog, "wykaz.pdf", rodzaj="wykaz_odpadow")
    zastosuj_odczyt(karta, {
        "dokument": d02, "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None, "data_dokumentu": None,
        "uwagi_jakosci": [],
        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": 15, "jednostka": "Mg", "strona": 1,
                      "pewnosc": "wysoka"},
                     {"pozycja": "odpady.masa_laczna_roczna", "wartosc": "9.000", "jednostka": "Mg", "strona": 1,
                      "pewnosc": "wysoka"}],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 8}}]}, teraz=TERAZ)


def test_nietknieta_tabela_nie_potwierdza_i_nie_dodaje_wariantow(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    _drugi_dokument(karta_operat, katalog_zlecenia)
    przed = copy.deepcopy(karta_operat["pozycje"])
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    assert wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ) == []
    po = karta_operat["pozycje"]
    for id in ("odpady.masa_laczna_chwilowa", "odpady.masa_laczna_roczna", "odpady.wykaz"):
        assert {k: v for k, v in po[id].items() if k != "historia"} == \
            {k: v for k, v in przed[id].items() if k != "historia"}, id
    assert po["odpady.masa_laczna_roczna"]["stan"] == "niepewne"


def test_sprzeczne_dane_nie_sa_wypelniane(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    _drugi_dokument(karta_operat, katalog_zlecenia)
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    og = _arkusz(wb, "Dane ogólne")
    assert og.cell(_wiersz_z(og, 1, "odpady.masa_laczna_chwilowa"), _kolumna(og, "Wartość")).value is None
    ws = _arkusz(wb, "Wykaz odpadów")
    r = _wiersz_z(ws, _kolumna(ws, "Kod odpadu"), "15 01 01")
    assert ws.cell(r, _kolumna(ws, "Masa magazynowana w tym samym czasie")).value is None
    assert ws.cell(r, _kolumna(ws, "Masa w ciągu roku")).value == 2000


def test_odpowiedz_na_sprzecznosc_i_zmiana_jednej_kolumny(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    _drugi_dokument(karta_operat, katalog_zlecenia)
    plik = utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ)
    wb = openpyxl.load_workbook(plik)
    ws = _arkusz(wb, "Wykaz odpadów")
    kod, masa = _kolumna(ws, "Kod odpadu"), _kolumna(ws, "Masa magazynowana w tym samym czasie")
    ws.cell(_wiersz_z(ws, kod, "15 01 01"), masa).value = 8
    ws.cell(_wiersz_z(ws, kod, "15 01 02"), masa).value = 2.5
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    wiersze = {w["klucz"][0]: w for w in karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]}
    assert [v["dane"]["masa_chwilowa"] for v in wiersze["15 01 01"]["warianty"]] == [7, 8, 8]
    w0102 = wiersze["15 01 02"]
    assert w0102["stan"] == "sprzeczne" and K.kolumny_sprzeczne(w0102) == ["masa_chwilowa"]
    assert w0102["warianty"][-1]["dane"].get("nazwa") is None


# --- dane poza mapą tabeli nie mogą przepaść po cichu (I10) ---------------------------------------

def _tabela_po_wniosku(katalog, karta):
    _po_wniosku(karta)
    plik = utworz_tabele(karta, katalog, teraz=TERAZ)
    return plik, openpyxl.load_workbook(plik)


def test_dodatkowy_arkusz_z_danymi_blad(katalog_zlecenia, karta_operat):
    plik, wb = _tabela_po_wniosku(katalog_zlecenia, karta_operat)
    wb.create_sheet("Pusty")
    wb.create_sheet("Moje dane")["B3"] = "20 01 39 – 5 Mg"
    wb.save(plik)
    przed = copy.deepcopy(karta_operat)
    with pytest.raises(BladTabeli, match="Moje dane") as e:
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    assert "Pusty" not in str(e.value)
    assert karta_operat == przed


def test_skopiowany_arkusz_blad(katalog_zlecenia, karta_operat):
    plik, wb = _tabela_po_wniosku(katalog_zlecenia, karta_operat)
    kopia = wb.copy_worksheet(_arkusz(wb, "Wykaz odpadów"))
    kopia.title = "Odpady cd"
    wb.save(plik)
    with pytest.raises(BladTabeli, match="Odpady cd"):
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)


@pytest.mark.parametrize("naglowek", ["Uwagi", None])
def test_dodatkowa_kolumna_z_danymi_blad(katalog_zlecenia, karta_operat, naglowek):
    plik, wb = _tabela_po_wniosku(katalog_zlecenia, karta_operat)
    ws = _arkusz(wb, "Wykaz odpadów")
    kolumna = ws.max_column + 2
    ws.cell(1, kolumna).value = naglowek
    ws.cell(3, kolumna).value = "magazyn zewnętrzny"
    wb.save(plik)
    with pytest.raises(BladTabeli, match="magazyn zewnętrzny|spoza tabeli"):
        wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)


def test_zmieniona_jednostka_w_arkuszu_ogolnym(katalog_zlecenia, karta_operat):
    plik, wb = _tabela_po_wniosku(katalog_zlecenia, karta_operat)
    og = _arkusz(wb, "Dane ogólne")
    r = _wiersz_z(og, 1, "odpady.masa_laczna_roczna")
    og.cell(r, _kolumna(og, "Wartość")).value = 9000
    og.cell(r, _kolumna(og, "Jednostka")).value = "kg"
    wb.save(plik)
    wczytaj_tabele(karta_operat, katalog_zlecenia, plik, teraz=TERAZ)
    rec = karta_operat["pozycje"]["odpady.masa_laczna_roczna"]
    assert (rec["wartosc"], rec["jednostka"]) == (9.0, "Mg")


def test_wiersz_niejednoznaczny_nie_trafia_do_tabeli(katalog_zlecenia, karta_operat):
    _po_wniosku(karta_operat)
    for miejsce, masa in (("MM3", 3), (None, 10)):
        K.dodaj_wiersz(karta_operat, "odpady.wykaz", {"kod": "15 01 01", "miejsce": miejsce, "masa_chwilowa": masa},
                       klucz=["kod", "miejsce"], zrodlo="K", dokument="D01", strona=2, teraz=TERAZ)
    assert K.znajdz_wiersz(karta_operat["pozycje"]["odpady.wykaz"], ["15 01 01", None]).get("niejednoznaczny")
    wb = openpyxl.load_workbook(utworz_tabele(karta_operat, katalog_zlecenia, teraz=TERAZ))
    ws = _arkusz(wb, "Wykaz odpadów")
    kod = _kolumna(ws, "Kod odpadu")
    assert [ws.cell(r, kod).value for r in range(2, ws.max_row + 1)].count("15 01 01") == 2
