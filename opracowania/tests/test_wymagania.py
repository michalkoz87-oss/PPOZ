import pytest

from zlecenia import karta as K
from zlecenia.wymagania import (ocen_warunek, opis_warunku, pochodne, pozycje_dla, wczytaj_wymagania,
                                wymagania_md)

T = "2026-12-11T10:00:00"
DLA_KONTRAHENTA = {"dokument", "excel", "pytanie"}


def _karta(rodzaj="operat", tryb="nowe"):
    return K.nowa_karta(rodzaj=rodzaj, tryb=tryb, zaklad="Zakład Testowy sp. z o.o.", adres="ul. Próbna 1",
                        kontrahent="Zakład Testowy", kontakty=["biuro@example.com"], folder_dropbox="/x",
                        teraz=T)


def _odpad(k, kod, postac, palne, miejsce="M1", samonagrzewanie="nie", dokument="D01"):
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": kod, "nazwa": "odpad", "postac": postac, "palne": palne,
                                       "masa_chwilowa": 1.0, "masa_roczna": 10.0, "miejsce": miejsce,
                                       "samonagrzewanie": samonagrzewanie},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument=dokument, strona=1, teraz=T)


def _ids(wynik, prefiks=""):
    return [p.wymaganie["id"] for p in wynik if p.wymaganie["id"].startswith(prefiks)]


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_obie_listy_przechodza_schemat(rodzaj):
    lista = wczytaj_wymagania(rodzaj)
    assert len(lista) > 10


