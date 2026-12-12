import pytest

from conftest import TERAZ, dodaj_dokument_rekord, nowa_karta_operatu, wyniki_reguly
from zlecenia import karta as K
from zlecenia.kontrole import Wynik, uruchom_kontrole, wspolne


def test_W1_nazwa_zakladu_zgodna_po_normalizacji():
    k = nowa_karta_operatu()
    dodaj_dokument_rekord(k, "D01", "wniosek_o_zezwolenie", nazwa_zakladu="Zakład Przykładowy sp. z o.o.")
    dodaj_dokument_rekord(k, "D02", "rzut", nazwa_zakladu="ZAKŁAD  przykładowy SP. Z O.O.")
    (w,) = wyniki_reguly(wspolne.kontrole(k, teraz=TERAZ), "W1")
    assert w.stan == "zgodne"


def test_W1_nazwa_zakladu():
    k = nowa_karta_operatu()
    dodaj_dokument_rekord(k, "D01", "wniosek_o_zezwolenie", nazwa_zakladu="Zakład Przykładowy sp. z o.o.")
    dodaj_dokument_rekord(k, "D02", "rzut", nazwa_zakladu="Zakład Przykładowy sp. z o.o.")
    dodaj_dokument_rekord(k, "D03", "opis_procesu", nazwa_zakladu="Zakład Przykładowy S.A.")
    (w,) = wyniki_reguly(wspolne.kontrole(k, teraz=TERAZ), "W1")
    assert (w.stan, w.dla_kontrahenta) == ("niespojnosc", True)
    assert "Zakład Przykładowy S.A." in w.opis and "D03" in w.opis and "D01" in w.opis


@pytest.mark.parametrize("data, stan", [("2020-01-10", "uwaga"), ("2021-12-10", "uwaga"), ("2021-12-11", "zgodne"),
                                        ("2024-05-01", "zgodne")])
def test_W2_stara_karta_charakterystyki(data, stan):
    k = nowa_karta_operatu()
    dodaj_dokument_rekord(k, "D01", "karta_charakterystyki", data_dokumentu=data)
    (w,) = wyniki_reguly(wspolne.kontrole(k, teraz=TERAZ), "W2")
    assert w.stan == stan and w.dla_kontrahenta == (stan == "uwaga")
    if stan == "uwaga":
        assert "D01" in w.opis


def test_W2_bez_daty_brak_danych():
    k = nowa_karta_operatu()
    dodaj_dokument_rekord(k, "D01", "karta_charakterystyki")
    (w,) = wyniki_reguly(wspolne.kontrole(k, teraz=TERAZ), "W2")
    assert w.stan == "brak_danych" and not w.dla_kontrahenta


def test_prog_lat_karty():
    assert wspolne.PROG_LAT_KARTY == 5


def test_uruchom_kontrole_wybiera_moduly():
    reguly_operatu = {w.regula for w in uruchom_kontrole(nowa_karta_operatu(), teraz=TERAZ)}
    assert {"M1", "§ 5 ust. 3"} <= reguly_operatu and not any(r.startswith("O") for r in reguly_operatu)
    k = K.nowa_karta(rodzaj="ozw", tryb="nowe", zaklad="Z", adres="A", kontrahent="K", kontakty=[], folder_dropbox="/",
                     teraz=TERAZ)
    reguly_ozw = {w.regula for w in uruchom_kontrole(k, teraz=TERAZ)}
    assert "O3" in reguly_ozw or "O1" in reguly_ozw
    assert not any(r.startswith("M") or r.startswith("§") for r in reguly_ozw)


def test_wynik_ma_stan_ze_slownika():
    with pytest.raises(ValueError):
        Wynik(regula="X", przepis="p", pozycja="a", stan="ok", opis="")


@pytest.mark.parametrize("inna", ["Zakład Usług ''Przykład'' Sp. z .o.o.", 'Zakład Usług "Przykład" sp. z o. o.',
                                  "ZAKŁAD USŁUG PRZYKŁAD SP Z OO"])
def test_W1_cudzyslowy_kropki_i_odstepy_bez_znaczenia(inna):
    k = nowa_karta_operatu()
    dodaj_dokument_rekord(k, "D01", "wniosek_o_zezwolenie", nazwa_zakladu="Zakład Usług „Przykład” Sp. z o.o.")
    dodaj_dokument_rekord(k, "D02", "rzut", nazwa_zakladu=inna)
    (w,) = wyniki_reguly(wspolne.kontrole(k, teraz=TERAZ), "W1")
    assert w.stan == "zgodne"
