import jsonschema
import pytest

from zlecenia import karta as K

T = "2026-12-11T10:00:00"


def nowa():
    return K.nowa_karta(rodzaj="operat", tryb="nowe", zaklad="Zakład Przykładowy sp. z o.o.",
                        adres="ul. Przykładowa 1, 00-001 Miasto", kontrahent="Przykładowy",
                        kontakty=["biuro@przyklad.pl"], folder_dropbox="/2026/Przykładowy/operat XII 2026",
                        teraz=T)


def test_nowa_karta_przechodzi_walidacje(tmp_path):
    k = nowa()
    K.zapisz(k, tmp_path)
    assert (tmp_path / "zlecenie.json").exists()
    assert K.wczytaj(tmp_path) == k
    assert k["metryka"]["rodzaj"] == "operat" and k["pozycje"] == {}


def test_nowa_karta_zly_rodzaj():
    with pytest.raises(ValueError):
        K.nowa_karta(rodzaj="ibp", tryb="nowe", zaklad="X", adres="Y", kontrahent="Z", kontakty=[],
                     folder_dropbox="/x", teraz=T)


def test_pozycja_tworzy_pusta():
    k = nowa()
    p = K.pozycja(k, "odpady.masa_laczna_chwilowa")
    assert p["stan"] == "brak" and p["wartosc"] is None and p["warianty"] == []


def test_pierwsza_wartosc_otrzymano():
    k = nowa()
    stan = K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=2, teraz=T)
    p = k["pozycje"]["a"]
    assert stan == "otrzymano" and p["stan"] == "otrzymano"
    assert p["wartosc"] == 12 and p["zrodlo"] == "P" and p["dokument"] == "D01" and p["strona"] == 2
    assert len(p["historia"]) == 1


def test_pewnosc_niska_daje_niepewne():
    k = nowa()
    assert K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None,
                           pewnosc="niska", teraz=T) == "niepewne"


def test_ten_sam_dokument_dwie_rozne_wartosci_sprzeczne():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=3, teraz=T)
    stan = K.ustaw_wartosc(k, "a", 13, jednostka="Mg", zrodlo="P", dokument="D01", strona=9, teraz=T)
    p = k["pozycje"]["a"]
    assert stan == "sprzeczne"
    assert [(w["dokument"], w["strona"], w["wartosc"]) for w in p["warianty"]] == [("D01", 3, 12), ("D01", 9, 13)]


def test_ten_sam_dokument_ta_sama_wartosc_nie_potwierdza_sam_siebie():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=3, teraz=T)
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=9, teraz=T)
    p = k["pozycje"]["a"]
    assert p["stan"] == "otrzymano" and p["potwierdzenia"] == []


def test_rowna_wartosc_w_innych_jednostkach_potwierdza():
    k = nowa()
    K.ustaw_wartosc(k, "a", 1500, jednostka="kg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    stan = K.ustaw_wartosc(k, "a", 1.5, jednostka="Mg", zrodlo="P", dokument="D02", strona=None, teraz=T)
    p = k["pozycje"]["a"]
    assert stan == "otrzymano" and p["potwierdzenia"] == ["D02"]
    assert p["wartosc"] == 1500 and p["jednostka"] == "kg" and p["warianty"] == []


def test_rowny_tekst_po_normalizacji_potwierdza():
    k = nowa()
    K.ustaw_wartosc(k, "a", "Zakład  Przykładowy", jednostka=None, zrodlo="P", dokument="D01", strona=None, teraz=T)
    assert K.ustaw_wartosc(k, "a", "zakład przykładowy", jednostka=None, zrodlo="K", dokument="D02",
                           strona=None, teraz=T) == "otrzymano"


def test_rozna_wartosc_daje_sprzeczne():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    stan = K.ustaw_wartosc(k, "a", 15, jednostka="Mg", zrodlo="K", dokument="D02", strona=None, teraz=T)
    p = k["pozycje"]["a"]
    assert stan == "sprzeczne" and p["stan"] == "sprzeczne"
    assert len(p["warianty"]) == 2
    assert {w["dokument"] for w in p["warianty"]} == {"D01", "D02"}
    assert {w["wartosc"] for w in p["warianty"]} == {12, 15}


def test_trzecie_zrodlo_dopisuje_wariant():
    k = nowa()
    for d, v in (("D01", 12), ("D02", 15), ("D03", 14)):
        K.ustaw_wartosc(k, "a", v, jednostka="Mg", zrodlo="P", dokument=d, strona=None, teraz=T)
    assert len(k["pozycje"]["a"]["warianty"]) == 3


def test_poprzednie_opracowanie_do_potwierdzenia_potem_otrzymano():
    k = nowa()
    assert K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None,
                           stan="do_potwierdzenia", teraz=T) == "do_potwierdzenia"
    stan = K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="K", dokument="D02", strona=None, teraz=T)
    assert stan == "otrzymano" and k["pozycje"]["a"]["potwierdzenia"] == ["D02"]


