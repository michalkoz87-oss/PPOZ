"""Liczby i jednostki w zapisie spotykanym w dokumentach kontrahentów."""

import re

_LICZBA = re.compile(r"[-+]?\d[\d.,]*")

_JEDNOSTKI = {
    "t": "Mg", "ton": "Mg", "tony": "Mg", "tona": "Mg", "mg": None, "Mg": "Mg",
    "kg": "kg",
    "m3": "m3", "m³": "m3",
    "m2": "m2", "m²": "m2",
    "m": "m",
    "m3/h": "m3/h", "m³/h": "m3/h", "m3/godz": "m3/h", "m3/godz.": "m3/h", "m³/godz": "m3/h",
    "m3/s": "m3/s", "m³/s": "m3/s",
    "kpa": "kPa", "bar": "bar", "pa": "Pa",
    "g/m3": "g/m3", "g/m³": "g/m3", "kg/m3": "kg/m3", "kg/m³": "kg/m3",
    "mj/kg": "MJ/kg", "mj/m2": "MJ/m2", "mj/m²": "MJ/m2",
    "°c": "C", "c": "C", "%": "%",
}

# grupa wymiaru → mnożnik do jednostki bazowej grupy
_GRUPY = {
    "masa": {"kg": 1.0, "Mg": 1000.0},
    "przeplyw": {"m3/h": 1.0, "m3/s": 3600.0},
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
