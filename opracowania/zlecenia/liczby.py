"""Liczby i jednostki w zapisie spotykanym w dokumentach kontrahentów."""

import re

_LICZBA = re.compile(r"[-+]?\d[\d.,]*")

_JEDNOSTKI = {
    "t": "Mg", "ton": "Mg", "tony": "Mg", "tona": "Mg", "mg": None, "Mg": "Mg",
    "kg": "kg",
    # masa roczna: okres wynika z kolumny/pozycji, więc „Mg/rok” liczy się jak Mg
    "mg/rok": "Mg", "t/rok": "Mg", "ton/rok": "Mg", "mg/a": "Mg", "kg/rok": "kg",
    "m3": "m3", "m³": "m3", "dm3": "dm3", "dm³": "dm3", "l": "dm3",
    "m2": "m2", "m²": "m2", "ha": "ha",
    "m": "m", "mm": "mm", "cm": "cm", "km": "km",
    "m3/h": "m3/h", "m³/h": "m3/h", "m3/godz": "m3/h", "m3/godz.": "m3/h", "m³/godz": "m3/h",
    "m3/s": "m3/s", "m³/s": "m3/s", "dm3/s": "dm3/s", "dm³/s": "dm3/s", "l/s": "dm3/s",
    "szt": "szt.", "szt.": "szt.",
    "kpa": "kPa", "bar": "bar", "pa": "Pa",
    "g/m3": "g/m3", "g/m³": "g/m3", "kg/m3": "kg/m3", "kg/m³": "kg/m3",
    "mj/kg": "MJ/kg", "mj/m2": "MJ/m2", "mj/m²": "MJ/m2",
    "°c": "C", "c": "C", "%": "%",
}

# grupa wymiaru → mnożnik do jednostki bazowej grupy
_GRUPY = {
    "masa": {"kg": 1.0, "Mg": 1000.0},
    "dlugosc": {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0},
    "powierzchnia": {"m2": 1.0, "ha": 10000.0},
    "objetosc": {"dm3": 0.001, "m3": 1.0},
    "przeplyw": {"m3/h": 1.0, "m3/s": 3600.0, "dm3/s": 3.6},
    "cisnienie": {"Pa": 0.001, "kPa": 1.0, "bar": 100.0},
    "stezenie": {"g/m3": 1.0, "kg/m3": 1000.0},
}


class NiezgodnaJednostka(ValueError):
    """Jednostek nie da się przeliczyć (różne wymiary albo nieznana jednostka)."""


def parse_liczba(tekst: str | int | float) -> tuple[float, bool]:
    """Zwraca (wartość, dwuznaczna). Dwuznaczny jest zapis typu „500,000” lub „1.500”."""
    if isinstance(tekst, bool):
        raise ValueError(f"To nie jest liczba: {tekst!r}")
    if isinstance(tekst, (int, float)):
        return float(tekst), False
    oczyszczony = str(tekst).replace(" ", "").replace(" ", "").replace(" ", "")
    m = _LICZBA.search(oczyszczony)
    if not m:
        raise ValueError(f"Brak liczby w tekście: {tekst!r}")
    s = m.group(0).rstrip(".,")
    znak = ""
    if s[0] in "+-":
        znak, s = s[0], s[1:]
    przecinki, kropki = s.count(","), s.count(".")
    dwuznaczna = False
    if przecinki and kropki:
        dziesietny = "," if s.rfind(",") > s.rfind(".") else "."
        tysiecy = "." if dziesietny == "," else ","
        s = s.replace(tysiecy, "").replace(dziesietny, ".")
    elif przecinki + kropki == 1:
        sep = "," if przecinki else "."
        calk, ulamek = s.split(sep)
        if len(ulamek) == 3 and not calk.startswith("0"):
            dwuznaczna = True
        s = f"{calk}.{ulamek}"
    elif przecinki > 1 or kropki > 1:
        s = s.replace(",", "").replace(".", "")
    return float(znak + s), dwuznaczna