def test_decyzja_nie_jest_nadpisywana_odczytem():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    K.ustaw_wartosc(k, "a", 15, jednostka="Mg", zrodlo="K", dokument="D02", strona=None, teraz=T)
    K.decyzja(k, "a", wariant=2, uzasadnienie="wg wniosku o zezwolenie", teraz=T)
    p = k["pozycje"]["a"]
    assert p["stan"] == "decyzja" and p["wartosc"] == 15 and p["uzasadnienie"] == "wg wniosku o zezwolenie"
    stan = K.ustaw_wartosc(k, "a", 18, jednostka="Mg", zrodlo="P", dokument="D03", strona=None, teraz=T)
    assert stan == "decyzja" and p["wartosc"] == 15
    assert any(w["wartosc"] == 18 for w in p["warianty"])


def test_decyzja_wartoscia_bezposrednia():
    k = nowa()
    K.decyzja(k, "a", wartosc=640, jednostka="MJ/m2", zrodlo="O", uzasadnienie="obliczenie autora", teraz=T)
    p = k["pozycje"]["a"]
    assert p["stan"] == "decyzja" and p["wartosc"] == 640 and p["zrodlo"] == "O"


def test_nie_dotyczy():
    k = nowa()
    K.nie_dotyczy(k, "ciekle.rozlewisko", uzasadnienie="brak odpadów ciekłych", teraz=T)
    p = k["pozycje"]["ciekle.rozlewisko"]
    assert p["stan"] == "nie_dotyczy" and p["uzasadnienie"] == "brak odpadów ciekłych"


def test_wiersz_nowy_i_potwierdzony():
    k = nowa()
    kl = ["kod", "miejsce"]
    assert K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 7},
                          klucz=kl, zrodlo="P", dokument="D01", strona=1, teraz=T) == "otrzymano"
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 7.0},
                   klucz=kl, zrodlo="K", dokument="D02", strona=None, teraz=T)
    p = k["pozycje"]["odpady.wykaz"]
    assert len(p["wiersze"]) == 1 and p["stan"] == "otrzymano"
    assert p["wiersze"][0]["klucz"] == ["15 01 01", "MM1"]


def test_wiersz_o_tym_samym_kluczu_z_innego_dokumentu_sprzeczny():
    k = nowa()
    kl = ["kod", "miejsce"]
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 7},
                   klucz=kl, zrodlo="P", dokument="D01", strona=1, teraz=T)
    stan = K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 9},
                          klucz=kl, zrodlo="K", dokument="D02", strona=None, teraz=T)
    p = k["pozycje"]["odpady.wykaz"]
    assert stan == "sprzeczne" and p["stan"] == "sprzeczne"
    assert len(p["wiersze"]) == 1 and len(p["wiersze"][0]["warianty"]) == 2


def test_wiersz_ten_sam_dokument_dwa_razy():
    k = nowa()
    kl = ["kod", "miejsce"]
    for m, strona in ((7, 2), (8, 8)):
        K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": m},
                       klucz=kl, zrodlo="P", dokument="D01", strona=strona, teraz=T)
    w = k["pozycje"]["odpady.wykaz"]["wiersze"]
    assert len(w) == 1 and w[0]["stan"] == "sprzeczne" and K.kolumny_sprzeczne(w[0]) == ["masa_chwilowa"]
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": "MM1", "masa_chwilowa": 2},
                   klucz=kl, zrodlo="P", dokument="D01", strona=2, teraz=T)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": "MM1", "postac": "stałe"},
                   klucz=kl, zrodlo="P", dokument="D01", strona=5, teraz=T)
    w2 = k["pozycje"]["odpady.wykaz"]["wiersze"][1]
    assert w2["stan"] == "otrzymano" and w2["dane"]["postac"] == "stałe" and w2["potwierdzenia"] == []


