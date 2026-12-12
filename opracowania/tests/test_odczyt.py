import copy
import unicodedata

import jsonschema
import pymupdf
import pytest

from conftest import TERAZ, nowa_karta_operatu, odczyt_wniosku, zarejestruj
from zlecenia import karta as K
from zlecenia.odczyt import (RODZAJE_DOKUMENTOW, dodaj_dokument, przygotuj_do_odczytu, zastosuj_odczyt,
                             zrodlo_dla)


def _odczyt(dokument, rodzaj, wartosci=(), wiersze=(), uwagi=()):
    return {"dokument": dokument, "rodzaj": rodzaj, "nazwa_zakladu": None, "data_dokumentu": None,
            "wartosci": list(wartosci), "wiersze": list(wiersze), "uwagi_jakosci": list(uwagi)}


def _wiersz_odpadu(kod, masa="7", miejsce="MM1"):
    return {"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
            "dane": {"kod": kod, "nazwa": "Opakowania z papieru i tektury", "postac": "stałe", "palne": "P",
                     "masa_chwilowa": masa, "masa_roczna": "2000", "miejsce": miejsce}}


# --- rejestr dokumentów ---------------------------------------------------------------------------

def test_dodaj_dokument_nfc(tmp_path):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    nazwa_nfd = unicodedata.normalize("NFD", "Wniosek_zezwolenie_Łąkowa_źródło.pdf")
    assert nazwa_nfd != unicodedata.normalize("NFC", nazwa_nfd)
    id = zarejestruj(karta, katalog, nazwa_nfd)
    assert id == "D01"
    pliki = [p.name for p in (katalog / "pliki").iterdir()]
    assert pliki == [unicodedata.normalize("NFC", nazwa_nfd)]
    dok = karta["dokumenty"][0]
    assert dok["nazwa"] == unicodedata.normalize("NFC", nazwa_nfd)
    assert dok["przeczytany"] is False and dok["rodzaj"] is None
    K.waliduj(karta)


def test_ten_sam_plik_dwa_razy_jedno_id(tmp_path):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    a = zarejestruj(karta, katalog, "rzut.pdf", tresc=b"%PDF rzut")
    b = zarejestruj(karta, katalog, "rzut-kopia.pdf", tresc=b"%PDF rzut")
    assert a == b == "D01" and len(karta["dokumenty"]) == 1


def test_rozne_pliki_ta_sama_nazwa(tmp_path):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    a = zarejestruj(karta, katalog, "rzut.pdf", tresc=b"pierwszy")
    b = zarejestruj(karta, katalog, "rzut.pdf", tresc=b"drugi")
    assert (a, b) == ("D01", "D02")
    assert len(list((katalog / "pliki").iterdir())) == 2
    assert (katalog / karta["dokumenty"][0]["plik"]).read_bytes() == b"pierwszy"
    assert (katalog / karta["dokumenty"][1]["plik"]).read_bytes() == b"drugi"


def test_zly_rodzaj_dokumentu(tmp_path):
    with pytest.raises(ValueError):
        zarejestruj(nowa_karta_operatu(), tmp_path / "zlecenie", "x.pdf", rodzaj="faktura")


def test_zrodlo_z_rodzaju():
    assert [zrodlo_dla(r) for r in ("badanie", "odpowiedz_email", "tabela_kontrahenta", "wizja", "rzut",
                                     "poprzednie_opracowanie")] == ["B", "K", "K", "I", "P", "P"]
    assert set(RODZAJE_DOKUMENTOW) >= {"wniosek_o_zezwolenie", "inne"}


# --- przygotowanie do odczytu ---------------------------------------------------------------------

