"""Listy danych wymaganych do opracowania: wczytywanie, warunki, pochodne karty, eksport do Markdown."""
import copy
import functools
import json
from dataclasses import dataclass
from importlib import resources

import jsonschema
import yaml

from . import karta as K

NAZWY_RODZAJOW = {"operat": "Operat przeciwpożarowy", "ozw": "Ocena zagrożenia wybuchem"}

FORMY = {
    "dokument": "dokument",
    "excel": "tabela Excel",
    "pytanie": "pytanie w e-mailu",
    "wizja": "wizja lokalna",
    "uzytkownik": "uzupełnia autor",
}

# Opis słowny warunków: (gdy prawda, gdy fałsz). Używany w e-mailu („Jeżeli … – …”) i w Markdown.
_POCHODNE_SLOWNIE = {
    "odpady_ciekle_palne": ("w zakładzie są magazynowane odpady ciekłe palne",
                            "w zakładzie nie są magazynowane odpady ciekłe palne"),
    "odpady_samonagrzewajace": ("w zakładzie są magazynowane odpady, które mogą ulegać samonagrzewaniu",
                                "w zakładzie nie są magazynowane odpady, które mogą ulegać samonagrzewaniu"),
    "odpady_wylacznie_niepalne": ("w zakładzie są magazynowane wyłącznie odpady niepalne",
                                  "w zakładzie są magazynowane także odpady palne"),
    "odpady_w_budynku": ("odpady są magazynowane w budynku",
                         "odpady nie są magazynowane w budynku"),
    "odpady_poza_budynkiem": ("odpady są magazynowane poza budynkiem (na placu lub pod wiatą)",
                              "odpady nie są magazynowane poza budynkiem"),
    "miejsca_chronione": ("miejsca magazynowania odpadów są chronione urządzeniami gaśniczymi",
                          "żadne miejsce magazynowania odpadów nie jest chronione urządzeniami gaśniczymi"),
    "pyly_palne": ("w zakładzie występują pyły palne",
                   "w zakładzie nie występują pyły palne"),
    "gazy_lub_ciecze_palne": ("w zakładzie występują gazy lub ciecze palne",
                              "w zakładzie nie występują gazy ani ciecze palne"),
    "tryb_aktualizacja": ("opracowanie jest aktualizacją poprzedniego",
                          "opracowanie jest nowe"),
    "hydranty_zewnetrzne": ("są hydranty zewnętrzne",
                            "nie ma hydrantów zewnętrznych"),
}

# Wartości kanoniczne kolumn, od których zależą pochodne; inne zapisy → wartość nieznana (None).
_POSTAC_ODPADU = {"ciekłe": "ciekłe", "ciekle": "ciekłe", "ciekły": "ciekłe", "ciecz": "ciekłe",
                  "stałe": "stałe", "stale": "stałe", "stały": "stałe"}
_PALNOSC = {"p": "P", "palne": "P", "palny": "P", "tak": "P", "n": "N", "niepalne": "N", "niepalny": "N",
            "nie": "N"}
_TAK_NIE = {"tak": True, "t": True, "nie": False, "n": False}
_POLOZENIE = {"budynek": "budynek", "w budynku": "budynek", "poza_budynkiem": "poza_budynkiem",
              "poza budynkiem": "poza_budynkiem", "plac": "poza_budynkiem", "wiata": "poza_budynkiem"}
_OCHRONA = {"brak": "brak", "nie": "brak", "polstale": "polstale", "półstałe": "polstale",
            "stale_samoczynne": "stale_samoczynne", "stałe samoczynne": "stale_samoczynne"}
_POSTAC_SUBSTANCJI = {"gaz": "gaz", "ciecz": "ciecz", "pył": "pyl", "pyl": "pyl"}
_ZRODLO_WODY = {"hydrant zewnętrzny": "hydrant", "hydrant zewnetrzny": "hydrant", "hydrant": "hydrant",
                "hydrant nadziemny": "hydrant", "hydrant podziemny": "hydrant",
                "zbiornik przeciwpożarowy": "zbiornik", "zbiornik": "zbiornik",
                "naturalne źródło wody": "naturalne", "inne": "inne"}


@dataclass
class PozycjaWymagana:
    wymaganie: dict
    dotyczy: bool | None