def test_zapis_odrzuca_nieznany_stan(tmp_path):
    k = nowa()
    K.ustaw_wartosc(k, "a", 1, jednostka=None, zrodlo="P", dokument="D01", strona=None, teraz=T)
    k["pozycje"]["a"]["stan"] = "zgubione"
    with pytest.raises(jsonschema.ValidationError):
        K.zapisz(k, tmp_path)
    assert not (tmp_path / "zlecenie.json").exists()


def test_zapis_odrzuca_nieznane_zrodlo(tmp_path):
    k = nowa()
    K.ustaw_wartosc(k, "a", 1, jednostka=None, zrodlo="P", dokument="D01", strona=None, teraz=T)
    k["pozycje"]["a"]["zrodlo"] = "X"
    with pytest.raises(jsonschema.ValidationError):
        K.zapisz(k, tmp_path)


def _sprzeczny_wiersz() -> dict:
    karta = nowa()
    for dok, masa in (("D01", 7), ("D02", 8)):
        K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": masa},
                       klucz=["kod", "miejsce"], zrodlo="P", dokument=dok, strona=1, teraz=T)
    return karta


def test_decyzja_wiersza_wybiera_wariant():
    karta = _sprzeczny_wiersz()
    K.decyzja_wiersza(karta, "odpady.wykaz", ["15 01 01", "MM1"], wariant=2, uzasadnienie="wykaz jest nowszy",
                      teraz=T)
    rec = karta["pozycje"]["odpady.wykaz"]
    wiersz = rec["wiersze"][0]
    assert wiersz["stan"] == "decyzja" and wiersz["dane"]["masa_chwilowa"] == 8 and wiersz["dokument"] == "D02"
    assert wiersz["uzasadnienie"] == "wykaz jest nowszy"
    assert rec["stan"] == "otrzymano"
    assert "decyzja" in rec["historia"][-1]["zmiana"]
    K.waliduj(karta)


def test_decyzja_wiersza_bledy():
    karta = _sprzeczny_wiersz()
    with pytest.raises(ValueError, match="nie ma wiersza"):
        K.decyzja_wiersza(karta, "odpady.wykaz", ["15 01 02", "MM1"], wariant=1, uzasadnienie="x", teraz=T)
    with pytest.raises(ValueError, match="wariantu nr 3"):
        K.decyzja_wiersza(karta, "odpady.wykaz", ["15 01 01", "MM1"], wariant=3, uzasadnienie="x", teraz=T)


def test_wiersz_po_decyzji_nie_wraca_do_sprzecznosci():
    karta = _sprzeczny_wiersz()
    K.decyzja_wiersza(karta, "odpady.wykaz", ["15 01 01", "MM1"], wariant=1, uzasadnienie="x", teraz=T)
    stan = K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 9},
                          klucz=["kod", "miejsce"], zrodlo="K", dokument="D03", strona=None, teraz=T)
    wiersz = karta["pozycje"]["odpady.wykaz"]["wiersze"][0]
    assert stan == "decyzja" and wiersz["dane"]["masa_chwilowa"] == 7
    assert wiersz["warianty"][-1]["dane"]["masa_chwilowa"] == 9


def test_kolumny_sprzeczne_pomijaja_puste():
    karta = nowa()
    K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "nazwa": "Papier",
                                           "masa_chwilowa": 7, "masa_roczna": 2000},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=1, teraz=T)
    K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 8.0,
                                           "masa_roczna": 2000.0},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D02", strona=1, teraz=T)
    wiersz = karta["pozycje"]["odpady.wykaz"]["wiersze"][0]
    assert wiersz["stan"] == "sprzeczne"
    assert K.kolumny_sprzeczne(wiersz) == ["masa_chwilowa"]


# --- wkłady dokumentów: ponowny odczyt, poprawki użytkownika, wiersze bez pełnego klucza -----------

KL = ["kod", "miejsce"]