def test_przygotuj_pdf_z_tekstem(tmp_path, pdf_z_tekstem):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    id = dodaj_dokument(karta, katalog, pdf_z_tekstem, skad="test", data_otrzymania="2026-12-10")
    wynik = przygotuj_do_odczytu(karta, katalog)
    assert [w["dokument"] for w in wynik] == [id]
    assert "Wniosek o wydanie zezwolenia" in wynik[0]["tekst"]
    assert (katalog / "odczyt" / f"{id}.txt").read_text("utf-8") == wynik[0]["tekst"]
    assert wynik[0]["obrazy"] == []
    assert not list((katalog / "odczyt").glob("*.jpg"))


def test_przygotuj_skan_daje_obrazy(tmp_path, pdf_bez_tekstu):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    dodaj_dokument(karta, katalog, pdf_bez_tekstu, skad="test", data_otrzymania="2026-12-10")
    wynik = przygotuj_do_odczytu(karta, katalog)
    obrazy = wynik[0]["obrazy"]
    assert len(obrazy) >= 1
    for o in obrazy:
        pix = pymupdf.Pixmap(o)
        assert max(pix.width, pix.height) <= 2200


def test_przygotuj_pomija_przeczytane(tmp_path, pdf_z_tekstem):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    dodaj_dokument(karta, katalog, pdf_z_tekstem, skad="test", data_otrzymania="2026-12-10")
    karta["dokumenty"][0]["przeczytany"] = True
    assert przygotuj_do_odczytu(karta, katalog) == []


def test_przygotuj_xlsx_jako_tsv(tmp_path):
    import openpyxl
    plik = tmp_path / "zrodla" / "odpady.xlsx"
    plik.parent.mkdir(parents=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Odpady"
    ws.append(["Kod", "Masa"])
    ws.append(["15 01 01", 7])
    wb.save(plik)
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    dodaj_dokument(karta, katalog, plik, skad="test", data_otrzymania="2026-12-10")
    tekst = przygotuj_do_odczytu(karta, katalog)[0]["tekst"]
    assert "Odpady" in tekst and "15 01 01\t7" in tekst


def test_przygotuj_docx(tmp_path):
    import docx
    plik = tmp_path / "zrodla" / "opis.docx"
    plik.parent.mkdir(parents=True)
    d = docx.Document()
    d.add_paragraph("Opis procesu: rozdrabnianie i belowanie.")
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Prasa", "2 szt."
    d.save(plik)
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    dodaj_dokument(karta, katalog, plik, skad="test", data_otrzymania="2026-12-10")
    tekst = przygotuj_do_odczytu(karta, katalog)[0]["tekst"]
    assert "rozdrabnianie i belowanie" in tekst and "Prasa\t2 szt." in tekst


# --- zastosowanie odczytu -------------------------------------------------------------------------

def test_zastosuj_odczyt_wniosku(karta_operat):
    zmienione = zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    assert set(zmienione) == {"odpady.wykaz", "odpady.masa_laczna_chwilowa", "operat.rodzaj_zezwolenia",
                              "operat.wniosek"}
    wiersze = karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]
    assert [w["dane"]["kod"] for w in wiersze] == ["15 01 01", "15 01 02", "13 02 05*"]
    assert all(w["zrodlo"] == "P" and w["dokument"] == "D01" for w in wiersze)
    assert wiersze[0]["dane"]["masa_roczna"] == 2000.0 and wiersze[1]["dane"]["masa_chwilowa"] == 2.0
    masa = karta_operat["pozycje"]["odpady.masa_laczna_chwilowa"]
    assert (masa["wartosc"], masa["jednostka"], masa["stan"]) == (13.0, "Mg", "otrzymano")
    dok = karta_operat["dokumenty"][0]
    assert dok["przeczytany"] is True
    assert (dok["nazwa_zakladu"], dok["data_dokumentu"]) == ("Zakład Przykładowy sp. z o.o.", "2026-10-15")
    assert dok["uwagi_jakosci"] == [{"opis": "Brak podpisu i daty na stronie tytułowej wniosku.",
                                     "do_kontrahenta": True}]
    K.waliduj(karta_operat)


