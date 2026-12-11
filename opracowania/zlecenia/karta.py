"""Karta zlecenia: jedyne źródło prawdy o danych zebranych do opracowania.

Zasady (spec pkt 3, 6.3): każda wartość ma źródło; rozbieżności nie są rozstrzygane
automatycznie (stan `sprzeczne`); decyzji użytkownika odczyt nie zmienia.
"""

import json
from importlib import resources
from pathlib import Path

import jsonschema

from .liczby import NiezgodnaJednostka, przelicz

ZRODLA = ("I", "P", "B", "O", "K", "Z")
STANY = ("brak", "otrzymano", "niepewne", "do_potwierdzenia", "sprzeczne", "nie_dotyczy", "decyzja")
RODZAJE = ("operat", "ozw")
TRYBY = ("nowe", "aktualizacja")
PLIK = "zlecenie.json"
_ZRODLA_POTWIERDZAJACE = ("P", "B", "K", "I")
_TOLERANCJA = 0.005


def _schemat() -> dict:
    return json.loads(resources.files("zlecenia").joinpath("schematy/zlecenie.schema.json").read_text("utf-8"))


def nowa_karta(*, rodzaj: str, tryb: str, zaklad: str, adres: str, kontrahent: str, kontakty: list[str],
               folder_dropbox: str, teraz: str) -> dict:
    if rodzaj not in RODZAJE:
        raise ValueError(f"Nieznany rodzaj opracowania: {rodzaj!r} (dozwolone: {', '.join(RODZAJE)})")
    if tryb not in TRYBY:
        raise ValueError(f"Nieznany tryb: {tryb!r} (dozwolone: {', '.join(TRYBY)})")
    return {
        "wersja_schematu": 1,
        "metryka": {
            "rodzaj": rodzaj, "tryb": tryb, "zaklad": zaklad, "adres": adres, "kontrahent": kontrahent,
            "kontakty": list(kontakty), "folder_dropbox": folder_dropbox, "data_zalozenia": teraz,
            "stan_prawny_wt": None, "autor": None, "osoba_podpisujaca": None, "watek_gmail": None,
            "link_przesylania": None, "poprzednie_opracowanie": None,
        },
        "dokumenty": [],
        "pozycje": {},
        "korespondencja": [],
    }


def waliduj(karta: dict) -> None:
    jsonschema.validate(karta, _schemat())


def wczytaj(katalog: Path) -> dict:
    karta = json.loads((Path(katalog) / PLIK).read_text("utf-8"))
    waliduj(karta)
    return karta


def zapisz(karta: dict, katalog: Path) -> None:
    waliduj(karta)
    katalog = Path(katalog)
    katalog.mkdir(parents=True, exist_ok=True)
    tmp = katalog / (PLIK + ".tmp")
    tmp.write_text(json.dumps(karta, ensure_ascii=False, indent=2), "utf-8")
    tmp.replace(katalog / PLIK)


def pozycja(karta: dict, id: str) -> dict:
    return karta["pozycje"].setdefault(id, {
        "stan": "brak", "wartosc": None, "jednostka": None, "zrodlo": None, "dokument": None,
        "strona": None, "pewnosc": None, "warianty": [], "potwierdzenia": [], "uzasadnienie": None,
        "historia": [],
    })


