import pytest

from zlecenia.liczby import NiezgodnaJednostka, normalizuj_jednostke, parse_liczba, przelicz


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
