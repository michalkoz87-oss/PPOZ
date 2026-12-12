"""Polecenia CLI wywoływane w tym samym procesie (szybkie przypadki szczegółowe)."""
import re

import pytest

from conftest import DANE, TERAZ
from zlecenia import cli
from zlecenia import karta as K
from zlecenia.wymagania import wczytaj_wymagania


def _cli(*args, kod=0, capsys=None):
    wynik = cli.main([*map(str, args), "--teraz", TERAZ])
    assert wynik == kod
    return wynik


@pytest.fixture
def zlecenie(tmp_path):
    katalog = tmp_path / "zlecenie"
    _cli("nowe", katalog, "--rodzaj", "operat", "--tryb", "nowe", "--zaklad", "Zakład Przykładowy sp. z o.o.",
         "--adres", "ul. Testowa 1", "--kontrahent", "Zakład Przykładowy", "--kontakt", "biuro@example.com",
         "--folder-dropbox", "/2026/Przykładowy/operat")
    plik = tmp_path / "wniosek.pdf"
    plik.write_bytes(b"%PDF wniosek")
    _cli("dokument", katalog, "--plik", plik, "--skad", "e-mail", "--data", "2026-12-10",
         "--rodzaj", "wniosek_o_zezwolenie")
    _cli("odczyt", katalog, DANE / "operat_przyklad" / "odczyt_wniosek.json")
    return katalog


def test_nie_dotyczy_wiersza(zlecenie):
    _cli("nie-dotyczy", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "150102|MM1", "--uzasadnienie", "x")
    wiersze = K.wczytaj(zlecenie)["pozycje"]["odpady.wykaz"]["wiersze"]
    assert [w["stan"] for w in wiersze if w["klucz"] == ["15 01 02", "MM1"]] == ["nie_dotyczy"]


@pytest.mark.parametrize("tekst", ["170101|", "170101|–", "170101| - "])
def test_klucz_wiersza_bez_miejsca(tekst):
    wym = next(w for w in wczytaj_wymagania("operat") if w["id"] == "odpady.wykaz")
    assert cli._klucz_wiersza(wym, tekst) == ["17 01 01", None]


def test_decyzja_wartoscia_wymaga_zrodla(zlecenie, capsys):
    _cli("decyzja", zlecenie, "--pozycja", "odpady.masa_laczna_chwilowa", "--wartosc", "13", "--jednostka", "Mg",
         "--uzasadnienie", "x", kod=2)
    assert "--zrodlo" in capsys.readouterr().err
    assert K.wczytaj(zlecenie)["pozycje"]["odpady.masa_laczna_chwilowa"]["stan"] != "decyzja"


def test_ustaw_z_jednostka_w_wartosci(zlecenie):
    _cli("ustaw", zlecenie, "--pozycja", "odpady.masa_laczna_roczna", "--wartosc", "1500 kg", "--zrodlo", "K")
    rec = K.wczytaj(zlecenie)["pozycje"]["odpady.masa_laczna_roczna"]
    assert (rec["wartosc"], rec["jednostka"]) == (1.5, "Mg")


def test_metryka(zlecenie, capsys):
    _cli("metryka", zlecenie, "--link-przesylania", "https://www.dropbox.com/request/abc", "--watek", "t123",
         "--poprzednie-dokument", "D01", "--poprzednie-data", "2023-05-10")
    m = K.wczytaj(zlecenie)["metryka"]
    assert (m["link_przesylania"], m["watek_gmail"]) == ("https://www.dropbox.com/request/abc", "t123")
    assert m["poprzednie_opracowanie"] == {"dokument": "D01", "data": "2023-05-10"}
    capsys.readouterr()
    _cli("metryka", zlecenie, "--poprzednie-dokument", "D09", kod=2)
    assert "D09" in capsys.readouterr().err


def test_ustaw_kolumne_wierszy_wg_kodu(zlecenie):
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "130205*", "--kolumna", "palne",
         "--wartosc", "p", "--zrodlo", "O", "--uzasadnienie", "ocena autora")
    rec = K.wczytaj(zlecenie)["pozycje"]["odpady.wykaz"]
    assert K.znajdz_wiersz(rec, ["13 02 05*", "MM2"])["dane"]["palne"] == "P"


def test_ustaw_kolumne_wiersza_bledna_opcja(zlecenie, capsys):
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "130205|MM2", "--kolumna", "palne",
         "--wartosc", "X", "--zrodlo", "O", kod=2)
    assert "P, N" in capsys.readouterr().err


def test_ustaw_tabeli_wymaga_wiersza_i_kolumny(zlecenie, capsys):
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wartosc", "P", "--zrodlo", "O", kod=2)
    assert "--wiersz" in capsys.readouterr().err


