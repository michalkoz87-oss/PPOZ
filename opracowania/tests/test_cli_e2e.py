"""Przebieg przez polecenia `python -m zlecenia …` uruchamiane jak przez użytkownika (osobny proces)."""
import json
import subprocess
import sys

from conftest import DANE, TERAZ
from zlecenia import karta as K


def uruchom(*args, kod=0):
    wynik = subprocess.run([sys.executable, "-m", "zlecenia", *map(str, args), "--teraz", TERAZ],
                           capture_output=True, text=True, encoding="utf-8")
    assert wynik.returncode == kod, (wynik.returncode, wynik.stdout, wynik.stderr)
    return wynik


def uruchom_json(*args):
    return json.loads(uruchom(*args, "--json").stdout)


def _nowe(katalog):
    uruchom("nowe", katalog, "--rodzaj", "operat", "--tryb", "nowe", "--zaklad", "Zakład Przykładowy sp. z o.o.",
            "--adres", "ul. Testowa 1, 00-000 Przykładowo", "--kontrahent", "Zakład Przykładowy",
            "--kontakt", "biuro@example.com", "--kontakt", "kierownik@example.com",
            "--folder-dropbox", "/2026/Przykładowy/operat")


def _z_wnioskiem(tmp_path, pdf):
    katalog = tmp_path / "zlecenie"
    _nowe(katalog)
    assert uruchom_json("dokument", katalog, "--plik", pdf, "--skad", "e-mail od kontrahenta", "--data",
                        "2026-12-10", "--rodzaj", "wniosek_o_zezwolenie") == {"dokument": "D01"}
    return katalog


def test_przebieg_operatu(tmp_path, pdf_z_tekstem):
    katalog = _z_wnioskiem(tmp_path, pdf_z_tekstem)

    (przygotowany,) = uruchom_json("przygotuj", katalog)
    assert przygotowany["dokument"] == "D01" and "Wniosek o wydanie zezwolenia" in przygotowany["tekst"]
    assert (katalog / "odczyt" / "D01.txt").exists()

    pozycje = {p["id"]: p for p in uruchom_json("pozycje", katalog, "--otwarte")}
    assert pozycje["odpady.wykaz"]["stan"] == "brak"
    assert [k["klucz"] for k in pozycje["odpady.wykaz"]["kolumny"]][:2] == ["kod", "nazwa"]
    assert pozycje["ciekle.rozlewisko"]["dotyczy"] is None
    assert "odpady ciekłe palne" in pozycje["ciekle.rozlewisko"]["warunek"]

    zmienione = uruchom_json("odczyt", katalog, DANE / "operat_przyklad" / "odczyt_wniosek.json")["zmienione"]
    assert "odpady.wykaz" in zmienione
    assert "odpady.wykaz" not in {p["id"] for p in uruchom_json("pozycje", katalog, "--otwarte")}

    kontrole = uruchom_json("kontrole", katalog)
    assert any(k["regula"] == "M1" for k in kontrole)
    assert any(k["regula"] == "M1" for k in json.loads((katalog / "kontrole.json").read_text("utf-8")))

    excel = uruchom_json("excel", katalog)["plik"]
    assert excel.endswith("Zakład Przykładowy – dane do operatu v1.xlsx")
    assert (katalog / "02 dla kontrahenta").is_dir()

    email = uruchom_json("email", katalog, "--excel", excel, "--termin", "2026-12-18")
    assert email["punkty"] and email["do"] == ["biuro@example.com", "kierownik@example.com"]
    assert "Uprzejmie proszę o przesłanie materiałów do 18.12.2026." in email["tekst"]
    assert email["zalaczniki"] == [excel]
    assert json.loads((katalog / "email.json").read_text("utf-8"))["temat"] == email["temat"]

    assert uruchom_json("email-szkic", katalog, "--draft-id", "r-123", "--watek", "t-1") == {"id": "E01"}
    uruchom("email-wyslany", katalog, "--id", "E01", "--data", "2026-12-11")

    karta = K.wczytaj(katalog)  # waliduje schemat
    assert karta["korespondencja"][0]["stan"] == "wyslany" and karta["metryka"]["watek_gmail"] == "t-1"
    stan = (katalog / "stan-prac.md").read_text("utf-8")
    assert "## Otwarte: braki" in stan and "| E01 | wyslany |" in stan