@functools.cache
def _schemat() -> dict:
    return json.loads(resources.files("zlecenia").joinpath("schematy/wymagania.schema.json").read_text("utf-8"))


@functools.cache
def _wczytaj(rodzaj: str) -> tuple:
    tekst = resources.files("zlecenia").joinpath(f"wymagania/{rodzaj}.yaml").read_text("utf-8")
    dane = yaml.safe_load(tekst)
    jsonschema.validate(dane, _schemat())
    if dane["rodzaj"] != rodzaj:
        raise ValueError(f"Plik wymagania/{rodzaj}.yaml ma rodzaj {dane['rodzaj']!r}")
    widziane = set()
    for w in dane["pozycje"]:
        if w["id"] in widziane:
            raise ValueError(f"Powtórzony identyfikator wymagania: {w['id']}")
        widziane.add(w["id"])
        if w["typ"] == "tabela":
            kolumny = [c["klucz"] for c in w["kolumny"]]
            if len(kolumny) != len(set(kolumny)):
                raise ValueError(f"Powtórzona kolumna w tabeli {w['id']}")
            if not set(w["klucz"]) <= set(kolumny):
                raise ValueError(f"Klucz tabeli {w['id']} spoza jej kolumn: {w['klucz']}")
    return tuple(dane["pozycje"])


def wczytaj_wymagania(rodzaj: str) -> list[dict]:
    if rodzaj not in K.RODZAJE:
        raise ValueError(f"Brak listy wymagań dla rodzaju {rodzaj!r} (dostępne: {', '.join(K.RODZAJE)})")
    return copy.deepcopy(list(_wczytaj(rodzaj)))


# --- pochodne -------------------------------------------------------------------------------------

def _kanon(wartosc, slownik: dict):
    if wartosc is None:
        return None
    if isinstance(wartosc, bool):
        wartosc = "tak" if wartosc else "nie"
    return slownik.get(str(wartosc).strip().lower())


def _wartosc_w_wierszu(wiersz: dict, kolumna: str, slownik: dict):
    """Wartość kanoniczna kolumny; wpis autora rozstrzyga; w wierszu sprzecznym poza tym tylko wtedy, gdy
    wszystkie warianty są zgodne."""
    autora = K.kolumny_autora(wiersz)
    if kolumna in autora:
        return _kanon(autora[kolumna], slownik)
    if wiersz.get("stan") == "sprzeczne" and wiersz.get("warianty"):
        wartosci = {_kanon(w["dane"].get(kolumna), slownik) for w in wiersz["warianty"]}
        return wartosci.pop() if len(wartosci) == 1 else None
    return _kanon(wiersz["dane"].get(kolumna), slownik)


def _wiersze(karta: dict, id: str) -> list[dict] | None:
    """Wiersze tabeli; None gdy tabela jest w stanie „brak” (nic nie wiadomo); [] gdy „nie dotyczy”."""
    rec = karta["pozycje"].get(id)
    if rec is None or rec["stan"] == "brak":
        return None
    if rec["stan"] == "nie_dotyczy":
        return []
    return K.wiersze_aktywne(rec)


def _ktorykolwiek(wiersze: list[dict] | None, warunek) -> bool | None:
    if wiersze is None:
        return None
    wyniki = [warunek(w) for w in wiersze]
    if any(w is True for w in wyniki):
        return True
    if any(w is None for w in wyniki):
        return None
    return False


def _kazdy(wiersze: list[dict] | None, warunek) -> bool | None:
    if not wiersze:
        return None
    wyniki = [warunek(w) for w in wiersze]
    if any(w is False for w in wyniki):
        return False
    if any(w is None for w in wyniki):
        return None
    return True


def _ciekly_palny(w: dict) -> bool | None:
    postac = _wartosc_w_wierszu(w, "postac", _POSTAC_ODPADU)
    palnosc = _wartosc_w_wierszu(w, "palne", _PALNOSC)
    if postac == "stałe" or palnosc == "N":
        return False
    if postac == "ciekłe" and palnosc == "P":
        return True
    return None


def _rowna(kolumna: str, slownik: dict, oczekiwana):
    def warunek(w: dict) -> bool | None:
        v = _wartosc_w_wierszu(w, kolumna, slownik)
        return None if v is None else v == oczekiwana
    return warunek