def _wiersz(k, dok, kod="15 01 01", miejsce="MM1", zrodlo="P", **dane):
    return K.dodaj_wiersz(k, "odpady.wykaz", {"kod": kod, "miejsce": miejsce, **dane}, klucz=KL, zrodlo=zrodlo,
                          dokument=dok, strona=1, teraz=T)


def test_usun_wklad_promuje_potwierdzenie():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=3, teraz=T)
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="K", dokument="D02", strona=1, teraz=T)
    K.usun_wklad(k, "D01", teraz=T)
    p = k["pozycje"]["a"]
    assert (p["stan"], p["wartosc"], p["dokument"], p["zrodlo"], p["strona"]) == ("otrzymano", 12, "D02", "K", 1)
    assert p["potwierdzenia"] == [] and "D01" in p["historia"][-1]["zmiana"]


def test_usun_wklad_jedynego_dokumentu_daje_brak():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=3, teraz=T)
    K.usun_wklad(k, "D01", teraz=T)
    p = k["pozycje"]["a"]
    assert (p["stan"], p["wartosc"], p["dokument"]) == ("brak", None, None)


def test_usun_wklad_rozwiazuje_sprzecznosc_tylko_gdy_zostaje_jeden_wariant():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    K.ustaw_wartosc(k, "a", 15, jednostka="Mg", zrodlo="P", dokument="D02", strona=None, teraz=T)
    K.usun_wklad(k, "D02", teraz=T)
    p = k["pozycje"]["a"]
    assert (p["stan"], p["wartosc"], p["warianty"]) == ("otrzymano", 12, [])


def test_usun_wklad_zachowuje_stan_poprzedniego_opracowania():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, stan="do_potwierdzenia",
                    teraz=T)
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="K", dokument="D02", strona=None, teraz=T)
    assert k["pozycje"]["a"]["stan"] == "otrzymano"
    K.usun_wklad(k, "D02", teraz=T)
    assert k["pozycje"]["a"]["stan"] == "do_potwierdzenia"


def test_usun_wklad_nie_rusza_decyzji():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    K.ustaw_wartosc(k, "a", 15, jednostka="Mg", zrodlo="P", dokument="D02", strona=None, teraz=T)
    K.decyzja(k, "a", wariant=2, uzasadnienie="x", teraz=T)
    K.usun_wklad(k, "D01", teraz=T)
    p = k["pozycje"]["a"]
    assert (p["stan"], p["wartosc"]) == ("decyzja", 15)
    assert [w["dokument"] for w in p["warianty"]] == ["D02"]


def test_usun_wklad_wiersza_usuwa_wiersz_tylko_z_tego_dokumentu():
    k = nowa()
    _wiersz(k, "D01", kod="15 01 03", masa_chwilowa=7)
    _wiersz(k, "D01", kod="15 01 01", masa_chwilowa=7)
    _wiersz(k, "D02", kod="15 01 01", masa_chwilowa=7)
    K.usun_wklad(k, "D01", teraz=T)
    wiersze = k["pozycje"]["odpady.wykaz"]["wiersze"]
    assert [w["klucz"] for w in wiersze] == [["15 01 01", "MM1"]]
    assert wiersze[0]["dokument"] == "D02" and wiersze[0]["potwierdzenia"] == []
    K.usun_wklad(k, "D02", teraz=T)
    assert k["pozycje"]["odpady.wykaz"]["wiersze"] == [] and k["pozycje"]["odpady.wykaz"]["stan"] == "brak"


def test_usun_wklad_wiersza_zostawia_kolumny_innego_dokumentu():
    k = nowa()
    _wiersz(k, "D01", masa_chwilowa=7)
    _wiersz(k, "D02", zrodlo="K", masa_chwilowa=7, postac="stałe", masa_roczna=2000)
    K.usun_wklad(k, "D01", teraz=T)
    w = k["pozycje"]["odpady.wykaz"]["wiersze"][0]
    assert w["dane"] == {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 7, "postac": "stałe",
                         "masa_roczna": 2000}
    assert (w["zrodlo"], w["dokument"]) == ("K", "D02")