def test_ustaw_decyzja_nie_dotyczy(tmp_path, pdf_z_tekstem):
    katalog = _z_wnioskiem(tmp_path, pdf_z_tekstem)
    uruchom("odczyt", katalog, DANE / "operat_przyklad" / "odczyt_wniosek.json")

    wynik = uruchom_json("ustaw", katalog, "--pozycja", "odpady.masa_laczna_roczna", "--wartosc", "9 010 000",
                         "--jednostka", "kg", "--zrodlo", "K", "--uzasadnienie", "telefon 11.12")
    assert wynik == {"pozycja": "odpady.masa_laczna_roczna", "stan": "otrzymano"}
    rec = K.wczytaj(katalog)["pozycje"]["odpady.masa_laczna_roczna"]
    assert (rec["wartosc"], rec["jednostka"], rec["zrodlo"], rec["uzasadnienie"]) == (9010, "Mg", "K", "telefon 11.12")

    assert uruchom_json("ustaw", katalog, "--pozycja", "odpady.masa_laczna_chwilowa", "--wartosc", "15",
                        "--jednostka", "Mg", "--zrodlo", "K")["stan"] == "sprzeczne"
    uruchom("decyzja", katalog, "--pozycja", "odpady.masa_laczna_chwilowa", "--wariant", "1",
            "--uzasadnienie", "zgodnie z wnioskiem")
    uruchom("nie-dotyczy", katalog, "--pozycja", "samonagrzewanie.zabezpieczenie", "--uzasadnienie", "brak takich")

    odczyt = json.loads((DANE / "operat_przyklad" / "odczyt_wniosek.json").read_text("utf-8"))
    tekst = tmp_path / "wykaz.txt"
    tekst.write_text("Wykaz odpadów: 15 01 01 – 8 Mg", "utf-8")
    uruchom("dokument", katalog, "--plik", tekst, "--skad", "e-mail", "--data", "2026-12-11")
    plik = tmp_path / "odczyt_wykaz.json"
    plik.write_text(json.dumps({"dokument": "D02", "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None,
                                "data_dokumentu": None, "uwagi_jakosci": [], "wartosci": [],
                                "wiersze": [dict(odczyt["wiersze"][0], dane={"kod": "15 01 01", "miejsce": "MM1",
                                                                             "masa_chwilowa": 8})]}), "utf-8")
    uruchom("odczyt", katalog, plik)
    uruchom("decyzja", katalog, "--pozycja", "odpady.wykaz", "--wiersz", "15 01 01|MM1", "--wariant", "2",
            "--uzasadnienie", "wykaz aktualniejszy")

    karta = K.wczytaj(katalog)
    poz = karta["pozycje"]
    assert (poz["odpady.masa_laczna_chwilowa"]["stan"], poz["odpady.masa_laczna_chwilowa"]["wartosc"]) == ("decyzja", 13)
    assert poz["samonagrzewanie.zabezpieczenie"]["stan"] == "nie_dotyczy"
    wiersz = next(w for w in poz["odpady.wykaz"]["wiersze"] if w["klucz"] == ["15 01 01", "MM1"])
    assert (wiersz["stan"], wiersz["dane"]["masa_chwilowa"]) == ("decyzja", 8)
    stan = (katalog / "stan-prac.md").read_text("utf-8")
    assert "wykaz aktualniejszy" in stan and "zgodnie z wnioskiem" in stan


def test_blad_ma_kod_wyjscia_i_komunikat(tmp_path, pdf_z_tekstem):
    katalog = _z_wnioskiem(tmp_path, pdf_z_tekstem)
    przed = (katalog / K.PLIK).read_bytes()

    zly = tmp_path / "zly.json"
    zly.write_text(json.dumps({"dokument": "D01", "rodzaj": "wniosek_o_zezwolenie", "nazwa_zakladu": None,
                               "data_dokumentu": None, "uwagi_jakosci": [], "wiersze": [],
                               "wartosci": [{"pozycja": "nie.istnieje", "wartosc": 1, "jednostka": None,
                                             "strona": 1, "pewnosc": "wysoka"}]}), "utf-8")
    wynik = uruchom("odczyt", katalog, zly, kod=2)
    assert wynik.stderr.startswith("Błąd: ") and "nie występuje na liście wymagań" in wynik.stderr
    assert wynik.stdout == ""

    niejson = tmp_path / "niejson.json"
    niejson.write_text("{nie json", "utf-8")
    assert "nie jest poprawnym plikiem JSON" in uruchom("odczyt", katalog, niejson, kod=2).stderr

    niezgodny = tmp_path / "niezgodny.json"
    niezgodny.write_text(json.dumps({"dokument": "D01"}), "utf-8")
    assert "niezgodny ze schematem" in uruchom("odczyt", katalog, niezgodny, kod=2).stderr

    assert "jest tabelą" in uruchom("ustaw", katalog, "--pozycja", "odpady.wykaz", "--wartosc", "1",
                                    "--zrodlo", "K", kod=2).stderr
    assert "nie ma wiersza" in uruchom("decyzja", katalog, "--pozycja", "odpady.wykaz", "--wiersz", "99 99 99|X",
                                       "--wariant", "1", "--uzasadnienie", "x", kod=2).stderr
    assert (katalog / K.PLIK).read_bytes() == przed

    assert "nie ma karty zlecenia" in uruchom("kontrole", tmp_path / "brak", kod=2).stderr
    wynik = uruchom("nowe", katalog, "--rodzaj", "operat", "--tryb", "nowe", "--zaklad", "X", "--adres", "Y",
                    "--kontrahent", "Z", "--folder-dropbox", "/x", kod=2)
    assert "już istnieje" in wynik.stderr
    assert (katalog / K.PLIK).read_bytes() == przed


def test_wymagania_md():
    md = uruchom("wymagania-md", "--rodzaj", "ozw").stdout
    assert md.startswith("# ") and "`ozw.substancje`" in md


def test_link_przesylania_w_emailu(tmp_path):
    katalog = tmp_path / "zlecenie"
    uruchom("nowe", katalog, "--rodzaj", "ozw", "--tryb", "nowe", "--zaklad", "Zakład Przykładowy sp. z o.o.",
            "--adres", "ul. Testowa 1", "--kontrahent", "Zakład Przykładowy", "--kontakt", "biuro@example.com",
            "--folder-dropbox", "/2026/Przykładowy/OZW", "--link-przesylania", "https://www.dropbox.com/request/abc")
    assert K.wczytaj(katalog)["metryka"]["link_przesylania"] == "https://www.dropbox.com/request/abc"
    tekst = uruchom_json("email", katalog)["tekst"]
    assert "albo przez link: https://www.dropbox.com/request/abc" in tekst