def test_odczyt_dwa_razy_bez_zmian(karta_operat):
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    zmienione = zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    assert zmienione == []
    poz = karta_operat["pozycje"]
    assert len(poz["odpady.wykaz"]["wiersze"]) == 3
    assert all(p["stan"] != "sprzeczne" for p in poz.values())
    assert all(w["stan"] != "sprzeczne" for w in poz["odpady.wykaz"]["wiersze"])


def test_ten_sam_odpad_rozny_zapis_kodu_jeden_wiersz(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "wykaz.pdf", rodzaj="wykaz_odpadow")
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[_wiersz_odpadu("150101")]),
                    teraz=TERAZ)
    zastosuj_odczyt(karta_operat, _odczyt(d02, "wykaz_odpadow", wiersze=[_wiersz_odpadu("15.01.01")]),
                    teraz=TERAZ)
    wiersze = karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]
    assert len(wiersze) == 1
    assert wiersze[0]["stan"] == "otrzymano" and wiersze[0]["potwierdzenia"] == [d02]


def test_rozna_masa_daje_sprzecznosc(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "wykaz.pdf", rodzaj="wykaz_odpadow")
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[_wiersz_odpadu("150101", "7")]),
                    teraz=TERAZ)
    zmienione = zastosuj_odczyt(karta_operat, _odczyt(d02, "wykaz_odpadow",
                                                      wiersze=[_wiersz_odpadu("150101", "9")]), teraz=TERAZ)
    assert zmienione == ["odpady.wykaz"]
    assert karta_operat["pozycje"]["odpady.wykaz"]["wiersze"][0]["stan"] == "sprzeczne"


def test_poprzednie_opracowanie_do_potwierdzenia(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "operat_2023.pdf", rodzaj="poprzednie_opracowanie")
    odczyt = _odczyt(d02, "poprzednie_opracowanie", wiersze=[_wiersz_odpadu("150101")],
                     wartosci=[{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": 10, "jednostka": "Mg",
                                "strona": 5, "pewnosc": "wysoka", "cytat": None}])
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    poz = karta_operat["pozycje"]
    assert poz["odpady.masa_laczna_chwilowa"]["stan"] == "do_potwierdzenia"
    assert poz["odpady.masa_laczna_chwilowa"]["zrodlo"] == "P"
    assert poz["odpady.wykaz"]["wiersze"][0]["stan"] == "do_potwierdzenia"


def test_zrodlo_k_z_odpowiedzi_email(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "odpowiedz.eml", rodzaj="odpowiedz_email")
    zastosuj_odczyt(karta_operat, _odczyt(d02, "odpowiedz_email", wartosci=[
        {"pozycja": "operat.zzr_zdr", "wartosc": "nie", "jednostka": None, "strona": None, "pewnosc": "wysoka"}]),
        teraz=TERAZ)
    assert karta_operat["pozycje"]["operat.zzr_zdr"]["zrodlo"] == "K"


def test_liczba_dwuznaczna_niepewna(karta_operat):
    odczyt = _odczyt("D01", "wniosek_o_zezwolenie", wartosci=[
        {"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": "500,000", "jednostka": "Mg", "strona": 3,
         "pewnosc": "wysoka", "cytat": "500,000 Mg"}])
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    rec = karta_operat["pozycje"]["odpady.masa_laczna_chwilowa"]
    assert rec["stan"] == "niepewne" and rec["pewnosc"] == "niska"


def test_liczba_dwuznaczna_w_wierszu_niepewna(karta_operat):
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[_wiersz_odpadu("150101", "1.500")]),
                    teraz=TERAZ)
    assert karta_operat["pozycje"]["odpady.wykaz"]["wiersze"][0]["stan"] == "niepewne"


