import pytest

from conftest import TERAZ, dodaj_miejsce, dodaj_odpad, nowa_karta_operatu, wyniki_reguly
from zlecenia import karta as K
from zlecenia.kontrole import odpady2020
from zlecenia.kontrole.odpady2020 import odleglosc_19

POZA = {"polozenie": "poza_budynkiem"}
BUDYNEK = {"polozenie": "budynek"}
PELNE_8 = {"grupa_tworzywa": False, "droga_pozarowa_dwustronna": False, "szerokosc_strefy": 60, "ochrona": "brak"}


def _jeden(regula, **dane):
    k = nowa_karta_operatu()
    dodaj_miejsce(k, **dane)
    wyniki = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), regula)
    assert len(wyniki) == 1, wyniki
    return wyniki[0]


def test_przepis_z_rozporzadzeniem():
    w = _jeden("§ 12", **POZA, rozpietosc_sekcji=5, dostep_z_dwoch_bokow=False)
    assert w.przepis == "§ 12 rozp. MSWiA z 19.02.2020 (Dz. U. z 2020 r. poz. 296)"
    assert w.pozycja == "miejsca.wykaz" and "MM1" in w.opis and w.dla_kontrahenta is False


# --- § 5 ust. 3 i § 7 -----------------------------------------------------------------------------

def test_par5_ust3_do_50_mg_uwaga():
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", 30, 100)
    dodaj_odpad(k, "15 01 02", 20, 100)
    dodaj_odpad(k, "17 01 01", 500, 1000, palne="N")
    dodaj_odpad(k, "13 02 05*", 30, 100, postac="ciekłe")
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 5 ust. 3")
    assert w.stan == "uwaga" and w.wartosc == 50 and w.limit == 50
    assert "nie jest wymagana" in w.opis


def test_par5_ust3_ponad_50_mg():
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", 50.5, 100)
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 5 ust. 3")
    assert w.stan == "zgodne" and w.wartosc == 50.5


def test_par5_ust3_brak_mas():
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", None, 100)
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 5 ust. 3")
    assert w.stan == "brak_danych" and "masa_chwilowa" in w.opis


@pytest.mark.parametrize("dane, stan", [
    ({"masa_odpadow": 51, "objetosc_odpadow": 100, "kondygnacja": 2}, "przekroczenie"),
    ({"masa_odpadow": 51, "objetosc_odpadow": 100, "kondygnacja": 1}, "zgodne"),
    ({"masa_odpadow": 50, "objetosc_odpadow": 200, "kondygnacja": 2}, "zgodne"),
    ({"masa_odpadow": 10, "objetosc_odpadow": 201, "kondygnacja": -1}, "przekroczenie"),
    ({"masa_odpadow": 10, "kondygnacja": 2}, "brak_danych"),
    ({"masa_odpadow": 60}, "brak_danych"),
])
def test_par7(dane, stan):
    assert _jeden("§ 7", **BUDYNEK, **dane).stan == stan


# --- § 8 ------------------------------------------------------------------------------------------

def test_par8_tworzywa_limit_2000():
    zgodne = _jeden("§ 8", **POZA, **{**PELNE_8, "grupa_tworzywa": True}, powierzchnia=2000)
    assert zgodne.stan == "zgodne"
    w = _jeden("§ 8", **POZA, **{**PELNE_8, "grupa_tworzywa": True}, powierzchnia=2001)
    assert (w.stan, w.limit, w.wartosc) == ("przekroczenie", 2000, 2001)


def test_par8_inne_limit_4000():
    assert _jeden("§ 8", **POZA, **PELNE_8, powierzchnia=4000).stan == "zgodne"
    assert _jeden("§ 8", **POZA, **PELNE_8, powierzchnia=4001).limit == 4000


def test_par8_powiekszenia_nie_sumuja_sie():
    w = _jeden("§ 8", **POZA, grupa_tworzywa=True, droga_pozarowa_dwustronna=True, szerokosc_strefy=40,
               ochrona="polstale", powierzchnia=3500)
    assert (w.stan, w.limit) == ("przekroczenie", 3000)


def test_par8_droga_przy_szerokosci_ponad_45_nie_powieksza():
    w = _jeden("§ 8", **POZA, grupa_tworzywa=True, droga_pozarowa_dwustronna=True, szerokosc_strefy=45.5,
               ochrona="brak", powierzchnia=2500)
    assert (w.stan, w.limit) == ("przekroczenie", 2000)
    assert _jeden("§ 8", **POZA, grupa_tworzywa=True, droga_pozarowa_dwustronna=True, szerokosc_strefy=45,
                  ochrona="brak", powierzchnia=3000).stan == "zgodne"