def test_usun_wklad_wiersza_rozwiazuje_sprzecznosc():
    k = nowa()
    _wiersz(k, "D01", masa_chwilowa=7)
    _wiersz(k, "D02", masa_chwilowa=8)
    K.usun_wklad(k, "D02", teraz=T)
    w = k["pozycje"]["odpady.wykaz"]["wiersze"][0]
    assert (w["stan"], w["dane"]["masa_chwilowa"], w["warianty"]) == ("otrzymano", 7, [])
    assert k["pozycje"]["odpady.wykaz"]["stan"] == "otrzymano"


def test_uzytkownik_poprawia_wlasna_wartosc():
    k = nowa()
    K.ustaw_wartosc(k, "a", True, jednostka=None, zrodlo="K", dokument=None, strona=None, autor="uzytkownik", teraz=T)
    stan = K.ustaw_wartosc(k, "a", False, jednostka=None, zrodlo="K", dokument=None, strona=None,
                           autor="uzytkownik", teraz=T)
    p = k["pozycje"]["a"]
    assert (stan, p["wartosc"], p["warianty"]) == ("otrzymano", False, [])


def test_uzytkownik_inne_zrodlo_daje_sprzecznosc():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=None, teraz=T)
    assert K.ustaw_wartosc(k, "a", 15, jednostka="Mg", zrodlo="K", dokument=None, strona=None, autor="uzytkownik",
                           teraz=T) == "sprzeczne"


def test_wiersz_bez_miejsca_laczy_sie_z_jedynym_wierszem_kodu():
    k = nowa()
    _wiersz(k, "D01", masa_chwilowa=7)
    _wiersz(k, "D02", miejsce=None, masa_chwilowa=7)
    wiersze = k["pozycje"]["odpady.wykaz"]["wiersze"]
    assert len(wiersze) == 1 and wiersze[0]["potwierdzenia"] == ["D02"] and wiersze[0]["klucz"] == ["15 01 01", "MM1"]


def test_wiersz_bez_miejsca_uzupelniany_pozniej():
    k = nowa()
    _wiersz(k, "D01", miejsce=None, masa_chwilowa=7)
    assert k["pozycje"]["odpady.wykaz"]["wiersze"][0]["klucz"] == ["15 01 01", None]
    _wiersz(k, "D02", masa_chwilowa=7)
    (w,) = k["pozycje"]["odpady.wykaz"]["wiersze"]
    assert w["klucz"] == ["15 01 01", "MM1"] and w["dane"]["miejsce"] == "MM1" and w["stan"] == "otrzymano"
    K.waliduj(k)


def test_wiersz_bez_miejsca_niejednoznaczny_niepewny():
    k = nowa()
    _wiersz(k, "D01", miejsce="MM1", masa_chwilowa=7)
    _wiersz(k, "D01", miejsce="MM2", masa_chwilowa=3)
    assert _wiersz(k, "D02", miejsce=None, masa_chwilowa=10) == "niepewne"
    assert len(k["pozycje"]["odpady.wykaz"]["wiersze"]) == 3


def test_wiersz_bez_pierwszej_kolumny_klucza_blad():
    k = nowa()
    with pytest.raises(ValueError, match="klucza"):
        _wiersz(k, "D01", kod=None, masa_chwilowa=7)


def test_nie_dotyczy_wiersza():
    k = nowa()
    _wiersz(k, "D01", masa_chwilowa=7)
    _wiersz(k, "D01", kod="15 01 03", masa_chwilowa=1)
    K.nie_dotyczy_wiersza(k, "odpady.wykaz", ["15 01 03", "MM1"], uzasadnienie="odpad już nie przyjmowany", teraz=T)
    rec = k["pozycje"]["odpady.wykaz"]
    w = rec["wiersze"][1]
    assert (w["stan"], w["uzasadnienie"]) == ("nie_dotyczy", "odpad już nie przyjmowany")
    assert _wiersz(k, "D02", kod="15 01 03", masa_chwilowa=2) == "nie_dotyczy"
    assert rec["stan"] == "otrzymano"
    K.waliduj(k)


def test_decyzja_wiersza_zachowuje_kolumny_z_innych_wkladow():
    k = nowa()
    _wiersz(k, "D01", masa_chwilowa=7, postac="stałe")
    _wiersz(k, "D02", masa_chwilowa=8)
    K.decyzja_wiersza(k, "odpady.wykaz", ["15 01 01", "MM1"], wariant=2, uzasadnienie="wg ważenia", teraz=T)
    w = k["pozycje"]["odpady.wykaz"]["wiersze"][0]
    assert (w["stan"], w["dane"]["masa_chwilowa"], w["dane"]["postac"]) == ("decyzja", 8, "stałe")


