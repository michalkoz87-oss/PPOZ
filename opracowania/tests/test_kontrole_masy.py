from conftest import TERAZ, dodaj_odpad, nowa_karta_operatu, wyniki_reguly
from zlecenia import karta as K
from zlecenia.kontrole import masy


def _karta(laczna_chwilowa=None, laczna_roczna=None, max_z_wymiarow=None, jednostka="Mg"):
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", 7, 2000)
    dodaj_odpad(k, "15 01 02", 2, 7000)
    dodaj_odpad(k, "13 02 05*", 4, 10, postac="ciekłe", miejsce="MM2")
    for id, v in (("odpady.masa_laczna_chwilowa", laczna_chwilowa), ("odpady.masa_laczna_roczna", laczna_roczna),
                  ("odpady.masa_max_z_wymiarow", max_z_wymiarow)):
        if v is not None:
            K.ustaw_wartosc(k, id, v, jednostka=jednostka, zrodlo="P", dokument="D01", strona=1, teraz=TERAZ)
    return k


def _regula(k, regula):
    return wyniki_reguly(masy.kontrole(k, teraz=TERAZ), regula)


def test_przepis_kontrola_spojnosci():
    (w,) = _regula(_karta(13), "M1")
    assert w.przepis == "kontrola spójności"


def test_M1_roznica_sumy_mas_to_uwaga_dla_autora():
    (w,) = _regula(_karta(12), "M1")
    assert (w.stan, w.wartosc, w.limit, w.dla_kontrahenta) == ("uwaga", 13, 12, False)
    assert w.pozycja == "odpady.masa_laczna_chwilowa"
    assert "7 + 2 + 4 = 13 Mg" in w.opis and "12 Mg" in w.opis and "różnica 1 Mg" in w.opis
    assert "proszę" not in w.opis


def test_M1_laczna_wieksza_od_sumy_to_tez_uwaga():
    (w,) = _regula(_karta(15), "M1")
    assert (w.stan, w.dla_kontrahenta) == ("uwaga", False) and "różnica 2 Mg" in w.opis


def test_M1_zgodne_w_tolerancji():
    (w,) = _regula(_karta(13.0009), "M1")
    assert w.stan == "zgodne"
    (w,) = _regula(_karta(13.002), "M1")
    assert w.stan == "uwaga"


def test_M1_jednostka_przeliczana():
    (w,) = _regula(_karta(13000, jednostka="kg"), "M1")
    assert w.stan == "zgodne"


def test_M1_brak_lacznej_brak_danych():
    (w,) = _regula(_karta(), "M1")
    assert w.stan == "brak_danych" and "odpady.masa_laczna_chwilowa" in w.opis and not w.dla_kontrahenta


def test_M1_brak_masy_wiersza():
    k = _karta(13)
    dodaj_odpad(k, "16 01 03", None, 5)
    (w,) = _regula(k, "M1")
    assert w.stan == "brak_danych" and "16 01 03" in w.opis


def test_M1_wiersz_sprzeczny():
    k = _karta(13)
    dodaj_odpad(k, "15 01 01", 9, 2000, dokument="D02")
    (w,) = _regula(k, "M1")
    assert w.stan == "brak_danych" and "15 01 01" in w.opis


def test_M2_roczna():
    (w,) = _regula(_karta(13, 9010), "M2")
    assert w.stan == "zgodne"
    (w,) = _regula(_karta(13, 9000), "M2")
    assert (w.stan, w.dla_kontrahenta, w.pozycja) == ("uwaga", False, "odpady.masa_laczna_roczna")


def test_M3_wymiary():
    (w,) = _regula(_karta(13, max_z_wymiarow=13), "M3")
    assert w.stan == "zgodne"
    (w,) = _regula(_karta(13, max_z_wymiarow=12), "M3")
    assert (w.stan, w.wartosc, w.limit, w.dla_kontrahenta) == ("niespojnosc", 13, 12, True)


def test_M4_chwilowa_wieksza_od_rocznej():
    k = _karta(18)
    dodaj_odpad(k, "16 01 03", 5, 4)
    wyniki = _regula(k, "M4")
    assert [(w.stan, w.dla_kontrahenta) for w in wyniki] == [("uwaga", False)]
    assert "16 01 03" in wyniki[0].opis


def test_M4_bez_uwag_zgodne():
    assert [w.stan for w in _regula(_karta(13), "M4")] == ["zgodne"]


def test_M5_lista_niebezpiecznych():
    (w,) = _regula(_karta(13), "M5")
    assert w.stan == "uwaga" and "13 02 05*" in w.opis and "15 01 01" not in w.opis and not w.dla_kontrahenta


def test_brak_wykazu_odpadow():
    wyniki = masy.kontrole(nowa_karta_operatu(), teraz=TERAZ)
    assert {w.regula for w in wyniki if w.stan == "brak_danych"} >= {"M1", "M2"}


def test_M2_wiersz_sprzeczny_tylko_w_masie_chwilowej():
    k = _karta(13, 9010)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 9},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D02", strona=1, teraz=TERAZ)
    (w,) = _regula(k, "M2")
    assert w.stan == "zgodne"


def test_M1_wiersz_nie_dotyczy_pominiety():
    k = _karta(11)
    K.nie_dotyczy_wiersza(k, "odpady.wykaz", ["15 01 02", "MM1"], uzasadnienie="nieprzyjmowany", teraz=TERAZ)
    (w,) = _regula(k, "M1")
    assert w.stan == "zgodne"


def test_M6_miejsce_spoza_wykazu_miejsc():
    from conftest import dodaj_miejsce
    k = _karta(13)
    dodaj_miejsce(k, "MM1")
    dodaj_odpad(k, "16 02 14", 1, 1, miejsce="Budynek")
    (w,) = _regula(k, "M6")
    assert (w.stan, w.dla_kontrahenta, w.pozycja) == ("niespojnosc", True, "odpady.wykaz")
    assert "Budynek (16 02 14)" in w.opis and "MM2 (13 02 05*)" in w.opis and "MM1" not in w.opis.split(":")[1]


def test_M6_zgodne_i_bez_wykazu_miejsc():
    from conftest import dodaj_miejsce
    k = _karta(13)
    assert _regula(k, "M6") == []               # bez wykazu miejsc nie ma z czym porównać
    dodaj_miejsce(k, "mm1")
    dodaj_miejsce(k, "MM 2")
    (w,) = _regula(k, "M6")
    assert w.stan == "zgodne"                   # wielkość liter i spacje bez znaczenia