def test_par8_stale_samoczynne_podwaja():
    w = _jeden("§ 8", **POZA, **{**PELNE_8, "ochrona": "stale_samoczynne"}, powierzchnia=8001)
    assert w.limit == 8000


@pytest.mark.parametrize("woda, stan, limit", [(True, "zgodne", 6000), (False, "przekroczenie", 4000),
                                               (None, "brak_danych", 4000)])
def test_par8_polstale_tylko_z_woda_par41(woda, stan, limit):
    dane = {**PELNE_8, "ochrona": "polstale"} | ({"woda_par41": woda} if woda is not None else {})
    w = _jeden("§ 8", **POZA, **dane, powierzchnia=6000)
    assert (w.stan, w.limit) == (stan, limit)


def test_par8_brak_danych_o_powiekszeniu():
    w = _jeden("§ 8", **POZA, grupa_tworzywa=True, ochrona="brak", powierzchnia=2500)
    assert w.stan == "brak_danych" and "droga_pozarowa_dwustronna" in w.opis


def test_par8_mala_strefa_zgodna_mimo_brakow():
    assert _jeden("§ 8", **POZA, powierzchnia=1500).stan == "zgodne"


# --- § 11–13 --------------------------------------------------------------------------------------

@pytest.mark.parametrize("dane, stan, limit", [
    ({"sekcja_max_powierzchnia": 400}, "zgodne", 400),
    ({"sekcja_max_powierzchnia": 401, "droga_wzdluz_zaladunku": False, "q": 900, "ochrona": "brak"},
     "przekroczenie", 400),
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": True, "rozpietosc_sekcji": 8, "q": 900,
      "ochrona": "brak"}, "zgodne", 600),
    # § 11 ust. 2 pkt 1 lit. a: rozpiętość > 10 m – droga także wzdłuż boku przeciwległego
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": True, "rozpietosc_sekcji": 12,
      "droga_przeciwlegly_bok": False, "q": 900, "ochrona": "brak"}, "przekroczenie", 400),
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": True, "rozpietosc_sekcji": 12,
      "droga_przeciwlegly_bok": True, "q": 900, "ochrona": "brak"}, "zgodne", 600),
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": True, "q": 900, "ochrona": "brak"},
     "brak_danych", 400),
    # § 11 ust. 2 pkt 1 lit. c: urządzenie półstałe tylko z wodą wg § 41 ust. 1 i 3
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": False, "q": 900, "ochrona": "polstale",
      "woda_par41": True}, "zgodne", 600),
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": False, "q": 900, "ochrona": "polstale",
      "woda_par41": False}, "przekroczenie", 400),
    ({"sekcja_max_powierzchnia": 600, "droga_wzdluz_zaladunku": False, "q": 900, "ochrona": "polstale"},
     "brak_danych", 400),
    ({"sekcja_max_powierzchnia": 601, "droga_wzdluz_zaladunku": False, "q": 500, "ochrona": "brak"},
     "przekroczenie", 600),
    ({"sekcja_max_powierzchnia": 700, "droga_wzdluz_zaladunku": True, "q": 400, "ochrona": "polstale"},
     "przekroczenie", 600),
    ({"sekcja_max_powierzchnia": 800, "droga_wzdluz_zaladunku": False, "q": 900, "ochrona": "stale_samoczynne"},
     "zgodne", 800),
])
def test_par11(dane, stan, limit):
    w = _jeden("§ 11", **POZA, **dane)
    assert (w.stan, w.limit) == (stan, limit)


def test_par12_rozpietosc_10_i_20():
    assert _jeden("§ 12", **POZA, rozpietosc_sekcji=10, dostep_z_dwoch_bokow=False).stan == "zgodne"
    w = _jeden("§ 12", **POZA, rozpietosc_sekcji=10.5, dostep_z_dwoch_bokow=False)
    assert (w.stan, w.limit) == ("przekroczenie", 10)
    assert _jeden("§ 12", **POZA, rozpietosc_sekcji=20, dostep_z_dwoch_bokow=True).stan == "zgodne"
    assert _jeden("§ 12", **POZA, rozpietosc_sekcji=20.1, dostep_z_dwoch_bokow=True).stan == "przekroczenie"


@pytest.mark.parametrize("dane, stan", [
    ({"oddzielenie": "pas", "kontenery_stalowe": True, "szerokosc_pasa": 2}, "zgodne"),
    ({"oddzielenie": "pas", "kontenery_stalowe": True, "szerokosc_pasa": 1.9}, "przekroczenie"),
    ({"oddzielenie": "pas", "kontenery_stalowe": False, "szerokosc_pasa": 4.9}, "przekroczenie"),
    ({"oddzielenie": "pas", "kontenery_stalowe": False, "szerokosc_pasa": 5}, "zgodne"),
    ({"oddzielenie": "sciana"}, "zgodne"),
    ({"oddzielenie": "pas", "szerokosc_pasa": 3}, "brak_danych"),
])
def test_par13(dane, stan):
    assert _jeden("§ 13", **POZA, **dane).stan == stan


