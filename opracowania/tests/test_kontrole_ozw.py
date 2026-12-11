import pytest

from conftest import TERAZ, dodaj_dokument_rekord, wyniki_reguly
from zlecenia import karta as K
from zlecenia.kontrole import ozw


def _karta():
    return K.nowa_karta(rodzaj="ozw", tryb="nowe", zaklad="Zakład Przykładowy sp. z o.o.", adres="ul. Testowa 1",
                        kontrahent="Zakład Przykładowy", kontakty=["biuro@example.com"], folder_dropbox="/x",
                        teraz=TERAZ)


def _substancja(k, nazwa, postac, dokument):
    K.dodaj_wiersz(k, "ozw.substancje", {"nazwa": nazwa, "substancja_palna": nazwa, "postac": postac},
                   klucz=["nazwa"], zrodlo="P", dokument=dokument, strona=1, teraz=TERAZ)


def _pomieszczenie(k, **dane):
    K.dodaj_wiersz(k, "ozw.pomieszczenia", {"nazwa": "Lakiernia", **dane}, klucz=["nazwa"], zrodlo="K",
                   dokument=None, strona=None, teraz=TERAZ)


def test_O1_substancja_bez_karty_charakterystyki():
    k = _karta()
    dodaj_dokument_rekord(k, "D01", "opis_procesu")
    dodaj_dokument_rekord(k, "D02", "karta_charakterystyki")
    _substancja(k, "Aceton", "ciecz", "D01")
    _substancja(k, "Toluen", "ciecz", "D02")
    wyniki = wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O1")
    uwagi = [w for w in wyniki if w.stan == "uwaga"]
    assert len(uwagi) == 1 and "Aceton" in uwagi[0].opis and not uwagi[0].dla_kontrahenta


def test_O1_potwierdzenie_karta_wystarcza():
    k = _karta()
    dodaj_dokument_rekord(k, "D01", "opis_procesu")
    dodaj_dokument_rekord(k, "D02", "karta_charakterystyki")
    _substancja(k, "Aceton", "ciecz", "D01")
    _substancja(k, "Aceton", "ciecz", "D02")
    assert [w.stan for w in wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O1")] == ["zgodne"]


def test_O1_pyl_bez_badan():
    k = _karta()
    dodaj_dokument_rekord(k, "D02", "karta_charakterystyki")
    _substancja(k, "Mąka pszenna", "pył", "D02")
    wyniki = wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O1")
    assert any(w.stan == "uwaga" and "ozw.badania_pylow" in w.opis for w in wyniki)


@pytest.mark.parametrize("kubatura, stan", [(204, "zgodne"), (196, "zgodne"), (204.1, "niespojnosc"),
                                            (195.9, "niespojnosc")])
def test_O2_kubatura(kubatura, stan):
    k = _karta()
    _pomieszczenie(k, dlugosc=10, szerokosc=5, wysokosc=4, kubatura=kubatura)
    (w,) = wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O2")
    assert w.stan == stan and w.dla_kontrahenta == (stan == "niespojnosc")
    assert w.limit == 200


def test_O2_brak_wymiarow():
    k = _karta()
    _pomieszczenie(k, dlugosc=10, kubatura=200)
    (w,) = wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O2")
    assert w.stan == "brak_danych" and "szerokosc" in w.opis


@pytest.mark.parametrize("dane, stany", [
    ({"wentylacja": "mechaniczna", "praca": "ciągła"}, ["brak_danych"]),
    ({"wentylacja": "mechaniczna", "wydajnosc": 1200}, ["brak_danych"]),
    ({"wentylacja": "mechaniczna", "wydajnosc": 1200, "praca": "ciągła"}, ["zgodne"]),
    ({"wentylacja": "naturalna"}, ["zgodne"]),
    ({}, ["brak_danych"]),
])
def test_O3_wentylacja(dane, stany):
    k = _karta()
    _pomieszczenie(k, **dane)
    assert [w.stan for w in wyniki_reguly(ozw.kontrole(k, teraz=TERAZ), "O3")] == stany


def test_brak_wykazu_substancji():
    wyniki = ozw.kontrole(_karta(), teraz=TERAZ)
    assert any(w.stan == "brak_danych" and w.pozycja == "ozw.substancje" for w in wyniki)