def normalizuj_jednostke(j: str) -> str:
    """Kanoniczny zapis jednostki; nieznana jednostka wraca bez zmian (po przycięciu)."""
    j = j.strip()
    if j in _JEDNOSTKI and _JEDNOSTKI[j]:
        return _JEDNOSTKI[j]
    kanon = _JEDNOSTKI.get(j.lower())
    return kanon if kanon else j


def _grupa(j: str) -> tuple[str, float] | None:
    for nazwa, mnozniki in _GRUPY.items():
        if j in mnozniki:
            return nazwa, mnozniki[j]
    return None


def przelicz(wartosc: float, z: str, na: str) -> float:
    """Przelicza wartość z jednostki `z` na `na`."""
    z, na = normalizuj_jednostke(z), normalizuj_jednostke(na)
    if z == na:
        return wartosc
    gz, gn = _grupa(z), _grupa(na)
    if not gz or not gn or gz[0] != gn[0]:
        raise NiezgodnaJednostka(f"Nie da się przeliczyć {z} na {na}")
    return wartosc * gz[1] / gn[1]


def _znana_jednostka(j: str) -> str | None:
    """Kanoniczna jednostka albo None, gdy tekst nie jest znaną jednostką."""
    for wariant in (j, j.rstrip(".")):
        if not wariant:
            continue
        if wariant in _JEDNOSTKI and _JEDNOSTKI[wariant]:
            return _JEDNOSTKI[wariant]
        if wariant.lower() in _JEDNOSTKI:
            return _JEDNOSTKI[wariant.lower()]
        if wariant in {k for g in _GRUPY.values() for k in g}:
            return wariant
    return None


def liczba_w_jednostce(tekst: str | int | float, docelowa: str | None,
                       jednostka: str | None = None) -> tuple[float, bool]:
    """Liczba z zapisu typu „1 500 kg” przeliczona na jednostkę `docelowa`; zwraca (wartość, dwuznaczna).

    Jednostka może stać w tekście za liczbą albo być podana osobno (`jednostka`); bez żadnej przyjmuje się
    docelową. Tekst za liczbą, który nie jest znaną jednostką (zakres, dopisek), jest błędem – nigdy nie
    jest pomijany po cichu.
    """
    if isinstance(tekst, bool):
        raise ValueError(f"To nie jest liczba: {tekst!r}")
    if isinstance(tekst, (int, float)):
        wartosc, dwuznaczna, w_tekscie = float(tekst), False, None
    else:
        oczyszczony = str(tekst).replace(" ", "").replace("\u00a0", "").replace("\u202f", "")
        m = _LICZBA.search(oczyszczony)
        if not m:
            raise ValueError(f"Brak liczby w tekście: {tekst!r}")
        wartosc, dwuznaczna = parse_liczba(m.group(0))
        reszta = oczyszczony[m.end():]
        w_tekscie = None
        if reszta:
            w_tekscie = _znana_jednostka(reszta)
            docelowa_kanon = normalizuj_jednostke(docelowa) if docelowa else None
            if w_tekscie is None and reszta.rstrip(".") != docelowa_kanon:
                raise ValueError(f"Nieznana jednostka albo dodatkowy tekst „{reszta}” w „{tekst}” – "
                                 f"podaj jedną liczbę" + (f" w {docelowa}" if docelowa else ""))
            w_tekscie = w_tekscie or docelowa_kanon
    if w_tekscie and jednostka and normalizuj_jednostke(jednostka) != w_tekscie:
        raise ValueError(f"„{tekst}”: dwie różne jednostki ({w_tekscie} w tekście, {jednostka} osobno)")
    zrodlowa = w_tekscie or jednostka
    if zrodlowa and docelowa and normalizuj_jednostke(zrodlowa) != normalizuj_jednostke(docelowa):
        wartosc = przelicz(wartosc, zrodlowa, docelowa)
    elif zrodlowa and not docelowa:
        raise ValueError(f"„{tekst}”: pozycja nie ma jednostki, a podano {zrodlowa}")
    return wartosc, dwuznaczna