def test_jednostka_przeliczana_na_wymagana(karta_operat):
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wartosci=[
        {"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": "13 000", "jednostka": "kg", "strona": 3,
         "pewnosc": "wysoka"}]), teraz=TERAZ)
    rec = karta_operat["pozycje"]["odpady.masa_laczna_chwilowa"]
    assert (rec["wartosc"], rec["jednostka"]) == (13.0, "Mg")


def test_opcja_spoza_listy_niepewna(karta_operat):
    w = _wiersz_odpadu("150101")
    w["dane"]["postac"] = "półciekłe"
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[w]), teraz=TERAZ)
    assert karta_operat["pozycje"]["odpady.wykaz"]["wiersze"][0]["stan"] == "niepewne"


def test_odczyt_zly_format_odrzucony(karta_operat):
    przed = copy.deepcopy(karta_operat)
    zly = odczyt_wniosku()
    zly["wiersze"][0]["pewnosc"] = "pewna"
    with pytest.raises(jsonschema.ValidationError):
        zastosuj_odczyt(karta_operat, zly, teraz=TERAZ)
    assert karta_operat == przed


@pytest.mark.parametrize("zepsuj", [
    lambda o: o["wartosci"].append({"pozycja": "odpady.nie_ma_takiej", "wartosc": 1, "jednostka": None,
                                    "strona": None, "pewnosc": "wysoka"}),
    lambda o: o["wiersze"][2]["dane"].update(kolor="zielony"),
    lambda o: o["wiersze"][2]["dane"].update(masa_chwilowa="dużo"),
    lambda o: o["wiersze"][2]["dane"].update(kod="13 02"),
    lambda o: o.update(dokument="D07"),
    lambda o: o["wartosci"][0].update(jednostka="m3"),
])
def test_bledny_odczyt_nie_zmienia_karty(karta_operat, zepsuj):
    przed = copy.deepcopy(karta_operat)
    zly = odczyt_wniosku()
    zepsuj(zly)
    with pytest.raises(ValueError):
        zastosuj_odczyt(karta_operat, zly, teraz=TERAZ)
    assert karta_operat == przed


def test_karta_po_wniosku(karta_operat_po_wniosku, katalog_zlecenia):
    assert K.wczytaj(katalog_zlecenia) == karta_operat_po_wniosku


def test_tak_nie_zapisywane_jako_bool(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "tabela.xlsx", rodzaj="tabela_kontrahenta")
    wiersz = _wiersz_odpadu("150101")
    wiersz["dane"]["samonagrzewanie"] = "Tak"
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[wiersz], wartosci=[
        {"pozycja": "operat.zzr_zdr", "wartosc": False, "jednostka": None, "strona": 1, "pewnosc": "wysoka"}]),
        teraz=TERAZ)
    zastosuj_odczyt(karta_operat, _odczyt(d02, "tabela_kontrahenta", wartosci=[
        {"pozycja": "operat.zzr_zdr", "wartosc": "nie", "jednostka": None, "strona": None, "pewnosc": "wysoka"}]),
        teraz=TERAZ)
    poz = karta_operat["pozycje"]
    assert poz["operat.zzr_zdr"]["wartosc"] is False and poz["operat.zzr_zdr"]["stan"] == "otrzymano"
    assert poz["operat.zzr_zdr"]["potwierdzenia"] == [d02]
    assert poz["odpady.wykaz"]["wiersze"][0]["dane"]["samonagrzewanie"] is True


def test_tak_nie_nierozpoznane_niska_pewnosc(karta_operat):
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wartosci=[
        {"pozycja": "operat.zzr_zdr", "wartosc": "chyba nie", "jednostka": None, "strona": 1, "pewnosc": "wysoka"}]),
        teraz=TERAZ)
    rec = karta_operat["pozycje"]["operat.zzr_zdr"]
    assert rec["wartosc"] == "chyba nie" and rec["stan"] == "niepewne"


# --- ponowny odczyt dokumentu, wykaz bez miejsc ---------------------------------------------------