def test_eksport_i_import_karty(zlecenie, tmp_path, capsys):
    _cli("eksport", zlecenie, "--json")
    import json
    wynik = json.loads(capsys.readouterr().out)
    plik = zlecenie / "karta" / "zlecenie-20261211-100000.json.gz.b64"
    assert wynik["plik"] == str(plik) and plik.is_file()
    assert plik.read_text("ascii").isascii() and "\n" not in plik.read_text("ascii").strip()
    nowy = tmp_path / "nowa sesja"
    _cli("import", nowy, plik)
    assert K.wczytaj(nowy) == K.wczytaj(zlecenie)


def test_import_nie_nadpisuje_karty(zlecenie, capsys):
    _cli("eksport", zlecenie)
    plik = zlecenie / "karta" / "zlecenie-20261211-100000.json.gz.b64"
    _cli("import", zlecenie, plik, kod=2)
    assert "już istnieje" in capsys.readouterr().err


def test_import_uszkodzonego_pliku(tmp_path, capsys):
    plik = tmp_path / "zlecenie-x.json.gz.b64"
    plik.write_text("to nie jest karta", "ascii")
    _cli("import", tmp_path / "k", plik, kod=2)
    assert "Błąd" in capsys.readouterr().err
    assert not (tmp_path / "k" / "zlecenie.json").exists()


def test_uwaga_zamknij(zlecenie, capsys):
    _cli("uwaga-zamknij", zlecenie, "--dokument", "D01", "--nr", "1", "--uzasadnienie", "podpisany")
    assert K.wczytaj(zlecenie)["dokumenty"][0]["uwagi_jakosci"][0]["zamknieta"]["uzasadnienie"] == "podpisany"
    stan = (zlecenie / "stan-prac.md").read_text("utf-8")
    assert re.search(r"^- D01/1 wniosek\.pdf: .* – zamknięta \d{2}\.\d{2}\.\d{4}: podpisany$", stan, flags=re.M)
    _cli("uwaga-zamknij", zlecenie, "--dokument", "D01", "--nr", "5", "--uzasadnienie", "x", kod=2)
    assert "D01 nie ma uwagi nr 5" in capsys.readouterr().err


def _dodaj_wiersze_130205(zlecenie):
    karta = K.wczytaj(zlecenie)
    for miejsce in ("MM3", None):
        K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": "13 02 05*", "miejsce": miejsce}, klucz=["kod", "miejsce"],
                       zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    K.zapisz(karta, zlecenie)


def test_ustaw_wiersz_z_myslnikiem_to_wiersz_bez_miejsca(zlecenie):
    _dodaj_wiersze_130205(zlecenie)
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "130205*|–", "--kolumna", "palne",
         "--wartosc", "N", "--zrodlo", "O")
    rec = K.wczytaj(zlecenie)["pozycje"]["odpady.wykaz"]
    assert [K.znajdz_wiersz(rec, ["13 02 05*", m])["dane"].get("palne") for m in ("MM2", "MM3", None)] == \
        ["P", None, "N"]


def test_ustaw_kolumne_kontrahenta_daje_sprzecznosc(zlecenie):
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "150101|MM1", "--kolumna", "masa_chwilowa",
         "--wartosc", "9", "--zrodlo", "K", "--uzasadnienie", "telefon")
    w = K.znajdz_wiersz(K.wczytaj(zlecenie)["pozycje"]["odpady.wykaz"], ["15 01 01", "MM1"])
    assert w["stan"] == "sprzeczne" and K.kolumny_sprzeczne(w) == ["masa_chwilowa"]


def test_odczyt_ostrzega_o_usunietym_wpisie_autora(zlecenie, tmp_path, capsys):
    import json
    _cli("ustaw", zlecenie, "--pozycja", "odpady.wykaz", "--wiersz", "130205*|MM2", "--kolumna", "palne",
         "--wartosc", "N", "--zrodlo", "O")
    odczyt = json.loads((DANE / "operat_przyklad" / "odczyt_wniosek.json").read_text("utf-8"))
    odczyt["wiersze"] = [w for w in odczyt["wiersze"] if "13" not in w["dane"]["kod"][:2]]
    plik = tmp_path / "odczyt.json"
    plik.write_text(json.dumps(odczyt, ensure_ascii=False), "utf-8")
    capsys.readouterr()
    _cli("odczyt", zlecenie, plik)
    assert "usunięto go razem z wpisem autora (palne = 'N')" in capsys.readouterr().out


def test_email_ostrzega_o_nieustalonym_samonagrzewaniu(zlecenie, capsys):
    capsys.readouterr()
    _cli("email", zlecenie)
    assert "\nUwaga: Samonagrzewanie nie jest ustalone w żadnym wierszu wykazu odpadów" in capsys.readouterr().out