def test_nieznany_rodzaj():
    with pytest.raises(ValueError):
        wczytaj_wymagania("ibp")


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_kazda_pozycja_dla_kontrahenta_ma_opis(rodzaj):
    for w in wczytaj_wymagania(rodzaj):
        if w["forma"] in DLA_KONTRAHENTA:
            assert w.get("opis_dla_kontrahenta", "").strip(), w["id"]


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_identyfikatory_unikalne(rodzaj):
    ids = [w["id"] for w in wczytaj_wymagania(rodzaj)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_tabele_maja_klucz_wsrod_kolumn(rodzaj):
    for w in wczytaj_wymagania(rodzaj):
        if w["typ"] == "tabela":
            kolumny = [c["klucz"] for c in w["kolumny"]]
            assert set(w["klucz"]) <= set(kolumny), w["id"]
            assert len(kolumny) == len(set(kolumny)), w["id"]


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_tabela_excel_ma_kolumny_dla_kontrahenta_z_kluczem(rodzaj):
    for w in wczytaj_wymagania(rodzaj):
        if w["typ"] == "tabela" and w["forma"] == "excel":
            dla = {c["klucz"] for c in w["kolumny"] if c.get("dla_kontrahenta")}
            assert set(w["klucz"]) <= dla, w["id"]


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_warunki_odnosza_sie_do_znanych_pochodnych(rodzaj):
    znane = set(pochodne(_karta(rodzaj)))

    def nazwy(gdy):
        if "wszystkie" in gdy:
            for g in gdy["wszystkie"]:
                yield from nazwy(g)
        elif "pochodna" in gdy:
            yield gdy["pochodna"]

    for w in wczytaj_wymagania(rodzaj):
        if w.get("gdy"):
            assert set(nazwy(w["gdy"])) <= znane, w["id"]


def test_miejsca_dla_kontrahenta_tylko_wybrane_kolumny():
    miejsca = next(w for w in wczytaj_wymagania("operat") if w["id"] == "miejsca.wykaz")
    dla = {c["klucz"] for c in miejsca["kolumny"] if c.get("dla_kontrahenta")}
    assert dla == {"oznaczenie", "polozenie", "kondygnacja", "powierzchnia", "sposob", "wysokosc_skladowania",
                   "ochrona"}


def test_ciekle_nierozstrzygniete_gdy_brak_wykazu():
    wynik = pozycje_dla(_karta())
    ciekle = [p for p in wynik if p.wymaganie["id"].startswith("ciekle.")]
    assert ciekle and all(p.dotyczy is None for p in ciekle)


def test_ciekle_pominiete_gdy_brak_odpadow_cieklych():
    k = _karta()
    _odpad(k, "15 01 01", "stałe", "P")
    _odpad(k, "17 01 01", "stałe", "N")
    assert _ids(pozycje_dla(k), "ciekle.") == []


def test_ciekle_wymagane_gdy_ciekly_palny():
    k = _karta()
    _odpad(k, "15 01 01", "stałe", "P")
    _odpad(k, "13 02 05*", "ciekłe", "P")
    ciekle = [p for p in pozycje_dla(k) if p.wymaganie["id"].startswith("ciekle.")]
    assert ciekle and all(p.dotyczy is True for p in ciekle)


def test_ciekle_niepalne_nie_wymagaja_sekcji_cieczy():
    k = _karta()
    _odpad(k, "16 10 02", "ciekłe", "N")
    assert _ids(pozycje_dla(k), "ciekle.") == []


def test_ciekle_nierozstrzygniete_gdy_brak_postaci():
    k = _karta()
    _odpad(k, "15 01 01", "stałe", "P")
    _odpad(k, "13 02 05*", None, "P")
    assert pochodne(k)["odpady_ciekle_palne"] is None


def test_wiersz_sprzeczny_co_do_postaci_nierozstrzygniety():
    k = _karta()
    _odpad(k, "13 02 05*", "stałe", "P", dokument="D01")
    _odpad(k, "13 02 05*", "ciekłe", "P", dokument="D02")
    assert pochodne(k)["odpady_ciekle_palne"] is None


def test_samonagrzewanie():
    k = _karta()
    _odpad(k, "19 12 10", "stałe", "P", samonagrzewanie="tak")
    p = pochodne(k)
    assert p["odpady_samonagrzewajace"] is True
    assert "samonagrzewanie.zabezpieczenie" in _ids(pozycje_dla(k))


def test_wylacznie_niepalne():
    k = _karta()
    _odpad(k, "17 01 01", "stałe", "N")
    assert pochodne(k)["odpady_wylacznie_niepalne"] is True
    _odpad(k, "15 01 01", "stałe", "P")
    assert pochodne(k)["odpady_wylacznie_niepalne"] is False


def test_polozenie_miejsc():
    k = _karta()
    assert pochodne(k)["odpady_w_budynku"] is None
    K.dodaj_wiersz(k, "miejsca.wykaz", {"oznaczenie": "M1", "polozenie": "budynek"}, klucz=["oznaczenie"],
                   zrodlo="K", dokument=None, strona=None, teraz=T)
    p = pochodne(k)
    assert p["odpady_w_budynku"] is True and p["odpady_poza_budynkiem"] is False


def test_pyly_palne_ozw():
    k = _karta("ozw")
    assert pochodne(k)["pyly_palne"] is None
    assert {"ozw.badania_pylow", "ozw.filtroodpylacze"} <= set(_ids(pozycje_dla(k)))
    K.dodaj_wiersz(k, "ozw.substancje", {"nazwa": "Mąka pszenna", "substancja_palna": "skrobia", "postac": "pył"},
                   klucz=["nazwa"], zrodlo="P", dokument="D01", strona=1, teraz=T)
    p = pochodne(k)
    assert p["pyly_palne"] is True and p["gazy_lub_ciecze_palne"] is False


def test_bez_pylow_brak_pozycji_pylowych():
    k = _karta("ozw")
    K.dodaj_wiersz(k, "ozw.substancje", {"nazwa": "Aceton", "substancja_palna": "aceton", "postac": "ciecz"},
                   klucz=["nazwa"], zrodlo="P", dokument="D01", strona=1, teraz=T)
    ids = _ids(pozycje_dla(k))
    assert "ozw.badania_pylow" not in ids and "ozw.filtroodpylacze" not in ids


def test_aktualizacja_tylko_w_trybie_aktualizacji():
    assert "aktualizacja.zmiany" not in _ids(pozycje_dla(_karta()))
    wynik = pozycje_dla(_karta(tryb="aktualizacja"))
    akt = [p for p in wynik if p.wymaganie["id"] == "aktualizacja.zmiany"]
    assert len(akt) == 1 and akt[0].dotyczy is True


def test_pozycja_nie_dotyczy_pominieta():
    k = _karta()
    K.nie_dotyczy(k, "organizacja.ibp", uzasadnienie="brak budynku", teraz=T)
    assert "organizacja.ibp" not in _ids(pozycje_dla(k))


def test_pozycje_dla_nie_zmienia_karty():
    k = _karta()
    przed = repr(k)
    pozycje_dla(k)
    pochodne(k)
    assert repr(k) == przed


def test_pozycje_dla_zachowuje_kolejnosc_pliku():
    k = _karta(tryb="aktualizacja")
    kolejnosc = [w["id"] for w in wczytaj_wymagania("operat")]
    ids = _ids(pozycje_dla(k))
    assert ids == [i for i in kolejnosc if i in ids]


def test_ocen_warunek_pozycja():
    k = _karta()
    gdy = {"pozycja": "urzadzenia.ssp", "rowne": "brak"}
    assert ocen_warunek(gdy, k) is None
    K.ustaw_wartosc(k, "urzadzenia.ssp", "brak", jednostka=None, zrodlo="K", dokument=None, strona=None,
                    teraz=T)
    assert ocen_warunek(gdy, k) is True
    assert ocen_warunek({"pozycja": "urzadzenia.ssp", "rowne": "jest"}, k) is False


def test_ocen_warunek_wszystkie():
    k = _karta(tryb="aktualizacja")
    tak = {"pochodna": "tryb_aktualizacja", "rowne": True}
    nie = {"pochodna": "tryb_aktualizacja", "rowne": False}
    nieznane = {"pochodna": "odpady_ciekle_palne", "rowne": True}
    assert ocen_warunek(None, k) is True
    assert ocen_warunek({"wszystkie": [tak, tak]}, k) is True
    assert ocen_warunek({"wszystkie": [tak, nieznane]}, k) is None
    assert ocen_warunek({"wszystkie": [nie, nieznane]}, k) is False


def test_opis_warunku_slownie():
    assert opis_warunku({"pochodna": "odpady_ciekle_palne", "rowne": True}) == \
        "w zakładzie są magazynowane odpady ciekłe palne"
    assert "nie" in opis_warunku({"pochodna": "pyly_palne", "rowne": False})


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_wymagania_md_zawiera_wszystkie_id(rodzaj):
    md = wymagania_md(rodzaj)
    for w in wczytaj_wymagania(rodzaj):
        assert f"`{w['id']}`" in md


def test_ciekle_pominiete_gdy_ciekly_wiersz_nie_dotyczy():
    k = _karta()
    _odpad(k, "15 01 01", "stałe", "P")
    _odpad(k, "13 02 05*", "ciekłe", "P")
    K.nie_dotyczy_wiersza(k, "odpady.wykaz", ["13 02 05*", "M1"], uzasadnienie="nieprzyjmowany", teraz="2026-12-10T10:00")
    assert _ids(pozycje_dla(k), "ciekle.") == []


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_dokumentacja_wymagan_aktualna(rodzaj):
    """docs/wymagania-<rodzaj>.md to wynik `python -m zlecenia wymagania-md` – do akceptacji przez użytkownika."""
    from pathlib import Path
    from zlecenia.wymagania import wymagania_md
    plik = Path(__file__).resolve().parent.parent / "docs" / f"wymagania-{rodzaj}.md"
    assert plik.read_text("utf-8").rstrip("\n") == wymagania_md(rodzaj).rstrip("\n")


def test_palnosc_i_samonagrzewanie_ustala_autor():
    odpady = next(w for w in wczytaj_wymagania("operat") if w["id"] == "odpady.wykaz")
    dla = {c["klucz"] for c in odpady["kolumny"] if c.get("dla_kontrahenta")}
    assert {"palne", "samonagrzewanie"}.isdisjoint(dla)
    assert "paln" not in odpady["opis_dla_kontrahenta"] and "samonagrzew" not in odpady["opis_dla_kontrahenta"]


def test_pytanie_o_urzadzenia_gasnicze_tylko_gdy_miejsca_chronione():
    from conftest import dodaj_miejsce, nowa_karta_operatu
    k = nowa_karta_operatu()
    gasnicze = ("urzadzenia.stale_gasnicze", "urzadzenia.stale_gasnicze_protokol")
    assert not set(gasnicze) & set(_ids(pozycje_dla(k)))
    dodaj_miejsce(k, "MM1", ochrona="brak")
    assert not set(gasnicze) & set(_ids(pozycje_dla(k)))
    dodaj_miejsce(k, "MM2")  # ochrona nieznana – kolumna tabeli miejsc wystarczy, bez osobnego pytania (O20)
    assert not set(gasnicze) & set(_ids(pozycje_dla(k)))
    dodaj_miejsce(k, "MM3", ochrona="polstale")
    assert {p.wymaganie["id"]: p.dotyczy for p in pozycje_dla(k) if p.wymaganie["id"] in gasnicze} == \
        dict.fromkeys(gasnicze, True)


INSTALACJE = ("instalacje.wylacznik_pradu", "instalacje.elektryczna", "instalacje.odgromowa")


def test_instalacje_pytane_gdy_odpady_w_budynku():
    from conftest import dodaj_miejsce, nowa_karta_operatu
    k = nowa_karta_operatu()
    dodaj_miejsce(k, "MM1", polozenie="poza_budynkiem")
    assert not set(INSTALACJE) & set(_ids(pozycje_dla(k)))
    dodaj_miejsce(k, "MM2")
    assert {p.wymaganie["id"]: p.dotyczy for p in pozycje_dla(k) if p.wymaganie["id"] in INSTALACJE} == \
        dict.fromkeys(INSTALACJE)
    dodaj_miejsce(k, "MM3", polozenie="budynek")
    assert {p.wymaganie["id"]: p.dotyczy for p in pozycje_dla(k) if p.wymaganie["id"] in INSTALACJE} == \
        dict.fromkeys(INSTALACJE, True)


def test_instalacje_pytania_dla_kontrahenta():
    w = {x["id"]: x for x in wczytaj_wymagania("operat")}
    assert all(w[i]["forma"] == "pytanie" and w[i]["obowiazkowa"] for i in INSTALACJE)
    assert "wyłącznik" in w["instalacje.wylacznik_pradu"]["opis_dla_kontrahenta"]
    assert "sprawn" in w["instalacje.elektryczna"]["opis_dla_kontrahenta"]
    assert "odgromow" in w["instalacje.odgromowa"]["opis_dla_kontrahenta"]
    assert "§ 4 ust. 2 pkt 2" in w["instalacje.wylacznik_pradu"]["podstawa"]
    assert "art. 62 ust. 1 pkt 2" in w["instalacje.odgromowa"]["podstawa"]


def test_palnosc_autora_rozstrzyga_warunek_w_wierszu_sprzecznym():
    k = _karta()
    _odpad(k, "13 02 05*", "ciekłe", "P", dokument="D01")
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "13 02 05*", "miejsce": "M1", "masa_chwilowa": 3.0},
                   klucz=["kod", "miejsce"], zrodlo="K", dokument="D02", strona=1, teraz=T)
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["13 02 05*", "M1"], {"palne": "N"}, zrodlo="O", teraz=T)
    assert K.znajdz_wiersz(k["pozycje"]["odpady.wykaz"], ["13 02 05*", "M1"])["stan"] == "sprzeczne"
    assert pochodne(k)["odpady_ciekle_palne"] is False