def test_ponowny_odczyt_poprawia_wartosc_i_usuwa_znikniete_wiersze(karta_operat):
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    poprawiony = odczyt_wniosku()
    poprawiony["wartosci"] = [w for w in poprawiony["wartosci"] if w["pozycja"] == "odpady.masa_laczna_chwilowa"]
    poprawiony["wartosci"][0]["wartosc"] = 14
    poprawiony["wiersze"] = poprawiony["wiersze"][:2]
    zmienione = zastosuj_odczyt(karta_operat, poprawiony, teraz=TERAZ)
    poz = karta_operat["pozycje"]
    assert set(zmienione) == {"odpady.masa_laczna_chwilowa", "odpady.wykaz", "operat.rodzaj_zezwolenia"}
    masa = poz["odpady.masa_laczna_chwilowa"]
    assert (masa["stan"], masa["wartosc"], masa["warianty"]) == ("otrzymano", 14.0, [])
    assert [w["dane"]["kod"] for w in poz["odpady.wykaz"]["wiersze"]] == ["15 01 01", "15 01 02"]
    assert poz["operat.rodzaj_zezwolenia"]["stan"] == "brak"
    K.waliduj(karta_operat)


def test_wykaz_bez_miejsc_przyjety(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "wykaz.pdf", rodzaj="wykaz_odpadow")
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[_wiersz_odpadu("150101")]),
                    teraz=TERAZ)
    zastosuj_odczyt(karta_operat, _odczyt(d02, "wykaz_odpadow", wiersze=[_wiersz_odpadu("150101", miejsce=None),
                                                                         _wiersz_odpadu("170101", miejsce="")]),
                    teraz=TERAZ)
    wiersze = karta_operat["pozycje"]["odpady.wykaz"]["wiersze"]
    assert [w["klucz"] for w in wiersze] == [["15 01 01", "MM1"], ["17 01 01", None]]
    assert wiersze[0]["potwierdzenia"] == [d02]
    K.waliduj(karta_operat)


def test_jednostka_w_tekscie_wartosci_i_wiersza(karta_operat):
    wiersz = _wiersz_odpadu("150101", masa="1500 kg")
    zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[wiersz], wartosci=[
        {"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": "1500 kg", "jednostka": None, "strona": 3,
         "pewnosc": "wysoka"}]), teraz=TERAZ)
    rec = karta_operat["pozycje"]["odpady.masa_laczna_chwilowa"]
    assert (rec["wartosc"], rec["jednostka"]) == (1.5, "Mg")
    assert karta_operat["pozycje"]["odpady.wykaz"]["wiersze"][0]["dane"]["masa_chwilowa"] == 1.5


def test_niezgodna_jednostka_w_wierszu_odrzuca_odczyt(karta_operat):
    przed = copy.deepcopy(karta_operat)
    with pytest.raises(ValueError, match="m3"):
        zastosuj_odczyt(karta_operat, _odczyt("D01", "wniosek_o_zezwolenie",
                                              wiersze=[_wiersz_odpadu("150101", masa="5 m3")]), teraz=TERAZ)
    assert karta_operat == przed


# --- dokument startowy zalicza swoją pozycję (I5) -------------------------------------------------

def test_wniosek_zalicza_pozycje_wniosku(karta_operat):
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    rec = karta_operat["pozycje"]["operat.wniosek"]
    assert (rec["stan"], rec["dokument"]) == ("otrzymano", "D01")


def test_kilka_rzutow_nie_jest_sprzecznoscia(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "rzut parteru.pdf", rodzaj="rzut")
    d03 = zarejestruj(karta_operat, katalog_zlecenia, "rzut piętra.pdf", rodzaj="rzut")
    zastosuj_odczyt(karta_operat, _odczyt(d02, "rzut"), teraz=TERAZ)
    zastosuj_odczyt(karta_operat, _odczyt(d03, "rzut", wartosci=[
        {"pozycja": "budynki.rzuty", "wartosc": "rzut piętra.pdf", "jednostka": None, "strona": 1,
         "pewnosc": "wysoka"}]), teraz=TERAZ)
    rec = karta_operat["pozycje"]["budynki.rzuty"]
    assert (rec["stan"], rec["dokument"], rec["potwierdzenia"]) == ("otrzymano", d02, [d03])


