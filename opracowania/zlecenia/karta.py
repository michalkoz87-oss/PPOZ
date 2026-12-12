"""Karta zlecenia: jedyne źródło prawdy o danych zebranych do opracowania.

Zasady (spec pkt 3, 6.3): każda wartość ma źródło; rozbieżności nie są rozstrzygane
automatycznie (stan `sprzeczne`); decyzji użytkownika odczyt nie zmienia.
"""

import base64
import gzip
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


def spakuj(karta: dict) -> str:
    """Karta jako jedna linia tekstu ASCII (JSON → gzip → base64) do zapisu w Dropboxie zwykłym plikiem
    tekstowym; ok. 8 razy mniejsza niż JSON z wcięciami."""
    dane = json.dumps(karta, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gzip.compress(dane, mtime=0)).decode("ascii")


def rozpakuj(tekst: str) -> dict:
    """Odwrotność `spakuj`; sprawdza kartę ze schematem."""
    try:
        karta = json.loads(gzip.decompress(base64.b64decode("".join(tekst.split()), validate=True)))
    except (ValueError, OSError, EOFError) as e:
        raise ValueError(f"Plik nie jest spakowaną kartą zlecenia ({type(e).__name__})") from None
    waliduj(karta)
    return karta


def pozycja(karta: dict, id: str) -> dict:
    return karta["pozycje"].setdefault(id, {
        "stan": "brak", "wartosc": None, "jednostka": None, "zrodlo": None, "dokument": None,
        "strona": None, "pewnosc": None, "warianty": [], "potwierdzenia": [], "uzasadnienie": None,
        "historia": [], "wklady": [],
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


def _potwierdza(rec: dict, c: dict) -> bool:
    """Czy wkład `c` zgodny z wartością rekordu podnosi stan niepewne/do_potwierdzenia do otrzymano.

    Dokument nie potwierdza sam siebie (druga strona tego samego dokumentu to nie niezależne źródło). Wiersz
    niejednoznaczny (kilka pasujących wierszy) zostaje niepewny, dopóki nie przypisze go użytkownik."""
    inny = c["dokument"] is None or c["dokument"] != rec["dokument"]
    return (inny and not rec.get("niejednoznaczny") and rec["stan"] in ("do_potwierdzenia", "niepewne") and c["zrodlo"] in _ZRODLA_POTWIERDZAJACE
            and c["pewnosc"] != "niska" and c["stan"] != "do_potwierdzenia")


def _dopisz_potwierdzenie(rec: dict, c: dict) -> None:
    if c["dokument"] and c["dokument"] != rec["dokument"] and c["dokument"] not in rec["potwierdzenia"]:
        rec["potwierdzenia"].append(c["dokument"])


# --- pozycje z jedną wartością ---------------------------------------------------------------------
# Każdy wkład (odczyt dokumentu, wpis użytkownika) zostaje w `wklady`; pola wartości, stan, warianty
# i potwierdzenia wynikają z kolejnych wkładów. Ponowny odczyt dokumentu usuwa jego wkłady
# (`usun_wklad`) i odtwarza pozycję z pozostałych.

def _dolacz_do_pozycji(rec: dict, c: dict) -> str:
    nowy = _wariant(c["wartosc"], c["jednostka"], c["zrodlo"], c["dokument"], c["strona"], c["pewnosc"])
    if rec["stan"] == "brak" and rec["wartosc"] is None and not rec["warianty"]:
        rec.update(wartosc=c["wartosc"], jednostka=c["jednostka"], zrodlo=c["zrodlo"], dokument=c["dokument"],
                   strona=c["strona"], pewnosc=c["pewnosc"])
        rec["stan"] = c["stan"] or ("niepewne" if c["pewnosc"] == "niska" else "otrzymano")
        return "ustawiono"
    if rec["stan"] == "sprzeczne":
        rec["warianty"].append(nowy)
        return "wariant"
    if rowne(rec["wartosc"], rec["jednostka"], c["wartosc"], c["jednostka"]):
        if _potwierdza(rec, c):
            rec["stan"] = "otrzymano"
        _dopisz_potwierdzenie(rec, c)
        return "potwierdzono"
    rec["warianty"] = [_wariant(rec["wartosc"], rec["jednostka"], rec["zrodlo"], rec["dokument"], rec["strona"],
                                rec["pewnosc"]), nowy]
    rec["stan"] = "sprzeczne"
    return "sprzeczność:"


def _odtworz_pozycje(rec: dict) -> None:
    rec.update(stan="brak", wartosc=None, jednostka=None, zrodlo=None, dokument=None, strona=None, pewnosc=None,
               warianty=[], potwierdzenia=[])
    for c in rec["wklady"]:
        _dolacz_do_pozycji(rec, c)


def ustaw_wartosc(karta: dict, id: str, wartosc, *, jednostka: str | None, zrodlo: str, dokument: str | None,
                  strona: int | None, pewnosc: str = "wysoka", stan: str | None = None, autor: str = "odczyt",
                  teraz: str) -> str:
    """Dopisuje wkład do pozycji. Wpis użytkownika bez dokumentu zastępuje jego wcześniejszy wpis z tym
    samym źródłem (poprawka), zamiast tworzyć sprzeczność z samym sobą."""
    _sprawdz_zrodlo(zrodlo)
    rec = pozycja(karta, id)
    wklady = rec.setdefault("wklady", [])
    c = {"wartosc": wartosc, "jednostka": jednostka, "zrodlo": zrodlo, "dokument": dokument, "strona": strona,
         "pewnosc": pewnosc, "stan": stan, "autor": autor}
    opis = f"{wartosc!r} {jednostka or ''} [{zrodlo}] z {dokument or '-'}".replace("  ", " ")

    if rec["stan"] in ("decyzja", "nie_dotyczy"):
        wklady.append(c)
        rec["warianty"].append(_wariant(wartosc, jednostka, zrodlo, dokument, strona, pewnosc))
        _historia(rec, autor, f"pominięto (stan {rec['stan']}): {opis}", teraz)
        return rec["stan"]

    def wlasny(w):
        return w["autor"] == "uzytkownik" and w["dokument"] is None and w["zrodlo"] == zrodlo

    if autor == "uzytkownik" and dokument is None and any(wlasny(w) for w in wklady):
        wklady[:] = [w for w in wklady if not wlasny(w)] + [c]
        _odtworz_pozycje(rec)
        _historia(rec, autor, f"poprawiono {opis}", teraz)
        return rec["stan"]

    wklady.append(c)
    _historia(rec, autor, f"{_dolacz_do_pozycji(rec, c)} {opis}", teraz)
    return rec["stan"]


# --- tabele (pozycje z wierszami) ------------------------------------------------------------------

def _stan_tabeli(rec: dict) -> str:
    if rec["stan"] in ("decyzja", "nie_dotyczy"):
        return rec["stan"]
    aktywne = wiersze_aktywne(rec)
    stany = {w["stan"] for w in aktywne}
    for s in ("sprzeczne", "niepewne", "do_potwierdzenia"):
        if s in stany:
            return s
    return "otrzymano" if aktywne else "brak"


def wiersze_aktywne(rec: dict) -> list[dict]:
    """Wiersze tabeli bez wyłączonych przez użytkownika („nie dotyczy”)."""
    return [w for w in rec.get("wiersze", []) if w["stan"] != "nie_dotyczy"]


def opis_klucza(klucz: list) -> str:
    """Klucz wiersza do tekstu, np. „15 01 01 / MM1”; brakująca część jako „–”."""
    return " / ".join("–" if v is None else str(v) for v in klucz)


def kolumny_sprzeczne(wiersz: dict) -> list[str]:
    """Kolumny wiersza, w których co najmniej dwa warianty podają różne (niepuste) wartości."""
    kolumny = list(dict.fromkeys(k for v in wiersz.get("warianty", []) for k in v["dane"]))
    wynik = []
    for k in kolumny:
        wartosci = [v["dane"][k] for v in wiersz["warianty"] if v["dane"].get(k) is not None]
        if any(not rowne(wartosci[0], None, x, None) for x in wartosci[1:]):
            wynik.append(k)
    return wynik


def _rozne(warianty: list[dict]) -> bool:
    if warianty and "dane" in warianty[0]:
        return bool(kolumny_sprzeczne({"warianty": warianty}))
    return any(not rowne(warianty[0]["wartosc"], warianty[0].get("jednostka"), v["wartosc"], v.get("jednostka"))
               for v in warianty[1:])


def warianty_obecne(karta: dict, rec: dict) -> list[dict]:
    """Warianty pozycji albo wiersza bez wariantów z poprzedniego opracowania – gdy zostają co najmniej dwa;
    inaczej wszystkie (sprzeczność wewnątrz poprzedniego opracowania też trzeba pokazać)."""
    poprzednie = {d["id"] for d in karta["dokumenty"] if d.get("rodzaj") == "poprzednie_opracowanie"}
    obecne = [v for v in rec["warianty"] if v["dokument"] not in poprzednie]
    return obecne if len(obecne) >= 2 else rec["warianty"]


def zmiana_wzgledem_poprzedniego(karta: dict, rec: dict) -> bool:
    """Sprzeczność wynika tylko z tego, że obecne dane (jednakowe) różnią się od poprzedniego opracowania –
    w aktualizacji to zmiana do przyjęcia przez użytkownika, nie pytanie do kontrahenta."""
    if rec.get("stan") != "sprzeczne":
        return False
    poprzednie = {d["id"] for d in karta["dokumenty"] if d.get("rodzaj") == "poprzednie_opracowanie"}
    obecne = [v for v in rec["warianty"] if v["dokument"] not in poprzednie]
    return 0 < len(obecne) < len(rec["warianty"]) and not _rozne(obecne)


def _dane_rowne(stare: dict, nowe: dict) -> bool:
    return all(rowne(stare[k], None, v, None) for k, v in nowe.items() if k in stare and v is not None
               and stare[k] is not None)


def _uzupelnij(dane: dict, nowe: dict) -> None:
    for k, v in nowe.items():
        if dane.get(k) is None and v is not None:
            dane[k] = v


def _klucz_rowny(a: list, b: list) -> bool:
    return len(a) == len(b) and all((x is None) == (y is None) and (x is None or rowne(x, None, y, None))
                                    for x, y in zip(a, b))


def _klucz_zgodny(a: list, b: list) -> bool:
    return len(a) == len(b) and all(x is None or y is None or rowne(x, None, y, None) for x, y in zip(a, b))


def _dopasuj_wiersz(wiersze: list, klucz: list) -> tuple[dict | None, bool]:
    """Wiersz o tym samym kluczu; inaczej jedyny wiersz o kluczu zgodnym (brakujące kolumny klucza
    uzupełniają się wzajemnie). Zwraca też, czy dopasowanie było niejednoznaczne."""
    for w in wiersze:
        if _klucz_rowny(w["klucz"], klucz):
            return w, False
    zgodne = [w for w in wiersze if _klucz_zgodny(w["klucz"], klucz)]
    if len(zgodne) == 1:
        return zgodne[0], False
    return None, len(zgodne) > 1


def _wariant_wiersza(c: dict) -> dict:
    return {"dane": dict(c["dane"]), "zrodlo": c["zrodlo"], "dokument": c["dokument"], "strona": c["strona"]}


def znajdz_wiersz(rec: dict, klucz: list) -> dict | None:
    """Wiersz tabeli o dokładnie tym kluczu (brakujące części muszą się zgadzać) albo None."""
    return next((w for w in rec.get("wiersze", []) if _klucz_rowny(w["klucz"], list(klucz))), None)


def _znajdz_wiersz(rec: dict, id: str, klucz: list) -> dict:
    for w in rec.get("wiersze", []):
        if _klucz_rowny(w["klucz"], list(klucz)):
            return w
    raise ValueError(f"Pozycja {id} nie ma wiersza {' / '.join('–' if v is None else str(v) for v in klucz)}")


def _dolacz_do_wiersza(wiersz: dict, c: dict, dotychczasowe: list) -> str:
    """Dołącza wkład `c` (ostatni z `dotychczasowe`) do wiersza o stanie innym niż decyzja/nie_dotyczy."""
    for i, v in enumerate(c["klucz"]):
        if wiersz["klucz"][i] is None and v is not None:
            wiersz["klucz"][i] = v
    if wiersz["stan"] == "sprzeczne":
        wiersz["warianty"].append(_wariant_wiersza(c))
        _uzupelnij(wiersz["dane"], c["dane"])
        return "wariant"
    if _dane_rowne(wiersz["dane"], c["dane"]):
        _uzupelnij(wiersz["dane"], c["dane"])
        if _potwierdza(wiersz, c):
            wiersz["stan"] = "otrzymano"
        _dopisz_potwierdzenie(wiersz, c)
        return "potwierdzono"
    _uzupelnij(wiersz["dane"], c["dane"])
    wiersz["warianty"] = [_wariant_wiersza(w) for w in dotychczasowe]
    wiersz["stan"] = "sprzeczne"
    return "sprzeczność:"


def _wpis_uzytkownika(c: dict) -> bool:
    """Wpis użytkownika w kolumnach wiersza (`ustaw_w_wierszach`), bez dokumentu."""
    return c.get("autor") == "uzytkownik" and c.get("dokument") is None


def _wpis_autora(c: dict) -> bool:
    """Wpis użytkownika w kolumnie, którą ustala autor (np. palność): nadpisuje kolumnę, nie tworzy sprzeczności.
    Wpis w kolumnie kontrahenta (`nadpisuje: false`) jest zwykłym wkładem – może dać sprzeczność z dokumentem."""
    return _wpis_uzytkownika(c) and c.get("nadpisuje", True)


def kolumny_autora(wiersz: dict) -> dict:
    """Kolumny wiersza ustalone wpisem autora: {kolumna: wartość}; późniejszy wpis zastępuje wcześniejszy."""
    wynik = {}
    for c in wiersz.get("wklady") or []:
        if _wpis_autora(c):
            wynik.update(c["dane"])
    return wynik


def wpisy_autora(wiersz: dict) -> dict:
    """Obowiązujące wpisy autora w kolumnach wiersza: {kolumna: wkład, z którego pochodzi wartość}."""
    wynik = {}
    for c in wiersz.get("wklady") or []:
        if _wpis_autora(c):
            wynik.update({k: c for k in c["dane"]})
    return wynik


def _odtworz_wiersz(wiersz: dict) -> None:
    """Stan wiersza z kolejnych wkładów: najpierw dokumentów, potem wpisów użytkownika w kolumnach kontrahenta.
    Kolumny ustalone przez autora nie biorą udziału w porównaniu (nie dają sprzeczności ani wariantów) i są
    nakładane na końcu. Wiersz bez wkładów dokumentów zachowuje dane, a wpisy są na nie nakładane."""
    autora = kolumny_autora(wiersz)
    zwykle = sorted((c for c in wiersz["wklady"] if not _wpis_autora(c)), key=_wpis_uzytkownika)
    kolejne = [dict(c, dane={k: v for k, v in c["dane"].items() if k not in autora}) for c in zwykle]
    if kolejne and not _wpis_uzytkownika(kolejne[0]):
        pierwszy, *reszta = kolejne
        wiersz.update(klucz=list(pierwszy["klucz"]), dane=dict(pierwszy["dane"]), zrodlo=pierwszy["zrodlo"],
                      dokument=pierwszy["dokument"], strona=pierwszy["strona"], pewnosc=pierwszy["pewnosc"],
                      potwierdzenia=[], warianty=[],
                      stan=pierwszy["stan"] or ("niepewne" if pierwszy["pewnosc"] == "niska" else "otrzymano"))
        wiersz.pop("niejednoznaczny", None)
        if pierwszy.get("niejednoznaczny"):
            wiersz["niejednoznaczny"] = True
        for i, c in enumerate(reszta, start=2):
            _dolacz_do_wiersza(wiersz, c, kolejne[:i])
    else:
        for c in kolejne:
            wiersz["dane"].update(c["dane"])
    wiersz["dane"].update(autora)


def dodaj_wiersz(karta: dict, id: str, dane: dict, *, klucz: list[str], zrodlo: str, dokument: str | None,
                 strona: int | None, pewnosc: str = "wysoka", stan: str | None = None, autor: str = "odczyt",
                 teraz: str) -> str:
    """Dopisuje wkład wiersza tabeli. Wymagana jest pierwsza kolumna klucza; pozostałe mogą być puste
    (np. wykaz kodów bez miejsc magazynowania) – wtedy wiersz łączy się z jedynym zgodnym wierszem,
    a przy kilku zgodnych powstaje osobny wiersz niepewny."""
    _sprawdz_zrodlo(zrodlo)
    rec = pozycja(karta, id)
    rec.setdefault("wiersze", [])
    wartosci_klucza = [dane.get(k) for k in klucz]
    if wartosci_klucza[0] is None:
        raise ValueError(f"Wiersz pozycji {id} bez wartości pierwszej kolumny klucza ({klucz[0]}): {dane}")
    wiersz, niejednoznaczny = _dopasuj_wiersz(rec["wiersze"], wartosci_klucza)
    if niejednoznaczny:
        pewnosc = "niska"
    c = {"klucz": wartosci_klucza, "dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument, "strona": strona,
         "pewnosc": pewnosc, "stan": stan, "autor": autor}
    if niejednoznaczny:
        c["niejednoznaczny"] = True
    opis = (f"wiersz {' / '.join('–' if v is None else str(v) for v in wartosci_klucza)} [{zrodlo}] "
            f"z {dokument or '-'}")

    if wiersz is None:
        wiersz = {"klucz": list(wartosci_klucza), "dane": dict(dane), "zrodlo": zrodlo, "dokument": dokument,
                  "strona": strona, "pewnosc": pewnosc, "potwierdzenia": [], "warianty": [],
                  "stan": stan or ("niepewne" if pewnosc == "niska" else "otrzymano"), "wklady": [c]}
        if niejednoznaczny:
            wiersz["niejednoznaczny"] = True
        rec["wiersze"].append(wiersz)
        dopisek = " (klucz niejednoznaczny – kilka pasujących wierszy)" if niejednoznaczny else ""
        _historia(rec, autor, f"dodano {opis}{dopisek}", teraz)
    elif wiersz["stan"] in ("decyzja", "nie_dotyczy"):
        wiersz.setdefault("wklady", []).append(c)
        wiersz["warianty"].append(_wariant_wiersza(c))
        _historia(rec, autor, f"pominięto (wiersz w stanie {wiersz['stan']}): {opis}", teraz)
    elif any(_wpis_uzytkownika(x) for x in wiersz.get("wklady", [])):
        wiersz["wklady"].append(c)
        _odtworz_wiersz(wiersz)
        _historia(rec, autor, f"dołączono {opis} (wpis użytkownika zachowany)", teraz)
    else:
        wiersz.setdefault("wklady", []).append(c)
        _historia(rec, autor, f"{_dolacz_do_wiersza(wiersz, c, wiersz['wklady'])} {opis}", teraz)

    rec["stan"] = _stan_tabeli(rec)
    return wiersz["stan"]


def usun_wklad(karta: dict, dokument: str, *, teraz: str, autor: str = "odczyt") -> list[tuple[str, dict]]:
    """Usuwa z karty wszystko, co wniósł dokument (przed jego ponownym odczytem), i odtwarza pozycje
    z pozostałych wkładów. Decyzji użytkownika i „nie dotyczy” nie zmienia – odpadają tylko warianty
    i potwierdzenia z tego dokumentu.

    Wiersz, któremu zostały tylko wpisy użytkownika, czeka na ponowny odczyt (wpisy nie giną): zwraca listę
    takich wierszy [(id pozycji, wiersz)] dla `usun_wiersze_bez_dokumentu`."""
    zawieszone = []
    for id, rec in karta["pozycje"].items():
        zmiana = False
        wklady = rec.get("wklady") or []
        if any(c["dokument"] == dokument for c in wklady):
            zmiana = True
            rec["wklady"] = [c for c in wklady if c["dokument"] != dokument]
            if rec["stan"] in ("decyzja", "nie_dotyczy"):
                rec["warianty"] = [w for w in rec["warianty"] if w["dokument"] != dokument]
                rec["potwierdzenia"] = [d for d in rec["potwierdzenia"] if d != dokument]
            else:
                _odtworz_pozycje(rec)
        if "wiersze" in rec:
            zostaja = []
            for w in rec["wiersze"]:
                wk = w.get("wklady")
                if wk is None or not any(c["dokument"] == dokument for c in wk):
                    zostaja.append(w)
                    continue
                zmiana = True
                w["wklady"] = [c for c in wk if c["dokument"] != dokument]
                if w["stan"] in ("decyzja", "nie_dotyczy"):
                    w["warianty"] = [v for v in w["warianty"] if v["dokument"] != dokument]
                    w["potwierdzenia"] = [d for d in w.get("potwierdzenia", []) if d != dokument]
                    zostaja.append(w)
                elif any(not _wpis_uzytkownika(c) for c in w["wklady"]):
                    _odtworz_wiersz(w)
                    zostaja.append(w)
                elif w["wklady"]:
                    zawieszone.append((id, w))
                    zostaja.append(w)
            rec["wiersze"] = zostaja
            rec["stan"] = _stan_tabeli(rec)
        if zmiana:
            _historia(rec, autor, f"usunięto wkład dokumentu {dokument} (ponowny odczyt)", teraz)
    return zawieszone


def usun_wiersze_bez_dokumentu(karta: dict, zawieszone: list[tuple[str, dict]], dokument: str, *, teraz: str,
                               autor: str = "odczyt") -> list[str]:
    """Po ponownym odczycie: wiersze z `usun_wklad`, których dokument już nie podaje, znikają razem z wpisami
    użytkownika (z wpisem w historii). Zwraca ostrzeżenia do pokazania użytkownikowi."""
    ostrzezenia = []
    for id, w in zawieszone:
        if any(not _wpis_uzytkownika(c) for c in w["wklady"]):
            continue
        rec = karta["pozycje"][id]
        rec["wiersze"] = [x for x in rec["wiersze"] if x is not w]
        rec["stan"] = _stan_tabeli(rec)
        wpis = ", ".join(f"{k} = {v!r}" for c in w["wklady"] for k, v in c["dane"].items())
        _historia(rec, autor, f"usunięto wiersz {opis_klucza(w['klucz'])} z wpisem autora ({wpis}) – {dokument} "
                              f"go już nie podaje", teraz)
        ostrzezenia.append(f"{id}: {dokument} nie podaje już wiersza {opis_klucza(w['klucz'])} – usunięto go "
                           f"razem z wpisem autora ({wpis}).")
    return ostrzezenia


def _klucz_pasuje(wiersz: list, wzorzec: list) -> bool:
    """Wzorzec to początek klucza: pominięte końcowe części oznaczają „dowolna”, a podane muszą się zgadzać
    (None we wzorcu – wiersz bez tej wartości, np. bez miejsca)."""
    return 0 < len(wzorzec) <= len(wiersz) and _klucz_rowny(list(wiersz[:len(wzorzec)]), list(wzorzec))


def ustaw_w_wierszach(karta: dict, id: str, klucz: list, dane: dict, *, zrodlo: str, teraz: str,
                      uzasadnienie: str | None = None, nadpisuje: bool = True) -> list[list]:
    """Wpis użytkownika w kolumnach wierszy tabeli. `klucz` to początek klucza: ["15 01 01"] obejmuje wszystkie
    wiersze tego kodu, ["15 01 01", None] – tylko wiersz bez miejsca.

    `nadpisuje=True` (kolumny ustalane przez autora, np. palność): wpis zastępuje wartości z dokumentów bez
    sprzeczności. `nadpisuje=False` (kolumny kontrahenta, np. masa): wpis jest zwykłym wkładem – różnica
    z dokumentem, także późniejszym, daje sprzeczność do rozstrzygnięcia. Wpisy zostają przy ponownym odczycie;
    kolejny wpis z tym samym źródłem zastępuje poprzedni. Zwraca klucze zmienionych wierszy."""
    _sprawdz_zrodlo(zrodlo)
    rec = pozycja(karta, id)
    wiersze = [w for w in wiersze_aktywne(rec) if _klucz_pasuje(w["klucz"], list(klucz))]
    if not wiersze:
        raise ValueError(f"Pozycja {id} nie ma wiersza {opis_klucza(list(klucz))}")
    for w in wiersze:
        wklady = w.setdefault("wklady", [])
        for c in wklady:
            if _wpis_uzytkownika(c) and c["zrodlo"] == zrodlo:
                for k in dane:
                    c["dane"].pop(k, None)
        wklady[:] = [c for c in wklady if not (_wpis_uzytkownika(c) and not c["dane"])]
        wklady.append({"klucz": list(w["klucz"]), "dane": dict(dane), "zrodlo": zrodlo, "dokument": None,
                       "strona": None, "pewnosc": "wysoka", "stan": None, "autor": "uzytkownik",
                       "nadpisuje": nadpisuje, **({"uzasadnienie": uzasadnienie} if uzasadnienie else {})})
        if w["stan"] == "decyzja" or not any(not _wpis_uzytkownika(c) for c in wklady):
            w["dane"].update(dane)
        else:
            _odtworz_wiersz(w)
    rec["stan"] = _stan_tabeli(rec)
    wpis = ", ".join(f"{k} = {v!r}" for k, v in dane.items())
    _historia(rec, "uzytkownik", f"ustawiono {wpis} [{zrodlo}] w wierszach {opis_klucza(list(klucz))} "
                                 f"({len(wiersze)})" + (f" – {uzasadnienie}" if uzasadnienie else ""), teraz)
    return [list(w["klucz"]) for w in wiersze]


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
        if zrodlo is None:
            raise ValueError("Decyzja z wartością podaną wprost wymaga źródła danych (--zrodlo: "
                             f"{', '.join(ZRODLA)})")
        _sprawdz_zrodlo(zrodlo)
        rec.update(wartosc=wartosc, jednostka=jednostka, zrodlo=zrodlo, dokument=None, strona=None)
    else:
        raise ValueError("Decyzja wymaga wartości albo numeru wariantu")
    rec["stan"] = "decyzja"
    rec["uzasadnienie"] = uzasadnienie
    _historia(rec, "uzytkownik", f"decyzja: {rec['wartosc']!r} – {uzasadnienie}", teraz)


def decyzja_wiersza(karta: dict, id: str, klucz: list, *, wariant: int, uzasadnienie: str, teraz: str) -> None:
    """Rozstrzygnięcie użytkownika dla wiersza tabeli: wybór wariantu (numer od 1); wiersz dostaje stan „decyzja”.

    Kolumny, których wybrany wariant nie podaje, zostają z pozostałych wkładów; kolumny ustalone przez autora
    zostają z jego wpisu."""
    rec = pozycja(karta, id)
    wiersz = _znajdz_wiersz(rec, id, klucz)
    if not 1 <= wariant <= len(wiersz["warianty"]):
        raise ValueError(f"Wiersz {' / '.join(map(str, klucz))} pozycji {id} nie ma wariantu nr {wariant}")
    w = wiersz["warianty"][wariant - 1]
    dane = {k: v for k, v in w["dane"].items() if v is not None}
    for inny in wiersz["warianty"]:
        _uzupelnij(dane, inny["dane"])
    for k in w["dane"]:
        dane.setdefault(k, None)
    dane.update(kolumny_autora(wiersz))
    wiersz.update(dane=dane, zrodlo=w["zrodlo"], dokument=w["dokument"], strona=w.get("strona"),
                  stan="decyzja", uzasadnienie=uzasadnienie)
    rec["stan"] = _stan_tabeli(rec)
    _historia(rec, "uzytkownik", f"decyzja dla wiersza {wiersz['klucz']}: wariant {wariant} – {uzasadnienie}", teraz)


def nie_dotyczy_wiersza(karta: dict, id: str, klucz: list, *, uzasadnienie: str, teraz: str) -> None:
    """Użytkownik wyłącza wiersz tabeli (np. kod odpadu już nieprzyjmowany); dalsze odczyty go nie zmieniają."""
    rec = pozycja(karta, id)
    wiersz = _znajdz_wiersz(rec, id, klucz)
    wiersz.update(stan="nie_dotyczy", uzasadnienie=uzasadnienie)
    rec["stan"] = _stan_tabeli(rec)
    _historia(rec, "uzytkownik", f"wiersz {wiersz['klucz']} nie dotyczy – {uzasadnienie}", teraz)


def nie_dotyczy(karta: dict, id: str, *, uzasadnienie: str, teraz: str) -> None:
    rec = pozycja(karta, id)
    rec["stan"] = "nie_dotyczy"
    rec["uzasadnienie"] = uzasadnienie
    _historia(rec, "uzytkownik", f"nie dotyczy – {uzasadnienie}", teraz)
