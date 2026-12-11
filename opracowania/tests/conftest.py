import json
from pathlib import Path

import pymupdf
import pytest

from zlecenia import karta as K

TERAZ = "2026-12-11T10:00:00"
DANE = Path(__file__).parent / "dane"


@pytest.fixture
def teraz():
    return TERAZ


@pytest.fixture
def pdf_z_tekstem(tmp_path) -> Path:
    """Dwustronicowy PDF z warstwą tekstową (> 200 znaków na stronie)."""
    sciezka = tmp_path / "zrodla" / "wniosek.pdf"
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    for nr in (1, 2):
        strona = doc.new_page()
        tekst = (f"Strona {nr}. Wniosek o wydanie zezwolenia na zbieranie odpadow. "
                 "Zaklad Przykladowy sp. z o.o., ul. Testowa 1. ") * 4
        strona.insert_textbox(pymupdf.Rect(50, 50, 550, 800), tekst, fontsize=10)
    doc.save(sciezka)
    return sciezka


@pytest.fixture
def pdf_bez_tekstu(tmp_path) -> Path:
    """Jednostronicowy „skan”: same linie i prostokąty, bez warstwy tekstowej."""
    sciezka = tmp_path / "zrodla" / "skan.pdf"
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    strona = doc.new_page(width=1190, height=842)  # A3 poziomo
    strona.draw_rect(pymupdf.Rect(40, 40, 1150, 800), color=(0, 0, 0), width=2)
    strona.draw_line(pymupdf.Point(40, 400), pymupdf.Point(1150, 400), color=(0, 0, 0), width=1)
    doc.save(sciezka)
    return sciezka


def nowa_karta_operatu(tryb: str = "nowe") -> dict:
    return K.nowa_karta(rodzaj="operat", tryb=tryb, zaklad="Zakład Przykładowy sp. z o.o.",
                        adres="ul. Testowa 1, 00-000 Przykładowo", kontrahent="Zakład Przykładowy",
                        kontakty=["biuro@example.com"], folder_dropbox="/2026/Przykładowy/operat", teraz=TERAZ)


def zarejestruj(karta: dict, katalog: Path, nazwa: str, *, rodzaj: str | None = None,
                tresc: bytes | None = None) -> str:
    """Rejestruje w karcie mały plik o podanej nazwie (treść domyślnie z nazwy, więc różne nazwy = różne pliki)."""
    from zlecenia.odczyt import dodaj_dokument
    zrodla = katalog.parent / "zrodla"
    zrodla.mkdir(parents=True, exist_ok=True)
    plik = zrodla / nazwa
    plik.write_bytes(tresc if tresc is not None else nazwa.encode("utf-8"))
    return dodaj_dokument(karta, katalog, plik, skad="test", data_otrzymania="2026-12-10", rodzaj=rodzaj)


def odczyt_wniosku() -> dict:
    return json.loads((DANE / "operat_przyklad" / "odczyt_wniosek.json").read_text("utf-8"))


@pytest.fixture
def katalog_zlecenia(tmp_path) -> Path:
    katalog = tmp_path / "zlecenie"
    katalog.mkdir()
    return katalog


@pytest.fixture
def karta_operat(katalog_zlecenia) -> dict:
    """Nowa karta operatu zapisana w tmp_path/zlecenie, z zarejestrowanym wnioskiem jako D01."""
    karta = nowa_karta_operatu()
    zarejestruj(karta, katalog_zlecenia, "wniosek.pdf", rodzaj="wniosek_o_zezwolenie")
    K.zapisz(karta, katalog_zlecenia)
    return karta


@pytest.fixture
def karta_operat_po_wniosku(karta_operat, katalog_zlecenia) -> dict:
    from zlecenia.odczyt import zastosuj_odczyt
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    K.zapisz(karta_operat, katalog_zlecenia)
    return karta_operat


def dodaj_miejsce(karta: dict, oznaczenie: str = "MM1", **dane) -> None:
    K.dodaj_wiersz(karta, "miejsca.wykaz", {"oznaczenie": oznaczenie, **dane}, klucz=["oznaczenie"], zrodlo="K",
                   dokument=None, strona=None, teraz=TERAZ)


def dodaj_odpad(karta: dict, kod: str, masa_chwilowa, masa_roczna, *, miejsce: str = "MM1", postac: str = "stałe",
                palne: str = "P", dokument: str = "D01") -> None:
    K.dodaj_wiersz(karta, "odpady.wykaz", {"kod": kod, "nazwa": "odpad", "postac": postac, "palne": palne,
                                           "masa_chwilowa": masa_chwilowa, "masa_roczna": masa_roczna,
                                           "miejsce": miejsce},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument=dokument, strona=1, teraz=TERAZ)


def dodaj_dokument_rekord(karta: dict, id: str, rodzaj: str, *, nazwa_zakladu: str | None = None,
                          data_dokumentu: str | None = None) -> None:
    karta["dokumenty"].append({
        "id": id, "nazwa": f"{id}.pdf", "plik": f"pliki/{id}.pdf", "sha256": f"{int(id[1:]):064x}", "skad": "test",
        "data_otrzymania": "2026-12-10", "rodzaj": rodzaj, "przeczytany": True, "nazwa_zakladu": nazwa_zakladu,
        "data_dokumentu": data_dokumentu, "uwagi_jakosci": []})


def wyniki_reguly(wyniki: list, regula: str) -> list:
    return [w for w in wyniki if w.regula == regula]


@pytest.fixture
def karta_operat_aktualizacja(katalog_zlecenia) -> dict:
    """Karta operatu w trybie aktualizacji: dane z poprzedniego opracowania (D01) w stanie „do_potwierdzenia”."""
    from zlecenia.odczyt import zastosuj_odczyt
    karta = nowa_karta_operatu(tryb="aktualizacja")
    zarejestruj(karta, katalog_zlecenia, "operat 2023.pdf", rodzaj="poprzednie_opracowanie")
    karta["metryka"]["poprzednie_opracowanie"] = {"dokument": "D01", "data": "2023-05-10"}
    odczyt = {
        "dokument": "D01", "rodzaj": "poprzednie_opracowanie", "nazwa_zakladu": "Zakład Przykładowy sp. z o.o.",
        "data_dokumentu": "2023-05-10", "uwagi_jakosci": [],
        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": 9, "jednostka": "Mg", "strona": 4,
                      "pewnosc": "wysoka"}],
        "wiersze": [
            {"pozycja": "odpady.wykaz", "strona": 5, "pewnosc": "wysoka",
             "dane": {"kod": "15 01 01", "nazwa": "Opakowania z papieru i tektury", "postac": "stałe", "palne": "P",
                      "masa_chwilowa": 7, "masa_roczna": 2000, "miejsce": "MM1"}},
            {"pozycja": "odpady.wykaz", "strona": 5, "pewnosc": "wysoka",
             "dane": {"kod": "15 01 02", "nazwa": "Opakowania z tworzyw sztucznych", "postac": "stałe", "palne": "P",
                      "masa_chwilowa": 2, "masa_roczna": 7000, "miejsce": "MM1"}},
        ],
    }
    zastosuj_odczyt(karta, odczyt, teraz=TERAZ)
    K.zapisz(karta, katalog_zlecenia)
    return karta