# --- metryka: poprzednie opracowanie (I9) ---------------------------------------------------------

def test_odczyt_poprzedniego_opracowania_ustawia_metryke(karta_operat, katalog_zlecenia):
    d02 = zarejestruj(karta_operat, katalog_zlecenia, "operat 2023.pdf", rodzaj="poprzednie_opracowanie")
    odczyt = _odczyt(d02, "poprzednie_opracowanie")
    odczyt["data_dokumentu"] = "2023-05-10"
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    assert karta_operat["metryka"]["poprzednie_opracowanie"] == {"dokument": d02, "data": "2023-05-10"}
    d03 = zarejestruj(karta_operat, katalog_zlecenia, "operat 2020.pdf", rodzaj="poprzednie_opracowanie")
    odczyt = _odczyt(d03, "poprzednie_opracowanie")
    odczyt["data_dokumentu"] = "2020-01-01"
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    assert karta_operat["metryka"]["poprzednie_opracowanie"]["dokument"] == d02


@pytest.mark.parametrize("nazwa, tresc", [("uszkodzony.pdf", b"%PDF-1.7 to nie jest PDF"),
                                          ("uszkodzony.xlsx", b"PK\x03\x04 nie arkusz"),
                                          ("uszkodzony.docx", b"nie docx"),
                                          ("uszkodzony.jpg", b"nie obraz")])
def test_przygotuj_uszkodzony_plik_nie_blokuje_innych(tmp_path, pdf_z_tekstem, nazwa, tresc):
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    zly = zarejestruj(karta, katalog, nazwa, tresc=tresc)
    dobry = dodaj_dokument(karta, katalog, pdf_z_tekstem, skad="test", data_otrzymania="2026-12-10")
    wynik = {w["dokument"]: w for w in przygotuj_do_odczytu(karta, katalog)}
    assert "Wniosek o wydanie zezwolenia" in wynik[dobry]["tekst"]
    assert wynik[zly]["tekst"] == "" and "nie da się otworzyć" in wynik[zly]["uwaga"]


def test_zrodlo_przy_wartosci_i_wierszu_zastepuje_rodzaj(karta_operat):
    wartosc = {"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": "13", "jednostka": "Mg", "strona": 1,
               "pewnosc": "wysoka", "zrodlo": "O"}
    wiersz = dict(_wiersz_odpadu("15 01 01"), zrodlo="K")
    zastosuj_odczyt(karta_operat, _odczyt("D01", "odpowiedz_email", [wartosc], [wiersz]), teraz=TERAZ)
    poz = karta_operat["pozycje"]
    assert poz["odpady.masa_laczna_chwilowa"]["zrodlo"] == "O"
    assert poz["odpady.wykaz"]["wiersze"][0]["zrodlo"] == "K"


def test_zrodlo_przy_wartosci_spoza_listy_odrzucone(karta_operat):
    wartosc = {"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": "13", "jednostka": "Mg", "strona": 1,
               "pewnosc": "wysoka", "zrodlo": "X"}
    with pytest.raises(jsonschema.ValidationError):
        zastosuj_odczyt(karta_operat, _odczyt("D01", "odpowiedz_email", [wartosc]), teraz=TERAZ)