# --- § 17–18 --------------------------------------------------------------------------------------

@pytest.mark.parametrize("dane, stan, limit", [
    ({"sposob": "stosy", "grupa_tworzywa": False, "stabilne_skupisko": False, "wysokosc_skladowania": 4}, "zgodne", 4),
    ({"sposob": "stosy", "grupa_tworzywa": False, "stabilne_skupisko": False, "wysokosc_skladowania": 4.1},
     "przekroczenie", 4),
    ({"sposob": "stosy", "grupa_tworzywa": False, "stabilne_skupisko": True, "wysokosc_skladowania": 6}, "zgodne", 6),
    ({"sposob": "pryzmy", "grupa_tworzywa": True, "stabilne_skupisko": False, "wysokosc_skladowania": 4.5},
     "przekroczenie", 4),
    ({"sposob": "pryzmy", "grupa_tworzywa": False, "stabilne_skupisko": False, "wysokosc_skladowania": 6.1},
     "przekroczenie", 6),
    ({"sposob": "pryzmy", "grupa_tworzywa": False, "stabilne_skupisko": True, "wysokosc_skladowania": 6.1},
     "przekroczenie", 6),
])
def test_par17(dane, stan, limit):
    w = _jeden("§ 17", **POZA, ochrona="brak", **dane)
    assert (w.stan, w.limit) == (stan, limit)


def test_par17_stale_samoczynne_bez_limitu():
    w = _jeden("§ 17", **POZA, ochrona="stale_samoczynne", sposob="stosy", wysokosc_skladowania=9)
    assert w.stan == "uwaga" and "wysokość ustalana indywidualnie, § 17 ust. 3" in w.opis


def test_par18_nierownosc_ostra():
    w = _jeden("§ 18", **BUDYNEK, wysokosc_skladowania=3, odleglosc_od_przekrycia=1.0)
    assert (w.stan, w.limit) == ("przekroczenie", 1.0)
    assert _jeden("§ 18", **BUDYNEK, wysokosc_skladowania=3, odleglosc_od_przekrycia=1.01).stan == "zgodne"
    assert _jeden("§ 18", **BUDYNEK, wysokosc_skladowania=3.5, odleglosc_od_przekrycia=1.5).stan == "przekroczenie"
    assert _jeden("§ 18", **BUDYNEK, wysokosc_skladowania=6, odleglosc_od_przekrycia=1.6).stan == "zgodne"
    w = _jeden("§ 18", **BUDYNEK, wysokosc_skladowania=6.5, odleglosc_od_przekrycia=2)
    assert (w.stan, w.limit) == ("przekroczenie", 2.0)


# --- § 19 -----------------------------------------------------------------------------------------

def test_par19_tabela():
    assert odleglosc_19(900, "PM", 1500) == 15
    assert odleglosc_19(4500, "ZL", None) == 20
    assert odleglosc_19(2000, "strefa_odpadow", 500) == 15
    assert odleglosc_19(1000, "IN", None) == 8
    assert odleglosc_19(1000, "PM", 1000) == 8
    assert odleglosc_19(1000, "PM", 4001) == 20
    assert odleglosc_19(1001, "ZL", None) == 15


def test_par19_tabela_bledne_dane():
    with pytest.raises(ValueError):
        odleglosc_19(900, "PM", None)
    with pytest.raises(ValueError):
        odleglosc_19(900, "magazyn", None)


def _sasiad(k, odleglosc, typ="PM", q=1500, miejsce="MM1"):
    K.dodaj_wiersz(k, "miejsca.sasiedztwo", {"miejsce": miejsce, "obiekt": "Hala B", "typ": typ, "q": q,
                                             "odleglosc": odleglosc},
                   klucz=["miejsce", "obiekt"], zrodlo="O", dokument=None, strona=None, teraz=TERAZ)


@pytest.mark.parametrize("odleglosc, stan", [(14.9, "przekroczenie"), (15, "zgodne")])
def test_par19_sasiedztwo(odleglosc, stan):
    k = nowa_karta_operatu()
    dodaj_miejsce(k, **POZA, q=900)
    _sasiad(k, odleglosc)
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 19 ust. 1")
    assert (w.stan, w.limit) == (stan, 15) and "Hala B" in w.opis


