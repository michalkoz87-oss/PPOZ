import re

import pytest

from zlecenia.liczby import NiezgodnaJednostka, liczba_w_jednostce, normalizuj_jednostke, parse_liczba, przelicz


@pytest.mark.parametrize("tekst,oczek", [
    ("2,5", (2.5, False)), ("1 500", (1500.0, False)), ("1 500,25", (1500.25, False)),
    ("0,05", (0.05, False)), ("12", (12.0, False)), (7, (7.0, False)),
    ("500,000", (500.0, True)), ("1.500", (1.5, True)), ("1.500,5", (1500.5, False)),
    ("0,05 Mg", (0.05, False)), ("0,050", (0.05, False)), ("1.500.000", (1500000.0, False)),
    (2.75, (2.75, False)), ("-3,5", (-3.5, False)),
])
def test_parse_liczba(tekst, oczek):
    assert parse_liczba(tekst) == oczek


def test_parse_liczba_bez_liczby():
    with pytest.raises(ValueError):
        parse_liczba("brak danych")


@pytest.mark.parametrize("j,k", [("t", "Mg"), ("ton", "Mg"), ("Mg", "Mg"), ("m³", "m3"),
                                 ("m3/godz", "m3/h"), ("m²", "m2"), ("°C", "C"), ("kg", "kg"),
                                 ("MJ/m²", "MJ/m2"), (" m3/h ", "m3/h")])
def test_normalizuj_jednostke(j, k):
    assert normalizuj_jednostke(j) == k


def test_przelicz():
    assert przelicz(1500, "kg", "Mg") == 1.5
    assert przelicz(1, "m3/s", "m3/h") == 3600
    assert przelicz(1, "bar", "kPa") == 100
    assert przelicz(2, "t", "kg") == 2000
    with pytest.raises(NiezgodnaJednostka):
        przelicz(1, "Mg", "m3")


# --- liczba z jednostką w tekście (C1) ------------------------------------------------------------




@pytest.mark.parametrize("tekst, docelowa, oczekiwana", [
    ("1500 kg", "Mg", 1.5),
    ("13 000 Mg", "Mg", 13000.0),
    ("2000 Mg/rok", "Mg", 2000.0),
    ("2000 t/rok", "Mg", 2000.0),
    ("ok. 15 t", "Mg", 15.0),
    ("15 Mg.", "Mg", 15.0),
    ("1,5 m³/h", "m3/h", 1.5),
    ("2 km", "m", 2000.0),
    ("150 cm", "m", 1.5),
    ("2 dm3/s", "dm3/s", 2.0),
    ("2 l/s", "dm3/s", 2.0),
    ("12", "Mg", 12.0),
    (12, "Mg", 12.0),
])
def test_liczba_w_jednostce(tekst, docelowa, oczekiwana):
    assert liczba_w_jednostce(tekst, docelowa) == (pytest.approx(oczekiwana), False)


def test_liczba_w_jednostce_osobna_jednostka():
    assert liczba_w_jednostce("1500", "Mg", "kg")[0] == pytest.approx(1.5)
    assert liczba_w_jednostce(1500, "Mg", "kg")[0] == pytest.approx(1.5)


@pytest.mark.parametrize("tekst, docelowa, jednostka, fragment", [
    ("5 m3", "Mg", None, "m3"),
    ("10-15 Mg", "Mg", None, "-15Mg"),
    ("15 kg", "Mg", "Mg", "dwie"),
    ("15 Mg (szacunek)", "Mg", None, "szacunek"),
    ("3 kondygnacje", None, None, "kondygnacje"),
])
def test_liczba_w_jednostce_bledy(tekst, docelowa, jednostka, fragment):
    with pytest.raises(ValueError, match=re.escape(fragment)):
        liczba_w_jednostce(tekst, docelowa, jednostka)