def test_przygotuj_xlsx_scalone_komorki(tmp_path):
    import openpyxl
    plik = tmp_path / "zrodla" / "odpady.xlsx"
    plik.parent.mkdir(parents=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Kod", "Sposób"])
    ws.append(["15 01 01", "w kontenerach"])
    ws.append(["15 01 02", None])
    ws.append(["17 01 01", "luzem"])
    ws.merge_cells("B2:B3")
    wb.save(plik)
    katalog = tmp_path / "zlecenie"
    karta = nowa_karta_operatu()
    dodaj_dokument(karta, katalog, plik, skad="test", data_otrzymania="2026-12-10")
    tekst = przygotuj_do_odczytu(karta, katalog)[0]["tekst"]
    assert "15 01 02\tw kontenerach [scalona z B2]" in tekst
    assert "17 01 01\tluzem" in tekst


def test_zamknij_uwage_i_ponowny_odczyt_zachowuje_zamkniecie(karta_operat):
    import pytest
    from conftest import odczyt_wniosku
    from zlecenia.odczyt import zamknij_uwage
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    zamknij_uwage(karta_operat, "D01", 1, uzasadnienie="podpisany", teraz=TERAZ)
    (u,) = karta_operat["dokumenty"][0]["uwagi_jakosci"]
    assert u["zamknieta"] == {"data": TERAZ, "uzasadnienie": "podpisany"}
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    assert karta_operat["dokumenty"][0]["uwagi_jakosci"][0]["zamknieta"]["uzasadnienie"] == "podpisany"
    with pytest.raises(ValueError, match="D01 nie ma uwagi nr 2"):
        zamknij_uwage(karta_operat, "D01", 2, uzasadnienie="x", teraz=TERAZ)
    with pytest.raises(ValueError, match="Dokument D09 nie jest zarejestrowany"):
        zamknij_uwage(karta_operat, "D09", 1, uzasadnienie="x", teraz=TERAZ)


# --- wpis autora w wierszu a ponowny odczyt (przegląd końcowy, C1) ----------------------------------

def _wniosek_z_wierszami(*kody):
    return _odczyt("D01", "wniosek_o_zezwolenie", wiersze=[_wiersz_odpadu(kod) for kod in kody])


def test_ponowny_odczyt_jedynego_dokumentu_zachowuje_wpis_autora(karta_operat):
    zastosuj_odczyt(karta_operat, _wniosek_z_wierszami("150101"), teraz=TERAZ)
    K.ustaw_w_wierszach(karta_operat, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "N"}, zrodlo="O", teraz=TERAZ)
    for _ in range(2):
        zastosuj_odczyt(karta_operat, _wniosek_z_wierszami("150101"), teraz=TERAZ)
    w = K.znajdz_wiersz(karta_operat["pozycje"]["odpady.wykaz"], ["15 01 01", "MM1"])
    assert w["dane"]["palne"] == "N" and w["stan"] == "otrzymano"
    assert [c["dane"] for c in w["wklady"] if c["dokument"] is None] == [{"palne": "N"}]
    K.waliduj(karta_operat)


def test_ponowny_odczyt_bez_wiersza_usuwa_wpis_autora_z_ostrzezeniem(karta_operat):
    zastosuj_odczyt(karta_operat, _wniosek_z_wierszami("150101", "170101"), teraz=TERAZ)
    K.ustaw_w_wierszach(karta_operat, "odpady.wykaz", ["17 01 01", "MM1"], {"palne": "N"}, zrodlo="O", teraz=TERAZ)
    ostrzezenia = []
    zastosuj_odczyt(karta_operat, _wniosek_z_wierszami("150101"), teraz=TERAZ, ostrzezenia=ostrzezenia)
    rec = karta_operat["pozycje"]["odpady.wykaz"]
    assert K.znajdz_wiersz(rec, ["17 01 01", "MM1"]) is None
    assert ostrzezenia == ["odpady.wykaz: D01 nie podaje już wiersza 17 01 01 / MM1 – usunięto go razem z wpisem "
                           "autora (palne = 'N')."]
    assert "wpisem autora" in rec["historia"][-1]["zmiana"]