def test_par19_brak_q_brak_danych():
    k = nowa_karta_operatu()
    dodaj_miejsce(k, **POZA)
    _sasiad(k, 30)
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 19 ust. 1")
    assert w.stan == "brak_danych" and "q" in w.opis


def test_par19_brak_q_sasiada_pm():
    k = nowa_karta_operatu()
    dodaj_miejsce(k, **POZA, q=900)
    _sasiad(k, 30, q=None)
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 19 ust. 1")
    assert w.stan == "brak_danych"


def test_par19_sasiad_nieznanego_miejsca():
    k = nowa_karta_operatu()
    dodaj_miejsce(k, **POZA, q=900)
    _sasiad(k, 30, miejsce="MM9")
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 19 ust. 1")
    assert w.stan == "brak_danych" and "MM9" in w.opis


@pytest.mark.parametrize("dane, stan", [
    ({"odleglosc_granica": 3.9, "sciana_od_granicy": False}, "przekroczenie"),
    ({"odleglosc_granica": 3.9, "sciana_od_granicy": True}, "zgodne"),
    ({"odleglosc_granica": 4}, "zgodne"),
    ({"sciana_od_granicy": True}, "zgodne"),
    ({}, "brak_danych"),
])
def test_par19_granica(dane, stan):
    assert _jeden("§ 19 ust. 4", **POZA, **dane).stan == stan


@pytest.mark.parametrize("odleglosc, stan", [(19.9, "przekroczenie"), (20, "zgodne"), (None, "brak_danych")])
def test_par19_las(odleglosc, stan):
    assert _jeden("§ 19 ust. 6", **POZA, odleglosc_las=odleglosc).stan == stan


# --- ogólne ---------------------------------------------------------------------------------------

def test_brak_kolumny_daje_brak_danych():
    w = _jeden("§ 12", **POZA, dostep_z_dwoch_bokow=True)
    assert w.stan == "brak_danych" and "rozpietosc_sekcji" in w.opis and "MM1" in w.opis


def test_miejsce_bez_polozenia():
    k = nowa_karta_operatu()
    dodaj_miejsce(k, powierzchnia=100)
    wyniki = odpady2020.kontrole(k, teraz=TERAZ)
    assert any(w.stan == "brak_danych" and "polozenie" in w.opis for w in wyniki)


def test_brak_wykazu_miejsc():
    wyniki = odpady2020.kontrole(nowa_karta_operatu(), teraz=TERAZ)
    assert any(w.stan == "brak_danych" and w.pozycja == "miejsca.wykaz" for w in wyniki)


def test_miejsce_tylko_z_odpadami_niepalnymi_pominiete():
    k = nowa_karta_operatu()
    dodaj_odpad(k, "17 01 01", 500, 2000, palne="N", miejsce="MM3")
    dodaj_miejsce(k, "MM3", **POZA, wysokosc_skladowania=9, sposob="pryzmy", ochrona="brak")
    wyniki = [w for w in odpady2020.kontrole(k, teraz=TERAZ) if "MM3" in w.opis]
    assert len(wyniki) == 1 and wyniki[0].stan == "uwaga" and "niepaln" in wyniki[0].opis


def test_liczby_tekstowe_i_tak_nie_tekstem():
    w = _jeden("§ 12", **POZA, rozpietosc_sekcji="10,5", dostep_z_dwoch_bokow="nie")
    assert (w.stan, w.wartosc, w.limit) == ("przekroczenie", 10.5, 10)


def test_par5_ust3_bez_wiersza_niejednoznacznego():
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", 30, 100, miejsce="MM1")
    dodaj_odpad(k, "15 01 01", 15, 100, miejsce="MM2")
    dodaj_odpad(k, "15 01 01", 45, 200, miejsce=None, dokument="D02")
    assert K.znajdz_wiersz(k["pozycje"]["odpady.wykaz"], ["15 01 01", None]).get("niejednoznaczny")
    (w,) = wyniki_reguly(odpady2020.kontrole(k, teraz=TERAZ), "§ 5 ust. 3")
    assert w.stan == "uwaga" and w.wartosc == 45


def test_wiersze_do_kontroli_z_palnoscia_autora():
    from zlecenia.kontrole import wiersze
    k = nowa_karta_operatu()
    dodaj_odpad(k, "15 01 01", 7, 100, palne="P")
    dodaj_odpad(k, "15 01 01", 8, 100, palne="N", dokument="D02")
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01", "MM1"], {"palne": "N"}, zrodlo="O", teraz=TERAZ)
    (w,) = wiersze(k, "odpady.wykaz")
    assert (w.dane["palne"], w.dane["masa_chwilowa"], w.sprzeczne) == ("N", None, {"masa_chwilowa"})