# --- pozycje złożone rozdzielone na osobne pytania (O17, decyzja użytkownika 2026-12-12) -----------------

def _pozycja(k, id):
    return next((p for p in pozycje_dla(k) if p.wymaganie["id"] == id), None)


def _odpowiedz(k, id, wartosc):
    K.ustaw_wartosc(k, id, wartosc, jednostka=None, zrodlo="K", dokument=None, strona=None, teraz=T)


def test_ocen_warunek_pozycja_jedna_z():
    k = _karta()
    gdy = {"pozycja": "urzadzenia.ssp", "jedna_z": ["jest", "jest z monitoringiem do PSP"]}
    assert ocen_warunek(gdy, k) is None
    _odpowiedz(k, "urzadzenia.ssp", "Jest")
    assert ocen_warunek(gdy, k) is True
    assert ocen_warunek({"pozycja": "urzadzenia.ssp", "jedna_z": ["brak"]}, k) is False


def test_opis_warunku_pozycji_jedna_z_i_wlasny():
    lista = wczytaj_wymagania("operat")
    assert opis_warunku({"pozycja": "urzadzenia.ssp", "jedna_z": ["jest", "brak"]}, lista) == \
        "system sygnalizacji pożarowej: jest albo brak"
    assert opis_warunku({"pozycja": "urzadzenia.ssp", "rowne": "jest", "opis": "jest system"}, lista) == "jest system"


