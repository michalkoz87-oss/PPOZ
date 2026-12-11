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


def test_ten_sam_dokument_zastepuje():
    k = nowa()
    K.ustaw_wartosc(k, "a", 12, jednostka="Mg", zrodlo="P", dokument="D01", strona=1, teraz=T)
    stan = K.ustaw_wartosc(k, "a", 13, jednostka="Mg", zrodlo="P", dokument="D01", strona=1, teraz=T)
    p = k["pozycje"]["a"]
    assert stan == "otrzymano" and p["wartosc"] == 13 and p["warianty"] == []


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


def test_wiersz_ten_sam_dokument_zastepuje():
    k = nowa()
    kl = ["kod", "miejsce"]
    for m in (7, 8):
        K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": m},
                       klucz=kl, zrodlo="P", dokument="D01", strona=1, teraz=T)
    w = k["pozycje"]["odpady.wykaz"]["wiersze"]
    assert len(w) == 1 and w[0]["dane"]["masa_chwilowa"] == 8 and w[0]["stan"] == "otrzymano"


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