def _jedna_z(kolumna: str, slownik: dict, oczekiwane: set):
    def warunek(w: dict) -> bool | None:
        v = _wartosc_w_wierszu(w, kolumna, slownik)
        return None if v is None else v in oczekiwane
    return warunek


def pochodne(karta: dict) -> dict[str, bool | None]:
    """Fakty o obiekcie wyprowadzone z tabel karty; None = jeszcze nie wiadomo. Nie zmienia karty."""
    odpady = _wiersze(karta, "odpady.wykaz")
    miejsca = _wiersze(karta, "miejsca.wykaz")
    substancje = _wiersze(karta, "ozw.substancje")
    woda = _wiersze(karta, "woda.zrodla")
    return {
        "odpady_ciekle_palne": _ktorykolwiek(odpady, _ciekly_palny),
        "odpady_samonagrzewajace": _ktorykolwiek(odpady, _rowna("samonagrzewanie", _TAK_NIE, True)),
        "odpady_wylacznie_niepalne": _kazdy(odpady, _rowna("palne", _PALNOSC, "N")),
        "odpady_w_budynku": _ktorykolwiek(miejsca, _rowna("polozenie", _POLOZENIE, "budynek")),
        "odpady_poza_budynkiem": _ktorykolwiek(miejsca, _rowna("polozenie", _POLOZENIE, "poza_budynkiem")),
        "miejsca_chronione": _ktorykolwiek(miejsca, _jedna_z("ochrona", _OCHRONA, {"polstale", "stale_samoczynne"})),
        "pyly_palne": _ktorykolwiek(substancje, _rowna("postac", _POSTAC_SUBSTANCJI, "pyl")),
        "gazy_lub_ciecze_palne": _ktorykolwiek(substancje, _jedna_z("postac", _POSTAC_SUBSTANCJI,
                                                                    {"gaz", "ciecz"})),
        "tryb_aktualizacja": karta["metryka"]["tryb"] == "aktualizacja",
        "hydranty_zewnetrzne": _ktorykolwiek(woda, _rowna("rodzaj", _ZRODLO_WODY, "hydrant")),
    }


_KOLUMNY_AUTORA_ODPADOW = (("palne", _PALNOSC), ("samonagrzewanie", _TAK_NIE))


def nieustalone_kolumny_odpadow(karta: dict) -> list[str]:
    """Kolumny wykazu odpadów ustalane przez autora (palne, samonagrzewanie), nieznane w każdym aktywnym wierszu."""
    if karta["metryka"]["rodzaj"] != "operat":
        return []
    wiersze = _wiersze(karta, "odpady.wykaz")
    if not wiersze:
        return []
    return [kolumna for kolumna, slownik in _KOLUMNY_AUTORA_ODPADOW
            if all(_wartosc_w_wierszu(w, kolumna, slownik) is None for w in wiersze)]


# --- warunki --------------------------------------------------------------------------------------

def _ocen(gdy: dict | None, karta: dict, poch: dict) -> bool | None:
    if not gdy:
        return True
    if "wszystkie" in gdy:
        wyniki = [_ocen(g, karta, poch) for g in gdy["wszystkie"]]
        if any(w is False for w in wyniki):
            return False
        return None if any(w is None for w in wyniki) else True
    if "pochodna" in gdy:
        if gdy["pochodna"] not in poch:
            raise ValueError(f"Nieznana pochodna w warunku: {gdy['pochodna']!r}")
        wartosc = poch[gdy["pochodna"]]
        if wartosc is None:
            return gdy.get("nieznane")  # np. nieznane: false – nie pytać, dopóki fakt nie jest znany
        return wartosc == gdy["rowne"]
    if "pozycja" in gdy:
        rec = karta["pozycje"].get(gdy["pozycja"])
        if rec is None or rec["stan"] in ("brak", "sprzeczne"):
            return None
        if rec["stan"] == "nie_dotyczy":
            return False
        oczekiwane = gdy["jedna_z"] if "jedna_z" in gdy else [gdy["rowne"]]
        return any(K.rowne(rec["wartosc"], None, o, None) for o in oczekiwane)
    raise ValueError(f"Nieznana postać warunku: {gdy!r}")


def ocen_warunek(gdy: dict | None, karta: dict) -> bool | None:
    return _ocen(gdy, karta, pochodne(karta))