def test_opis_warunku_pomija_czesci_juz_spelnione():
    from conftest import dodaj_miejsce, nowa_karta_operatu
    lista = wczytaj_wymagania("operat")
    gdy = {"wszystkie": [{"pochodna": "odpady_w_budynku", "rowne": True},
                         {"pozycja": "urzadzenia.ssp", "rowne": "jest", "opis": "jest system"}]}
    k = nowa_karta_operatu()
    assert opis_warunku(gdy, lista, k) == "odpady są magazynowane w budynku i jest system"
    dodaj_miejsce(k, "MM1", polozenie="budynek")
    assert opis_warunku(gdy, lista, k) == "jest system"
    assert opis_warunku(gdy, lista) == "odpady są magazynowane w budynku i jest system"


def test_pochodna_nieznana_moze_wylaczyc_pozycje():
    k = _karta()
    assert ocen_warunek({"pochodna": "odpady_ciekle_palne", "rowne": True}, k) is None
    assert ocen_warunek({"pochodna": "odpady_ciekle_palne", "rowne": True, "nieznane": False}, k) is False


def test_obsada_rozdzielona_na_trzy_pytania():
    w = {x["id"]: x for x in wczytaj_wymagania("operat")}
    assert "organizacja.obsada" not in w
    trzy = ("organizacja.godziny_pracy", "organizacja.liczba_osob", "organizacja.dozor")
    assert all(w[i]["forma"] == "pytanie" and w[i]["obowiazkowa"] for i in trzy)
    assert "godzin" in w["organizacja.godziny_pracy"]["opis_dla_kontrahenta"]
    assert "osób" in w["organizacja.liczba_osob"]["opis_dla_kontrahenta"]
    assert "dozór" in w["organizacja.dozor"]["opis_dla_kontrahenta"]
    assert set(trzy) <= set(_ids(pozycje_dla(_karta())))