# --- wpis autora w kolumnach wierszy (np. palność ustalana przez autora) ----------------------------

def _z_wierszami(*wiersze):
    k = nowa()
    for i, (kod, miejsce, dane) in enumerate(wiersze, start=1):
        K.dodaj_wiersz(k, "odpady.wykaz", {"kod": kod, "miejsce": miejsce, **dane}, klucz=["kod", "miejsce"],
                       zrodlo="P", dokument="D01", strona=i, teraz=T)
    return k


def _wiersz_odpadow(k, klucz):
    return K.znajdz_wiersz(k["pozycje"]["odpady.wykaz"], klucz)


def test_ustaw_w_wierszach_wg_kodu():
    k = _z_wierszami(("15 01 01", "MM1", {}), ("15 01 01", "MM2", {}), ("17 01 01", "MM1", {}))
    zmienione = K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"palne": "P"}, zrodlo="O",
                                    uzasadnienie="ocena autora", teraz=T)
    assert zmienione == [["15 01 01", "MM1"], ["15 01 01", "MM2"]]
    assert _wiersz_odpadow(k, ["15 01 01", "MM2"])["dane"]["palne"] == "P"
    assert _wiersz_odpadow(k, ["17 01 01", "MM1"])["dane"].get("palne") is None
    assert _wiersz_odpadow(k, ["15 01 01", "MM1"])["stan"] == "otrzymano"


def test_wpis_autora_nadpisuje_dokument_bez_sprzecznosci():
    k = _z_wierszami(("15 01 01", "MM1", {"palne": "N"}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "P"}, zrodlo="O", teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert w["dane"]["palne"] == "P" and w["stan"] == "otrzymano"


def test_ponowny_odczyt_zachowuje_wpis_autora():
    k = _z_wierszami(("15 01 01", "MM1", {"palne": "N", "masa_chwilowa": 2}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"palne": "P"}, zrodlo="O", teraz=T)
    zawieszone = K.usun_wklad(k, "D01", teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])                  # wiersz czeka na ponowny odczyt
    assert zawieszone == [("odpady.wykaz", w)] and w["dane"]["palne"] == "P"
    assert K.usun_wiersze_bez_dokumentu(k, zawieszone, "D01", teraz=T)
    assert _wiersz_odpadow(k, ["15 01 01", "MM1"]) is None       # dokument już go nie podaje
    k = _z_wierszami(("15 01 01", "MM1", {"palne": "N", "masa_chwilowa": 2}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"palne": "P"}, zrodlo="O", teraz=T)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "palne": "N", "masa_chwilowa": 2},
                   klucz=["kod", "miejsce"], zrodlo="K", dokument="D02", strona=1, teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert w["dane"]["palne"] == "P" and w["stan"] == "otrzymano"


def test_poprawka_wpisu_autora_zastepuje_poprzedni():
    k = _z_wierszami(("15 01 01", "MM1", {}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"palne": "P"}, zrodlo="O", teraz=T)
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"palne": "N"}, zrodlo="O", teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert w["dane"]["palne"] == "N"
    assert [c["dane"] for c in w["wklady"] if c["autor"] == "uzytkownik"] == [{"palne": "N"}]


def test_pelny_klucz_nie_obejmuje_wiersza_bez_miejsca():
    k = _z_wierszami(("16 02 13*", "MM1", {}), ("16 02 13*", "MM3", {}), ("16 02 13*", None, {"masa_chwilowa": 1}))
    assert _wiersz_odpadow(k, ["16 02 13*", None]) is not None
    zmienione = K.ustaw_w_wierszach(k, "odpady.wykaz", ["16 02 13*", "MM3"], {"palne": "N"}, zrodlo="O", teraz=T)
    assert zmienione == [["16 02 13*", "MM3"]]


def test_ustaw_w_wierszach_bez_pasujacego_wiersza():
    k = _z_wierszami(("15 01 01", "MM1", {}))
    with pytest.raises(ValueError, match="nie ma wiersza"):
        K.ustaw_w_wierszach(k, "odpady.wykaz", ["17 01 01"], {"palne": "P"}, zrodlo="O", teraz=T)


