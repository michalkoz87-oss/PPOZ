"""Kontrole wspólne dla wszystkich opracowań: W1 nazwa zakładu w dokumentach, W2 wiek kart charakterystyki."""
from datetime import date

from . import SPOJNOSC, Wynik

# Karta charakterystyki starsza niż tyle lat od dziś → prośba o aktualne wydanie (próg do potwierdzenia przez autora).
PROG_LAT_KARTY = 5


def _normalizuj(nazwa: str) -> str:
    """Nazwa do porównania: same litery i cyfry – cudzysłowy, kropki, odstępy i wielkość liter bez znaczenia."""
    return "".join(z for z in nazwa.casefold() if z.isalnum())


def _w1(karta: dict) -> list[Wynik]:
    grupy: dict[str, list[tuple[str, str]]] = {}
    for d in karta["dokumenty"]:
        if d.get("nazwa_zakladu"):
            grupy.setdefault(_normalizuj(d["nazwa_zakladu"]), []).append((d["nazwa_zakladu"], d["nazwa"]))
    if not grupy:
        return []
    if len(grupy) == 1:
        return [Wynik(regula="W1", przepis=SPOJNOSC, pozycja="dokumenty", stan="zgodne",
                      opis="Nazwa zakładu jednakowa we wszystkich dokumentach.")]
    warianty = "; ".join(f"„{wpisy[0][0]}” ({', '.join(i for _, i in wpisy)})" for wpisy in grupy.values())
    return [Wynik(regula="W1", przepis=SPOJNOSC, pozycja="dokumenty", stan="niespojnosc",
                  opis=f"Różne nazwy zakładu w dokumentach: {warianty}.", dla_kontrahenta=True)]


def _granica(teraz: str) -> date:
    dzis = date.fromisoformat(teraz[:10])
    try:
        return dzis.replace(year=dzis.year - PROG_LAT_KARTY)
    except ValueError:  # 29 lutego
        return dzis.replace(year=dzis.year - PROG_LAT_KARTY, day=28)


def _w2(karta: dict, teraz: str) -> list[Wynik]:
    granica = _granica(teraz)
    wyniki = []
    for d in karta["dokumenty"]:
        if d.get("rodzaj") != "karta_charakterystyki":
            continue
        try:
            wydanie = date.fromisoformat(d["data_dokumentu"]) if d.get("data_dokumentu") else None
        except ValueError:
            wydanie = None
        if wydanie is None:
            wyniki.append(Wynik(regula="W2", przepis=SPOJNOSC, pozycja="ozw.karty_charakterystyki",
                                stan="brak_danych", opis=f"{d['nazwa']}: brak daty wydania karty."))
        elif wydanie < granica:
            wyniki.append(Wynik(regula="W2", przepis=SPOJNOSC, pozycja="ozw.karty_charakterystyki", stan="uwaga",
                                opis=f"{d['nazwa']}: karta charakterystyki z {wydanie:%d.%m.%Y} – starsza niż "
                                     f"{PROG_LAT_KARTY} lat; proszę o aktualne wydanie.", dla_kontrahenta=True))
        else:
            wyniki.append(Wynik(regula="W2", przepis=SPOJNOSC, pozycja="ozw.karty_charakterystyki", stan="zgodne",
                                opis=f"{d['nazwa']}: karta z {wydanie:%d.%m.%Y}."))
    return wyniki


def kontrole(karta: dict, *, teraz: str) -> list[Wynik]:
    return _w1(karta) + _w2(karta, teraz)