DOKUMENTY_OSOBNO = {  # pytanie o stan → osobna prośba o dokument
    "urzadzenia.ssp": "urzadzenia.ssp_protokol",
    "urzadzenia.stale_gasnicze": "urzadzenia.stale_gasnicze_protokol",
    "instalacje.elektryczna": "instalacje.elektryczna_protokol",
    "instalacje.odgromowa": "instalacje.odgromowa_protokol",
    "instalacje.wylacznik_pradu": "instalacje.wylacznik_pradu_miejsce",
    "organizacja.ibp": "organizacja.ibp_kopia",
    "samonagrzewanie.zabezpieczenie": "samonagrzewanie.instrukcja",
    "woda.zrodla": "woda.protokol_hydrantow",
}


def test_pytania_o_stan_bez_prosby_o_dokument():
    import re
    w = {x["id"]: x for x in wczytaj_wymagania("operat")}
    for pytanie, dokument in DOKUMENTY_OSOBNO.items():
        assert not re.search(r"protok|kopi|planie", w[pytanie]["opis_dla_kontrahenta"]), pytanie
        assert (w[dokument]["typ"], w[dokument]["forma"]) == ("dokument", "dokument"), dokument
        assert w[dokument]["obowiazkowa"] and w[dokument].get("podstawa"), dokument
    assert "plan" in w["instalacje.wylacznik_pradu_miejsce"]["opis_dla_kontrahenta"]


@pytest.mark.parametrize("rodzaj", ["operat", "ozw"])
def test_pozycja_zalezna_dziedziczy_warunek_nadrzednej(rodzaj):
    w = {x["id"]: x for x in wczytaj_wymagania(rodzaj)}

    def czesci(gdy):
        return gdy.get("wszystkie", [gdy]) if gdy else []

    for x in w.values():
        for g in czesci(x.get("gdy")):
            if "pozycja" in g:
                assert all(n in czesci(x["gdy"]) for n in czesci(w[g["pozycja"]].get("gdy"))), x["id"]


