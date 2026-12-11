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