# --- wpisy autora: decyzja, kolumny kontrahenta, sprzeczności, wiersze niejednoznaczne (przegląd końcowy) -

def _drugi_wiersz(k, dokument="D02", **dane):
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", **dane}, klucz=["kod", "miejsce"],
                   zrodlo="K", dokument=dokument, strona=1, teraz=T)


def test_decyzja_wiersza_zachowuje_wpis_autora():
    k = _z_wierszami(("15 01 01", "MM1", {"masa_chwilowa": 7, "palne": "P"}))
    _drugi_wiersz(k, masa_chwilowa=8)
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "N"}, zrodlo="O", teraz=T)
    K.decyzja_wiersza(k, "odpady.wykaz", ["15 01 01", "MM1"], wariant=2, uzasadnienie="wg ważenia", teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert (w["stan"], w["dane"]["masa_chwilowa"], w["dane"]["palne"]) == ("decyzja", 8, "N")


def test_wpis_w_kolumnie_kontrahenta_jest_zwyklym_wkladem():
    k = _z_wierszami(("15 01 01", "MM1", {"masa_chwilowa": 7}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"masa_chwilowa": 5}, zrodlo="K", nadpisuje=False,
                        teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert w["stan"] == "sprzeczne" and K.kolumny_sprzeczne(w) == ["masa_chwilowa"]


def test_pozniejsza_poprawka_kontrahenta_nie_znika_pod_wpisem_uzytkownika():
    k = _z_wierszami(("15 01 01", "MM1", {}))
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"masa_chwilowa": 5}, zrodlo="K", nadpisuje=False,
                        teraz=T)
    assert _wiersz_odpadow(k, ["15 01 01", "MM1"])["stan"] == "otrzymano"
    _drugi_wiersz(k, masa_chwilowa=6)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert w["stan"] == "sprzeczne" and K.kolumny_sprzeczne(w) == ["masa_chwilowa"]
    assert sorted(v["dane"]["masa_chwilowa"] for v in w["warianty"] if v["dane"].get("masa_chwilowa")) == [5, 6]


def test_sprzecznosc_tylko_w_kolumnie_autora_rozstrzyga_wpis_autora():
    k = _z_wierszami(("15 01 01", "MM1", {"palne": "N", "masa_chwilowa": 7}))
    _drugi_wiersz(k, palne="P", masa_chwilowa=7)
    assert _wiersz_odpadow(k, ["15 01 01", "MM1"])["stan"] == "sprzeczne"
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "P"}, zrodlo="O", teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", "MM1"])
    assert (w["stan"], w["dane"]["palne"], K.kolumny_sprzeczne(w)) == ("otrzymano", "P", [])
    assert k["pozycje"]["odpady.wykaz"]["stan"] == "otrzymano"


def test_wiersz_niejednoznaczny_nie_staje_sie_otrzymany():
    k = _z_wierszami(("15 01 01", "MM1", {}), ("15 01 01", "MM2", {}))
    for dokument in ("D02", "D03"):
        K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": None, "masa_chwilowa": 9},
                       klucz=["kod", "miejsce"], zrodlo="K", dokument=dokument, strona=1, teraz=T)
    w = _wiersz_odpadow(k, ["15 01 01", None])
    assert w.get("niejednoznaczny") and w["stan"] == "niepewne"


def test_wzorzec_wiersza_z_pusta_czescia_to_wiersz_bez_miejsca():
    k = _z_wierszami(("16 02 13*", "MM1", {}), ("16 02 13*", "MM3", {}), ("16 02 13*", None, {"masa_chwilowa": 1}))
    assert K.ustaw_w_wierszach(k, "odpady.wykaz", ["16 02 13*", None], {"palne": "N"}, zrodlo="O",
                               teraz=T) == [["16 02 13*", None]]
    assert K.ustaw_w_wierszach(k, "odpady.wykaz", ["16 02 13*"], {"palne": "P"}, zrodlo="O", teraz=T) == [
        ["16 02 13*", "MM1"], ["16 02 13*", "MM3"], ["16 02 13*", None]]