def rowne(a, ja: str | None, b, jb: str | None) -> bool:
    """Równość wartości z dwóch źródeł: liczby z tolerancją 0,5 % po przeliczeniu, teksty po normalizacji."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if ja and jb and ja != jb:
            try:
                b = przelicz(b, jb, ja)
            except NiezgodnaJednostka:
                return False
        if a == b:
            return True
        return abs(a - b) <= _TOLERANCJA * max(abs(a), abs(b))
    if isinstance(a, str) and isinstance(b, str):
        return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()
    return a == b


def _historia(rec: dict, autor: str, zmiana: str, teraz: str) -> None:
    rec["historia"].append({"czas": teraz, "autor": autor, "zmiana": zmiana})


def _wariant(wartosc, jednostka, zrodlo, dokument, strona, pewnosc) -> dict:
    return {"wartosc": wartosc, "jednostka": jednostka, "zrodlo": zrodlo, "dokument": dokument,
            "strona": strona, "pewnosc": pewnosc}


def _sprawdz_zrodlo(zrodlo: str) -> None:
    if zrodlo not in ZRODLA:
        raise ValueError(f"Nieznane źródło danych: {zrodlo!r} (dozwolone: {', '.join(ZRODLA)})")


def ustaw_wartosc(karta: dict, id: str, wartosc, *, jednostka: str | None, zrodlo: str, dokument: str | None,
                  strona: int | None, pewnosc: str = "wysoka", stan: str | None = None, autor: str = "odczyt",
                  teraz: str) -> str:
    _sprawdz_zrodlo(zrodlo)
    rec = pozycja(karta, id)
    nowy = _wariant(wartosc, jednostka, zrodlo, dokument, strona, pewnosc)
    opis = f"{wartosc!r} {jednostka or ''} [{zrodlo}] z {dokument or '-'}".strip()

    if rec["stan"] in ("decyzja", "nie_dotyczy"):
        rec["warianty"].append(nowy)
        _historia(rec, autor, f"pominięto (stan {rec['stan']}): {opis}", teraz)
        return rec["stan"]

    if rec["stan"] == "brak" and rec["wartosc"] is None and not rec["warianty"]:
        rec.update(wartosc=wartosc, jednostka=jednostka, zrodlo=zrodlo, dokument=dokument, strona=strona,
                   pewnosc=pewnosc)
        rec["stan"] = stan or ("niepewne" if pewnosc == "niska" else "otrzymano")
        _historia(rec, autor, f"ustawiono {opis}", teraz)
        return rec["stan"]

    if rec["stan"] == "sprzeczne":
        for w in rec["warianty"]:
            if w["dokument"] == dokument:
                w.update(nowy)
                break
        else:
            rec["warianty"].append(nowy)
        _historia(rec, autor, f"wariant {opis}", teraz)
        return rec["stan"]

    if dokument is not None and dokument == rec["dokument"]:
        rec.update(wartosc=wartosc, jednostka=jednostka, zrodlo=zrodlo, strona=strona, pewnosc=pewnosc)
        if stan:
            rec["stan"] = stan
        elif pewnosc == "niska":
            rec["stan"] = "niepewne"
        elif rec["stan"] == "niepewne":
            rec["stan"] = "otrzymano"
        _historia(rec, autor, f"zastąpiono {opis}", teraz)
        return rec["stan"]

    if rowne(rec["wartosc"], rec["jednostka"], wartosc, jednostka):
        if dokument and dokument not in rec["potwierdzenia"]:
            rec["potwierdzenia"].append(dokument)
        if (rec["stan"] in ("do_potwierdzenia", "niepewne") and zrodlo in _ZRODLA_POTWIERDZAJACE
                and pewnosc != "niska" and stan != "do_potwierdzenia"):
            rec["stan"] = "otrzymano"
        _historia(rec, autor, f"potwierdzono {opis}", teraz)
        return rec["stan"]

    rec["warianty"] = [_wariant(rec["wartosc"], rec["jednostka"], rec["zrodlo"], rec["dokument"], rec["strona"],
                                rec["pewnosc"]), nowy]
    rec["stan"] = "sprzeczne"
    _historia(rec, autor, f"sprzeczność: {opis}", teraz)
    return rec["stan"]


def _stan_tabeli(rec: dict) -> str:
    if rec["stan"] in ("decyzja", "nie_dotyczy"):
        return rec["stan"]
    stany = {w["stan"] for w in rec["wiersze"]}
    for s in ("sprzeczne", "niepewne", "do_potwierdzenia"):
        if s in stany:
            return s
    return "otrzymano" if rec["wiersze"] else "brak"


def kolumny_sprzeczne(wiersz: dict) -> list[str]:
    """Kolumny wiersza, w których co najmniej dwa warianty podają różne (niepuste) wartości."""
    kolumny = list(dict.fromkeys(k for v in wiersz.get("warianty", []) for k in v["dane"]))
    wynik = []
    for k in kolumny:
        wartosci = [v["dane"][k] for v in wiersz["warianty"] if v["dane"].get(k) is not None]
        if any(not rowne(wartosci[0], None, x, None) for x in wartosci[1:]):
            wynik.append(k)
    return wynik


def _dane_rowne(stare: dict, nowe: dict) -> bool:
    return all(rowne(stare[k], None, v, None) for k, v in nowe.items() if k in stare and v is not None
               and stare[k] is not None)


def dodaj_wiersz(karta: dict, id: str, dane: dict, *, klucz: list[str], zrodlo: str, dokument: str | None,
                 strona: int | None, pewnosc: str = "wysoka", stan: str | None = None, autor: str = "odczyt",
                 teraz: str) -> str:
    _sprawdz_zrodlo(zrodlo)
    rec = pozycja(karta, id)
    rec.setdefault("wiersze", [])
    wartosci_klucza = [dane.get(k) for k in klucz]
    if any(v is None for v in wartosci_klucza):
        raise ValueError(f"Wiersz pozycji {id} bez wartości klucza {klucz}: {dane}")
    opis = f"wiersz {wartosci_klucza} [{zrodlo}] z {dokument or '-'}"

    wiersz = next((w for w in rec["wiersze"] if len(w["klucz"]) == len(wartosci_klucza)
                   and all(rowne(a, None, b, None) for a, b in zip(w["klucz"], wartosci_klucza))), None)
    if wiersz is None:
        wiersz = {"klucz": wartosci_klucza, "dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument,
                  "strona": strona, "pewnosc": pewnosc, "potwierdzenia": [], "warianty": [],
                  "stan": stan or ("niepewne" if pewnosc == "niska" else "otrzymano")}
        rec["wiersze"].append(wiersz)
        _historia(rec, autor, f"dodano {opis}", teraz)
    elif wiersz["stan"] == "decyzja":
        wiersz["warianty"].append({"dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument, "strona": strona})
        _historia(rec, autor, f"pominięto (wiersz rozstrzygnięty decyzją): {opis}", teraz)
    elif wiersz["stan"] == "sprzeczne":
        for w in wiersz["warianty"]:
            if w["dokument"] == dokument:
                w.update(dane=dict(dane), zrodlo=zrodlo, strona=strona)
                break
        else:
            wiersz["warianty"].append({"dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument, "strona": strona})
        _historia(rec, autor, f"wariant {opis}", teraz)
    elif dokument is not None and dokument == wiersz["dokument"]:
        wiersz.update(dane=dict(dane), zrodlo=zrodlo, strona=strona, pewnosc=pewnosc)
        if stan:
            wiersz["stan"] = stan
        elif pewnosc == "niska":
            wiersz["stan"] = "niepewne"
        elif wiersz["stan"] == "niepewne":
            wiersz["stan"] = "otrzymano"
        _historia(rec, autor, f"zastąpiono {opis}", teraz)
    elif _dane_rowne(wiersz["dane"], dane):
        for k, v in dane.items():
            if wiersz["dane"].get(k) is None and v is not None:
                wiersz["dane"][k] = v
        if dokument and dokument not in wiersz["potwierdzenia"]:
            wiersz["potwierdzenia"].append(dokument)
        if (wiersz["stan"] in ("do_potwierdzenia", "niepewne") and zrodlo in _ZRODLA_POTWIERDZAJACE
                and pewnosc != "niska" and stan != "do_potwierdzenia"):
            wiersz["stan"] = "otrzymano"
        _historia(rec, autor, f"potwierdzono {opis}", teraz)
    else:
        wiersz["warianty"] = [
            {"dane": dict(wiersz["dane"]), "zrodlo": wiersz["zrodlo"], "dokument": wiersz["dokument"],
             "strona": wiersz.get("strona")},
            {"dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument, "strona": strona},
        ]
        wiersz["stan"] = "sprzeczne"
        _historia(rec, autor, f"sprzeczność: {opis}", teraz)

    rec["stan"] = _stan_tabeli(rec)
    return wiersz["stan"]


def decyzja(karta: dict, id: str, *, wartosc=None, wariant: int | None = None, uzasadnienie: str, teraz: str,
            jednostka: str | None = None, zrodlo: str | None = None) -> None:
    """Rozstrzygnięcie użytkownika: wybór wariantu (numer od 1) albo wartość podana wprost."""
    rec = pozycja(karta, id)
    if wariant is not None:
        if not 1 <= wariant <= len(rec["warianty"]):
            raise ValueError(f"Pozycja {id} nie ma wariantu nr {wariant}")
        w = rec["warianty"][wariant - 1]
        rec.update(wartosc=w["wartosc"], jednostka=w.get("jednostka"), zrodlo=w["zrodlo"],
                   dokument=w["dokument"], strona=w.get("strona"))
    elif wartosc is not None:
        if zrodlo is not None:
            _sprawdz_zrodlo(zrodlo)
        rec.update(wartosc=wartosc, jednostka=jednostka, zrodlo=zrodlo, dokument=None, strona=None)
    else:
        raise ValueError("Decyzja wymaga wartości albo numeru wariantu")
    rec["stan"] = "decyzja"
    rec["uzasadnienie"] = uzasadnienie
    _historia(rec, "uzytkownik", f"decyzja: {rec['wartosc']!r} – {uzasadnienie}", teraz)


def decyzja_wiersza(karta: dict, id: str, klucz: list, *, wariant: int, uzasadnienie: str, teraz: str) -> None:
    """Rozstrzygnięcie użytkownika dla wiersza tabeli: wybór wariantu (numer od 1); wiersz dostaje stan „decyzja”."""
    rec = pozycja(karta, id)
    wiersz = next((w for w in rec.get("wiersze", []) if len(w["klucz"]) == len(klucz)
                   and all(rowne(a, None, b, None) for a, b in zip(w["klucz"], klucz))), None)
    if wiersz is None:
        raise ValueError(f"Pozycja {id} nie ma wiersza {' / '.join(map(str, klucz))}")
    if not 1 <= wariant <= len(wiersz["warianty"]):
        raise ValueError(f"Wiersz {' / '.join(map(str, klucz))} pozycji {id} nie ma wariantu nr {wariant}")
    w = wiersz["warianty"][wariant - 1]
    wiersz.update(dane=dict(w["dane"]), zrodlo=w["zrodlo"], dokument=w["dokument"], strona=w.get("strona"),
                  stan="decyzja", uzasadnienie=uzasadnienie)
    rec["stan"] = _stan_tabeli(rec)
    _historia(rec, "uzytkownik", f"decyzja dla wiersza {wiersz['klucz']}: wariant {wariant} – {uzasadnienie}", teraz)


def nie_dotyczy(karta: dict, id: str, *, uzasadnienie: str, teraz: str) -> None:
    rec = pozycja(karta, id)
    rec["stan"] = "nie_dotyczy"
    rec["uzasadnienie"] = uzasadnienie
    _historia(rec, "uzytkownik", f"nie dotyczy – {uzasadnienie}", teraz)
