"""Kontrole jakości danych karty: spójność mas, wymagania rozporządzenia z 2020 r., OZW, spójność dokumentów.

Każda reguła daje wynik – także wtedy, gdy brakuje danych (`brak_danych` z nazwą brakującej kolumny).
"""
from dataclasses import dataclass

from .. import karta as K
from ..liczby import NiezgodnaJednostka, parse_liczba, przelicz

STANY_WYNIKU = ("zgodne", "przekroczenie", "niespojnosc", "brak_danych", "uwaga")
ROZP_2020 = "rozp. MSWiA z 19.02.2020 (Dz. U. z 2020 r. poz. 296)"
SPOJNOSC = "kontrola spójności"


@dataclass
class Wynik:
    regula: str
    przepis: str
    pozycja: str
    stan: str
    opis: str
    wartosc: float | None = None
    limit: float | None = None
    dla_kontrahenta: bool = False

    def __post_init__(self):
        if self.stan not in STANY_WYNIKU:
            raise ValueError(f"Nieznany stan wyniku kontroli: {self.stan!r}")


@dataclass
class Wiersz:
    """Wiersz tabeli z rozstrzygniętymi wartościami: kolumna sprzeczna między dokumentami ma wartość None."""
    dane: dict
    sprzeczne: set
    zrodlo: dict


def przepis_2020(paragraf: str) -> str:
    return f"{paragraf} {ROZP_2020}"


def liczba(v) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return parse_liczba(v)[0]
    except ValueError:
        return None


def tak_nie(v) -> bool | None:
    if isinstance(v, bool):
        return v
    t = tekst(v)
    return {"tak": True, "t": True, "nie": False, "n": False}.get(t) if t else None


def tekst(v) -> str | None:
    if v is None:
        return None
    t = " ".join(str(v).split()).lower()
    return t or None


def wiersze(karta: dict, id: str) -> list[Wiersz] | None:
    """Wiersze tabeli; None, gdy tabela nie ma jeszcze danych; [] gdy „nie dotyczy”.

    Bez wierszy niejednoznacznych (wykaz bez miejsc pasujący do kilku wierszy) – ich dane powtarzają dane
    pasujących wierszy (zliczone dwa razy zawyżyłyby sumy mas); przypisuje je użytkownik."""
    rec = karta["pozycje"].get(id)
    if rec is None or rec["stan"] == "brak":
        return None
    if rec["stan"] == "nie_dotyczy":
        return []
    wynik = []
    for w in K.wiersze_aktywne(rec):
        if w.get("niejednoznaczny"):
            continue
        dane, sprzeczne = dict(w["dane"]), set()
        if w["stan"] == "sprzeczne" and w.get("warianty"):
            sprzeczne = set(K.kolumny_sprzeczne(w))
            for war in w["warianty"]:
                for kolumna, v in war["dane"].items():
                    if dane.get(kolumna) is None and v is not None:
                        dane[kolumna] = v
            for kolumna in sprzeczne:
                dane[kolumna] = None
        wynik.append(Wiersz(dane=dane, sprzeczne=sprzeczne, zrodlo=w))
    return wynik


def braki(wiersz: Wiersz, kolumny: list[str]) -> str:
    """Opis brakujących kolumn wiersza, np. „brak: rozpietosc_sekcji; sprzeczne: masa_chwilowa”."""
    sprzeczne = [k for k in kolumny if k in wiersz.sprzeczne]
    brak = [k for k in kolumny if k not in wiersz.sprzeczne]
    czesci = ([f"brak: {', '.join(brak)}"] if brak else []) + \
        ([f"sprzeczne dane: {', '.join(sprzeczne)}"] if sprzeczne else [])
    return "; ".join(czesci)


def wartosc_pozycji(karta: dict, id: str, jednostka: str | None = None) -> tuple[float | None, str | None]:
    """Liczba z pozycji karty (w podanej jednostce) albo (None, opis problemu)."""
    rec = karta["pozycje"].get(id)
    if rec is None or rec["stan"] in ("brak", "nie_dotyczy"):
        return None, f"{id}: brak wartości"
    if rec["stan"] == "sprzeczne":
        return None, f"{id}: wartości sprzeczne między dokumentami"
    v = liczba(rec["wartosc"])
    if v is None:
        return None, f"{id}: wartość nie jest liczbą ({rec['wartosc']!r})"
    if jednostka and rec.get("jednostka") and rec["jednostka"] != jednostka:
        try:
            v = przelicz(v, rec["jednostka"], jednostka)
        except NiezgodnaJednostka:
            return None, f"{id}: jednostka {rec['jednostka']} zamiast {jednostka}"
    return v, None


def fmt(v: float | None) -> str:
    if v is None:
        return "–"
    return f"{v:,.3f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")


def uruchom_kontrole(karta: dict, *, teraz: str) -> list[Wynik]:
    from . import masy, odpady2020, ozw, wspolne
    moduly = {"operat": (masy, odpady2020, wspolne), "ozw": (ozw, wspolne)}[karta["metryka"]["rodzaj"]]
    wyniki = []
    for m in moduly:
        wyniki.extend(m.kontrole(karta, teraz=teraz))
    return wyniki