@pytest.mark.parametrize("odpowiedz,dotyczy", [("brak", False), ("sprawna", True), ("niesprawna", True)])
def test_protokol_instalacji_tylko_gdy_instalacja_jest(odpowiedz, dotyczy):
    from conftest import dodaj_miejsce, nowa_karta_operatu
    for instalacja in ("instalacje.elektryczna", "instalacje.odgromowa"):
        k = nowa_karta_operatu()
        dodaj_miejsce(k, "MM1", polozenie="budynek")
        assert _pozycja(k, f"{instalacja}_protokol").dotyczy is None
        _odpowiedz(k, instalacja, odpowiedz)
        p = _pozycja(k, f"{instalacja}_protokol")
        assert (p.dotyczy if p else False) is dotyczy, instalacja


def test_protokol_instalacji_nie_gdy_odpady_poza_budynkiem():
    from conftest import dodaj_miejsce, nowa_karta_operatu
    k = nowa_karta_operatu()
    dodaj_miejsce(k, "MM1", polozenie="poza_budynkiem")
    ids = _ids(pozycje_dla(k))
    assert "instalacje.elektryczna_protokol" not in ids and "instalacje.wylacznik_pradu_miejsce" not in ids


@pytest.mark.parametrize("odpowiedz,dotyczy", [("brak", False), ("jest", True), ("jest z monitoringiem do PSP", True)])
def test_protokol_ssp_tylko_gdy_system_jest(odpowiedz, dotyczy):
    k = _karta()
    assert _pozycja(k, "urzadzenia.ssp_protokol").dotyczy is None
    _odpowiedz(k, "urzadzenia.ssp", odpowiedz)
    p = _pozycja(k, "urzadzenia.ssp_protokol")
    assert (p.dotyczy if p else False) is dotyczy


def test_kopia_ibp_tylko_gdy_instrukcja_jest():
    k = _karta()
    assert _pozycja(k, "organizacja.ibp_kopia").dotyczy is None
    _odpowiedz(k, "organizacja.ibp", False)
    assert _pozycja(k, "organizacja.ibp_kopia") is None
    k = _karta()
    _odpowiedz(k, "organizacja.ibp", True)
    assert _pozycja(k, "organizacja.ibp_kopia").dotyczy is True


def test_liczba_hydrantow_wewnetrznych_tylko_gdy_sa():
    from conftest import dodaj_miejsce, nowa_karta_operatu
    k = nowa_karta_operatu()
    dodaj_miejsce(k, "MM1", polozenie="budynek")
    assert _pozycja(k, "urzadzenia.hydranty_wewnetrzne_opis").dotyczy is None
    _odpowiedz(k, "urzadzenia.hydranty_wewnetrzne", False)
    assert _pozycja(k, "urzadzenia.hydranty_wewnetrzne_opis") is None
    w = {x["id"]: x for x in wczytaj_wymagania("operat")}
    assert "średnic" in w["urzadzenia.hydranty_wewnetrzne_opis"]["opis_dla_kontrahenta"]
    assert "średnic" not in w["urzadzenia.hydranty_wewnetrzne"]["opis_dla_kontrahenta"]


def test_protokol_hydrantow_zewnetrznych_gdy_sa_hydranty():
    k = _karta()
    assert pochodne(k)["hydranty_zewnetrzne"] is None
    assert _pozycja(k, "woda.protokol_hydrantow").dotyczy is None
    K.dodaj_wiersz(k, "woda.zrodla", {"rodzaj": "zbiornik przeciwpożarowy", "oznaczenie": "Z1"},
                   klucz=["rodzaj", "oznaczenie"], zrodlo="K", dokument=None, strona=None, teraz=T)
    assert pochodne(k)["hydranty_zewnetrzne"] is False
    assert _pozycja(k, "woda.protokol_hydrantow") is None
    K.dodaj_wiersz(k, "woda.zrodla", {"rodzaj": "Hydrant zewnętrzny", "oznaczenie": "H1"},
                   klucz=["rodzaj", "oznaczenie"], zrodlo="K", dokument=None, strona=None, teraz=T)
    assert pochodne(k)["hydranty_zewnetrzne"] is True
    assert _pozycja(k, "woda.protokol_hydrantow").dotyczy is True
    assert opis_warunku({"pochodna": "hydranty_zewnetrzne", "rowne": True})