def opis_warunku(gdy: dict | None, wymagania: list[dict] | None = None, karta: dict | None = None) -> str:
    """Warunek słowami, np. „w zakładzie są magazynowane odpady ciekłe palne”. Pusty, gdy brak warunku.
    Z kartą pomija części warunku „wszystkie”, które już są spełnione."""
    if not gdy:
        return ""
    if "wszystkie" in gdy:
        czesci = gdy["wszystkie"]
        if karta is not None:
            poch = pochodne(karta)
            czesci = [g for g in czesci if _ocen(g, karta, poch) is not True] or czesci
        return " i ".join(opis_warunku(g, wymagania) for g in czesci)
    if "pochodna" in gdy:
        prawda, falsz = _POCHODNE_SLOWNIE[gdy["pochodna"]]
        return prawda if gdy["rowne"] else falsz
    if "opis" in gdy:
        return gdy["opis"]
    nazwa = next((w["nazwa"] for w in wymagania or [] if w["id"] == gdy["pozycja"]), gdy["pozycja"])

    def slownie(r):
        return ("tak" if r else "nie") if isinstance(r, bool) else str(r)
    wartosc = " albo ".join(map(slownie, gdy["jedna_z"])) if "jedna_z" in gdy else slownie(gdy["rowne"])
    return f"{nazwa[:1].lower()}{nazwa[1:]}: {wartosc}"


def pozycje_dla(karta: dict) -> list[PozycjaWymagana]:
    """Pozycje listy wymagań, które dotyczą obiektu (True) lub jeszcze nie wiadomo (None), w kolejności pliku."""
    poch = pochodne(karta)
    wynik = []
    for w in wczytaj_wymagania(karta["metryka"]["rodzaj"]):
        rec = karta["pozycje"].get(w["id"])
        if rec is not None and rec["stan"] == "nie_dotyczy":
            continue
        dotyczy = _ocen(w.get("gdy"), karta, poch)
        if dotyczy is not False:
            wynik.append(PozycjaWymagana(wymaganie=w, dotyczy=dotyczy))
    return wynik


# --- Markdown -------------------------------------------------------------------------------------

def _komorka(tekst) -> str:
    return str(tekst if tekst is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def wymagania_md(rodzaj: str) -> str:
    lista = wczytaj_wymagania(rodzaj)
    w = [
        f"# Dane wymagane – {NAZWY_RODZAJOW[rodzaj]}",
        "",
        "Plik generowany z `zlecenia/wymagania/{0}.yaml` poleceniem "
        "`python -m zlecenia wymagania-md --rodzaj {0}` – zmiany wprowadza się w pliku YAML.".format(rodzaj),
        "",
        "Formy pozyskania: " + "; ".join(FORMY.values())
        + ". Pozycje „wizja lokalna” i „uzupełnia autor” nie trafiają do e-maili.",
        "",
        "| id | nazwa | forma | obowiązkowa | warunek | podstawa | opis dla kontrahenta |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in lista:
        w.append("| " + " | ".join([
            f"`{p['id']}`", _komorka(p["nazwa"]), FORMY[p["forma"]], "tak" if p["obowiazkowa"] else "nie",
            _komorka(opis_warunku(p.get("gdy"), lista)), _komorka(p.get("podstawa")),
            _komorka(p.get("opis_dla_kontrahenta")),
        ]) + " |")
    tabele = [p for p in lista if p["typ"] == "tabela"]
    if tabele:
        w += ["", "## Kolumny tabel", ""]
        for p in tabele:
            w += [f"### `{p['id']}` – {p['nazwa']}", "",
                  f"Wiersz identyfikują kolumny: {', '.join(p['klucz'])}.", "",
                  "| kolumna | nazwa | typ | jednostka | opcje | w tabeli dla kontrahenta |",
                  "|---|---|---|---|---|---|"]
            for c in p["kolumny"]:
                w.append("| " + " | ".join([
                    f"`{c['klucz']}`", _komorka(c["nazwa"]), c["typ"], _komorka(c.get("jednostka")),
                    _komorka(" / ".join(c.get("opcje", []))), "tak" if c.get("dla_kontrahenta") else "nie",
                ]) + " |")
            w.append("")
    return "\n".join(w).rstrip() + "\n"
