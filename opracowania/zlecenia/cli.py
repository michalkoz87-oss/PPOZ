"""Polecenia programu: `python -m zlecenia <polecenie> <katalog> …`.

Polecenie zmieniające kartę zapisuje `zlecenie.json` dopiero po udanym wykonaniu i odświeża `stan-prac.md`.
Błąd: komunikat po polsku na stderr, kod wyjścia 2, karta bez zmian. Program niczego nie wysyła.
"""
import argparse
import dataclasses
import datetime as dt
import json
import sys
from pathlib import Path

import jsonschema

from . import karta as K
from .email import oznacz_wyslany, zapisz_szkic, zloz_email
from .excel import utworz_tabele, wczytaj_tabele
from .kody import normalizuj_kod
from .kontrole import uruchom_kontrole
from .odczyt import (RODZAJE_DOKUMENTOW, dodaj_dokument, zamknij_uwage, przygotuj_do_odczytu, przygotuj_kolumne, przygotuj_wartosc,
                     zastosuj_odczyt)
from .stan import generuj_stan_prac
from .wymagania import FORMY, opis_warunku, pozycje_dla, wczytaj_wymagania, wymagania_md

PLIK_STANU = "stan-prac.md"
PLIK_KONTROLI = "kontrole.json"
PLIK_EMAILA = "email.json"
_ZAMKNIETE = ("otrzymano", "decyzja", "nie_dotyczy")


class BladPolecenia(Exception):
    """Błąd z gotowym komunikatem dla użytkownika."""


# --- pomocnicze -----------------------------------------------------------------------------------

def _data(tekst: str) -> str:
    try:
        return dt.date.fromisoformat(tekst).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError(f"„{tekst}” nie jest datą w postaci RRRR-MM-DD") from None


def _czas(tekst: str) -> str:
    try:
        return dt.datetime.fromisoformat(tekst).isoformat(timespec="seconds")
    except ValueError:
        raise argparse.ArgumentTypeError(f"„{tekst}” nie jest czasem w postaci RRRR-MM-DDTGG:MM:SS") from None


def _wczytaj(katalog: Path) -> dict:
    if not (katalog / K.PLIK).exists():
        raise BladPolecenia(f"W katalogu {katalog} nie ma karty zlecenia ({K.PLIK}) – najpierw polecenie „nowe”.")
    return K.wczytaj(katalog)


def _odswiez_stan(karta: dict, katalog: Path, teraz: str) -> Path:
    plik = katalog / PLIK_STANU
    plik.write_text(generuj_stan_prac(karta, uruchom_kontrole(karta, teraz=teraz)), "utf-8")
    return plik


def _zapisz(karta: dict, katalog: Path, teraz: str) -> None:
    K.zapisz(karta, katalog)
    _odswiez_stan(karta, katalog, teraz)


def _json_z_pliku(plik: Path):
    try:
        return json.loads(Path(plik).read_text("utf-8"))
    except json.JSONDecodeError as e:
        raise BladPolecenia(f"Plik {plik} nie jest poprawnym plikiem JSON: {e.msg} (wiersz {e.lineno})") from None


def _wymaganie(karta: dict, id: str) -> dict:
    rodzaj = karta["metryka"]["rodzaj"]
    for w in wczytaj_wymagania(rodzaj):
        if w["id"] == id:
            return w
    raise BladPolecenia(f"Pozycja {id!r} nie występuje na liście wymagań {rodzaj}")


def _klucz_wiersza(wymaganie: dict, tekst: str) -> list:
    """„15 01 01|MM1” → ["15 01 01", "MM1"]; pusta część albo „–” oznacza brak (jak w stan-prac.md)."""
    wartosci = [v.strip() for v in tekst.split("|")]
    if len(wartosci) != len(wymaganie["klucz"]):
        raise BladPolecenia(f"Wiersz pozycji {wymaganie['id']} wskazuje się {len(wymaganie['klucz'])} wartościami "
                            f"({', '.join(wymaganie['klucz'])}) rozdzielonymi „|”, np. „15 01 01|MM1”")
    return _czesci_klucza(wymaganie, wartosci)


def _czesci_klucza(wymaganie: dict, wartosci: list[str]) -> list:
    wartosci = [None if v in ("", "–", "-") else v for v in wartosci]
    return [normalizuj_kod(v) if k == "kod" and v is not None else v
            for k, v in zip(wymaganie["klucz"], wartosci)]


def _wiersz_listy(p: dict) -> str:
    linia = f"- {p['id']} [{p['stan']}] {p['nazwa']} ({FORMY[p['forma']]})"
    return linia + (f" – o ile {p['warunek']}" if p["dotyczy"] is None and p["warunek"] else "")


# --- polecenia ------------------------------------------------------------------------------------
# Każde zwraca (wynik do --json, tekst dla człowieka).

def p_nowe(a):
    if (a.katalog / K.PLIK).exists():
        raise BladPolecenia(f"Karta zlecenia już istnieje w {a.katalog} – nie nadpisuję.")
    karta = K.nowa_karta(rodzaj=a.rodzaj, tryb=a.tryb, zaklad=a.zaklad, adres=a.adres, kontrahent=a.kontrahent,
                         kontakty=a.kontakt, folder_dropbox=a.folder_dropbox, teraz=a.teraz)
    karta["metryka"]["link_przesylania"] = a.link_przesylania
    _zapisz(karta, a.katalog, a.teraz)
    return {"katalog": str(a.katalog)}, f"Założono zlecenie w {a.katalog}."


def p_metryka(a):
    karta = _wczytaj(a.katalog)
    m = karta["metryka"]
    if a.link_przesylania is not None:
        m["link_przesylania"] = a.link_przesylania
    if a.watek is not None:
        m["watek_gmail"] = a.watek
    if a.poprzednie_dokument is not None or a.poprzednie_data is not None:
        dokument = a.poprzednie_dokument or (m.get("poprzednie_opracowanie") or {}).get("dokument")
        if dokument is not None and dokument not in {d["id"] for d in karta["dokumenty"]}:
            raise BladPolecenia(f"Dokument {dokument} nie jest zarejestrowany w karcie")
        data = a.poprzednie_data or (m.get("poprzednie_opracowanie") or {}).get("data")
        m["poprzednie_opracowanie"] = {"dokument": dokument, "data": data}
    _zapisz(karta, a.katalog, a.teraz)
    tekst = "\n".join(f"{k}: {v}" for k, v in m.items() if k in _POLA_METRYKI)
    return {k: m.get(k) for k in _POLA_METRYKI}, tekst


_POLA_METRYKI = ("link_przesylania", "watek_gmail", "poprzednie_opracowanie")


def p_pozycje(a):
    karta = _wczytaj(a.katalog)
    wymagania = wczytaj_wymagania(karta["metryka"]["rodzaj"])
    wynik = []
    for p in pozycje_dla(karta):
        w = p.wymaganie
        rec = karta["pozycje"].get(w["id"])
        stan = rec["stan"] if rec else "brak"
        if a.otwarte and stan in _ZAMKNIETE:
            continue
        wynik.append({"id": w["id"], "nazwa": w["nazwa"], "typ": w["typ"], "forma": w["forma"], "stan": stan,
                      "dotyczy": p.dotyczy, "warunek": opis_warunku(w.get("gdy"), wymagania) or None,
                      "opis_dla_kontrahenta": w.get("opis_dla_kontrahenta"), "jednostka": w.get("jednostka"),
                      "opcje": w.get("opcje"), "kolumny": w.get("kolumny"), "klucz": w.get("klucz")})
    return wynik, "\n".join(_wiersz_listy(p) for p in wynik) or "Brak pozycji."


def p_dokument(a):
    karta = _wczytaj(a.katalog)
    if not a.plik.is_file():
        raise BladPolecenia(f"Nie ma pliku {a.plik}")
    id = dodaj_dokument(karta, a.katalog, a.plik, skad=a.skad, data_otrzymania=a.data, rodzaj=a.rodzaj)
    _zapisz(karta, a.katalog, a.teraz)
    return {"dokument": id}, f"Zarejestrowano {a.plik.name} jako {id}."


def p_przygotuj(a):
    karta = _wczytaj(a.katalog)
    wyniki = przygotuj_do_odczytu(karta, a.katalog)
    nazwy = {d["id"]: d["nazwa"] for d in karta["dokumenty"]}
    linie = []
    for w in wyniki:
        linia = f"{w['dokument']} {nazwy[w['dokument']]}: tekst odczyt/{w['dokument']}.txt ({len(w['tekst'])} znaków)"
        if w["obrazy"]:
            linia += f"; obrazy stron: {', '.join(w['obrazy'])}"
        if w["uwaga"]:
            linia += f"; {w['uwaga']}"
        linie.append(linia)
    return wyniki, "\n".join(linie) or "Brak nieprzeczytanych dokumentów."


def p_odczyt(a):
    karta = _wczytaj(a.katalog)
    odczyt = _json_z_pliku(a.plik)
    try:
        ostrzezenia = []
        zmienione = zastosuj_odczyt(karta, odczyt, teraz=a.teraz, ostrzezenia=ostrzezenia)
    except jsonschema.ValidationError as e:
        miejsce = "/".join(str(x) for x in e.absolute_path) or "całość"
        raise BladPolecenia(f"Plik odczytu {a.plik.name} jest niezgodny ze schematem: {e.message} "
                            f"(miejsce: {miejsce})") from None
    _zapisz(karta, a.katalog, a.teraz)
    return _wynik_odczytu(zmienione, ostrzezenia)


def _wynik_odczytu(zmienione: list[str], ostrzezenia: list[str]):
    tekst = f"Zmienione pozycje: {', '.join(zmienione) or 'brak'}."
    tekst += "".join(f"\nUwaga: {o}" for o in ostrzezenia)
    return {"zmienione": zmienione, "ostrzezenia": ostrzezenia}, tekst


def p_excel(a):
    karta = _wczytaj(a.katalog)
    plik = utworz_tabele(karta, a.katalog, teraz=a.teraz)
    return {"plik": str(plik)}, f"Tabela dla kontrahenta: {plik}"


def p_excel_wczytaj(a):
    karta = _wczytaj(a.katalog)
    if not a.plik.is_file():
        raise BladPolecenia(f"Nie ma pliku {a.plik}")
    ostrzezenia = []
    zmienione = wczytaj_tabele(karta, a.katalog, a.plik, teraz=a.teraz, ostrzezenia=ostrzezenia)
    _zapisz(karta, a.katalog, a.teraz)
    return _wynik_odczytu(zmienione, ostrzezenia)


def _wzorzec_wiersza(wymaganie: dict, tekst: str) -> list:
    """Początek klucza wiersza: pominięte końcowe części oznaczają „dowolna” („150101” → ["15 01 01"] – wszystkie
    wiersze kodu), a „–” albo pusta część – brak wartości („150101|–” → ["15 01 01", None] – wiersz bez miejsca)."""
    czesci = [v.strip() for v in tekst.split("|")]
    if len(czesci) > len(wymaganie["klucz"]):
        raise BladPolecenia(f"Wiersz pozycji {wymaganie['id']} wskazuje się co najwyżej {len(wymaganie['klucz'])} "
                            f"wartościami ({', '.join(wymaganie['klucz'])}) rozdzielonymi „|”")
    return _czesci_klucza(wymaganie, czesci)


def _ustaw_w_wierszach(a, karta: dict, wym: dict):
    if not a.wiersz or not a.kolumna:
        raise BladPolecenia(f"Pozycja {a.pozycja!r} jest tabelą – wskaż wiersze (--wiersz, np. „150101” albo "
                            f"„150101|MM1”) i kolumnę (--kolumna)")
    if a.dokument:
        raise BladPolecenia("Wpis w kolumnie wiersza jest wpisem autora – bez --dokument")
    wartosc = przygotuj_kolumne(karta, a.pozycja, a.kolumna, a.wartosc, a.jednostka)
    # Kolumna kontrahenta (np. masa): wpis jest zwykłym wkładem i może dać sprzeczność z dokumentem;
    # kolumna ustalana przez autora (np. palność) – wpis nadpisuje dokumenty.
    nadpisuje = not next(c for c in wym["kolumny"] if c["klucz"] == a.kolumna).get("dla_kontrahenta")
    zmienione = []
    for tekst in a.wiersz:
        zmienione += K.ustaw_w_wierszach(karta, a.pozycja, _wzorzec_wiersza(wym, tekst), {a.kolumna: wartosc},
                                         zrodlo=a.zrodlo, uzasadnienie=a.uzasadnienie, nadpisuje=nadpisuje,
                                         teraz=a.teraz)
    _zapisz(karta, a.katalog, a.teraz)
    return ({"pozycja": a.pozycja, "kolumna": a.kolumna, "wiersze": zmienione},
            f"{a.pozycja}, {a.kolumna}: ustawiono w {len(zmienione)} wierszach "
            f"({', '.join(K.opis_klucza(k) for k in zmienione)}).")


def p_ustaw(a):
    karta = _wczytaj(a.katalog)
    wym = _wymaganie(karta, a.pozycja)
    if wym["typ"] == "tabela":
        return _ustaw_w_wierszach(a, karta, wym)
    if a.wiersz or a.kolumna:
        raise BladPolecenia(f"Pozycja {a.pozycja!r} nie jest tabelą – bez --wiersz i --kolumna")
    if a.dokument and a.dokument not in {d["id"] for d in karta["dokumenty"]}:
        raise BladPolecenia(f"Dokument {a.dokument} nie jest zarejestrowany w karcie")
    wartosc, jednostka, pewnosc = przygotuj_wartosc(karta, a.pozycja, a.wartosc, a.jednostka)
    stan = K.ustaw_wartosc(karta, a.pozycja, wartosc, jednostka=jednostka, zrodlo=a.zrodlo, dokument=a.dokument,
                           strona=None, pewnosc=pewnosc, autor="uzytkownik", teraz=a.teraz)
    if a.uzasadnienie:
        karta["pozycje"][a.pozycja]["uzasadnienie"] = a.uzasadnienie
    _zapisz(karta, a.katalog, a.teraz)
    return {"pozycja": a.pozycja, "stan": stan}, f"{a.pozycja}: stan {stan}."


def p_decyzja(a):
    karta = _wczytaj(a.katalog)
    wym = _wymaganie(karta, a.pozycja)
    if a.wiersz is not None:
        if a.wariant is None:
            raise BladPolecenia("Dla wiersza tabeli wybiera się wariant (--wariant), nie wartość")
        if wym["typ"] != "tabela":
            raise BladPolecenia(f"Pozycja {a.pozycja!r} nie jest tabelą – bez --wiersz")
        K.decyzja_wiersza(karta, a.pozycja, _klucz_wiersza(wym, a.wiersz), wariant=a.wariant,
                          uzasadnienie=a.uzasadnienie, teraz=a.teraz)
    elif wym["typ"] == "tabela":
        raise BladPolecenia(f"Pozycja {a.pozycja!r} jest tabelą – wskaż wiersz (--wiersz)")
    elif a.wariant is not None:
        K.decyzja(karta, a.pozycja, wariant=a.wariant, uzasadnienie=a.uzasadnienie, teraz=a.teraz)
    else:
        wartosc, jednostka, _ = przygotuj_wartosc(karta, a.pozycja, a.wartosc, a.jednostka)
        K.decyzja(karta, a.pozycja, wartosc=wartosc, jednostka=jednostka, zrodlo=a.zrodlo,
                  uzasadnienie=a.uzasadnienie, teraz=a.teraz)
    _zapisz(karta, a.katalog, a.teraz)
    stan = karta["pozycje"][a.pozycja]["stan"]
    return {"pozycja": a.pozycja, "stan": stan}, f"{a.pozycja}: stan {stan}."


def p_nie_dotyczy(a):
    karta = _wczytaj(a.katalog)
    wym = _wymaganie(karta, a.pozycja)
    if a.wiersz is not None:
        if wym["typ"] != "tabela":
            raise BladPolecenia(f"Pozycja {a.pozycja!r} nie jest tabelą – bez --wiersz")
        klucz = _klucz_wiersza(wym, a.wiersz)
        K.nie_dotyczy_wiersza(karta, a.pozycja, klucz, uzasadnienie=a.uzasadnienie, teraz=a.teraz)
        _zapisz(karta, a.katalog, a.teraz)
        return ({"pozycja": a.pozycja, "wiersz": klucz, "stan": "nie_dotyczy"},
                f"{a.pozycja}, wiersz {K.opis_klucza(klucz)}: nie dotyczy.")
    K.nie_dotyczy(karta, a.pozycja, uzasadnienie=a.uzasadnienie, teraz=a.teraz)
    _zapisz(karta, a.katalog, a.teraz)
    return {"pozycja": a.pozycja, "stan": "nie_dotyczy"}, f"{a.pozycja}: nie dotyczy."


def p_kontrole(a):
    karta = _wczytaj(a.katalog)
    wyniki = [dataclasses.asdict(w) for w in uruchom_kontrole(karta, teraz=a.teraz)]
    (a.katalog / PLIK_KONTROLI).write_text(json.dumps(wyniki, ensure_ascii=False, indent=2), "utf-8")
    _odswiez_stan(karta, a.katalog, a.teraz)
    linie = [f"{w['stan']}: {w['regula']} ({w['pozycja']}) – {w['opis']}" for w in wyniki if w["stan"] != "zgodne"]
    zgodne = sum(1 for w in wyniki if w["stan"] == "zgodne")
    return wyniki, "\n".join([f"Zgodne: {zgodne}.", *linie])


def p_email(a):
    karta = _wczytaj(a.katalog)
    if a.excel is not None and not Path(a.excel).is_file():
        raise BladPolecenia(f"Nie ma pliku Excel {a.excel}")
    termin = dt.date.fromisoformat(a.termin).strftime("%d.%m.%Y") if a.termin else None
    email = zloz_email(karta, uruchom_kontrole(karta, teraz=a.teraz), teraz=a.teraz, zalacznik_excel=a.excel,
                       termin=termin)
    email.update(do=list(karta["metryka"]["kontakty"]), watek=karta["metryka"].get("watek_gmail"))
    (a.katalog / PLIK_EMAILA).write_text(json.dumps(email, ensure_ascii=False, indent=2), "utf-8")
    uwagi = "".join(f"\nUwaga: {o}" for o in email["ostrzezenia"])
    return email, f"Do: {', '.join(email['do'])}\nTemat: {email['temat']}\n\n{email['tekst']}{uwagi}"


def p_email_szkic(a):
    karta = _wczytaj(a.katalog)
    if not (a.katalog / PLIK_EMAILA).exists():
        raise BladPolecenia(f"W katalogu {a.katalog} nie ma {PLIK_EMAILA} – najpierw polecenie „email”.")
    email = _json_z_pliku(a.katalog / PLIK_EMAILA)
    id = zapisz_szkic(karta, email, draft_id=a.draft_id, watek=a.watek, teraz=a.teraz)
    _zapisz(karta, a.katalog, a.teraz)
    return {"id": id}, f"Szkic zapisany w korespondencji jako {id}."


def p_email_wyslany(a):
    karta = _wczytaj(a.katalog)
    oznacz_wyslany(karta, a.id, data=a.data)
    _zapisz(karta, a.katalog, a.teraz)
    return {"id": a.id, "stan": "wyslany"}, f"{a.id}: wysłany {a.data}."


def p_uwaga_zamknij(a):
    karta = _wczytaj(a.katalog)
    try:
        zamknij_uwage(karta, a.dokument, a.nr, uzasadnienie=a.uzasadnienie, teraz=a.teraz)
    except ValueError as e:
        raise BladPolecenia(str(e)) from e
    _zapisz(karta, a.katalog, a.teraz)
    return {"dokument": a.dokument, "nr": a.nr}, f"{a.dokument}/{a.nr}: uwaga zamknięta."


def p_stan(a):
    karta = _wczytaj(a.katalog)
    plik = _odswiez_stan(karta, a.katalog, a.teraz)
    return {"plik": str(plik)}, str(plik)


def p_eksport(a):
    karta = _wczytaj(a.katalog)
    czas = dt.datetime.fromisoformat(a.teraz).strftime("%Y%m%d-%H%M%S")
    plik = a.katalog / "karta" / f"zlecenie-{czas}.json.gz.b64"
    plik.parent.mkdir(parents=True, exist_ok=True)
    plik.write_text(K.spakuj(karta), "ascii")
    rozmiar = plik.stat().st_size
    return ({"plik": str(plik), "rozmiar": rozmiar},
            f"Karta spakowana: {plik} ({rozmiar} B) – do Dropboxa jako {plik.name} (treść pliku, jedna linia).")


def p_import(a):
    if (a.katalog / K.PLIK).exists():
        raise BladPolecenia(f"Karta zlecenia już istnieje w {a.katalog} – nie nadpisuję.")
    tekst = a.plik.read_text("utf-8")
    karta = json.loads(tekst) if a.plik.name.endswith(".json") else K.rozpakuj(tekst)
    K.waliduj(karta)
    a.katalog.mkdir(parents=True, exist_ok=True)
    _zapisz(karta, a.katalog, a.teraz)
    return {"katalog": str(a.katalog)}, f"Karta odtworzona w {a.katalog / K.PLIK}."


def p_wymagania_md(a):
    tekst = wymagania_md(a.rodzaj)
    return {"markdown": tekst}, tekst.rstrip("\n")


# --- parser ---------------------------------------------------------------------------------------

def _parser() -> argparse.ArgumentParser:
    wspolne = argparse.ArgumentParser(add_help=False)
    wspolne.add_argument("--teraz", type=_czas, help="czas operacji RRRR-MM-DDTGG:MM:SS (domyślnie bieżący)")
    wspolne.add_argument("--json", action="store_true", help="wynik w JSON na stdout")

    parser = argparse.ArgumentParser(prog="python -m zlecenia",
                                     description="Zbieranie danych do opracowań ppoż. Program niczego nie wysyła.")
    pod = parser.add_subparsers(dest="polecenie", required=True, metavar="polecenie")

    def polecenie(nazwa: str, funkcja, opis: str, katalog: bool = True) -> argparse.ArgumentParser:
        p = pod.add_parser(nazwa, parents=[wspolne], help=opis, description=opis)
        if katalog:
            p.add_argument("katalog", type=Path, help="katalog zlecenia (z plikiem zlecenie.json)")
        p.set_defaults(funkcja=funkcja)
        return p

    p = polecenie("nowe", p_nowe, "załóż zlecenie: katalog i kartę")
    p.add_argument("--rodzaj", required=True, choices=K.RODZAJE)
    p.add_argument("--tryb", required=True, choices=K.TRYBY)
    p.add_argument("--zaklad", required=True)
    p.add_argument("--adres", required=True)
    p.add_argument("--kontrahent", required=True)
    p.add_argument("--kontakt", action="append", default=[], help="adres e-mail (można powtórzyć)")
    p.add_argument("--folder-dropbox", required=True)
    p.add_argument("--link-przesylania", help="adres linku Dropbox do przesyłania plików (file request)")

    p = polecenie("metryka", p_metryka, "pokaż albo zmień link do przesyłania, wątek Gmail, poprzednie opracowanie")
    p.add_argument("--link-przesylania", help="adres linku Dropbox do przesyłania plików (file request)")
    p.add_argument("--watek", help="id wątku Gmail z kontrahentem")
    p.add_argument("--poprzednie-dokument", help="id dokumentu z poprzednim opracowaniem, np. D01")
    p.add_argument("--poprzednie-data", type=_data, help="data poprzedniego opracowania RRRR-MM-DD")

    p = polecenie("pozycje", p_pozycje, "pozycje wymagane dla zlecenia (dla odczytu dokumentów)")
    p.add_argument("--otwarte", action="store_true", help="tylko pozycje jeszcze nierozstrzygnięte")

    p = polecenie("dokument", p_dokument, "zarejestruj plik otrzymany od kontrahenta")
    p.add_argument("--plik", required=True, type=Path)
    p.add_argument("--skad", required=True, help="np. „e-mail 10.12.2026 od …”, „link do przesyłania”")
    p.add_argument("--data", required=True, type=_data, help="data otrzymania RRRR-MM-DD")
    p.add_argument("--rodzaj", choices=RODZAJE_DOKUMENTOW)

    polecenie("przygotuj", p_przygotuj, "przygotuj nieprzeczytane dokumenty do odczytu (tekst, obrazy stron)")

    p = polecenie("odczyt", p_odczyt, "wpisz do karty odczyt dokumentu (plik JSON wg odczyt.schema.json)")
    p.add_argument("plik", type=Path)

    polecenie("excel", p_excel, "utwórz tabelę Excel dla kontrahenta")
    p = polecenie("excel-wczytaj", p_excel_wczytaj, "wczytaj tabelę Excel zwróconą przez kontrahenta")
    p.add_argument("plik", type=Path)

    p = polecenie("ustaw", p_ustaw, "wpisz wartość podaną przez użytkownika")
    p.add_argument("--pozycja", required=True)
    p.add_argument("--wartosc", required=True)
    p.add_argument("--jednostka")
    p.add_argument("--zrodlo", required=True, choices=K.ZRODLA)
    p.add_argument("--dokument", help="id dokumentu, np. D03")
    p.add_argument("--wiersz", action="append", help="tabela: wiersze wg klucza, np. „150101” (wszystkie miejsca "
                   "tego kodu) albo „150101|MM1”; można powtórzyć")
    p.add_argument("--kolumna", help="tabela: kolumna wiersza, np. palne")
    p.add_argument("--uzasadnienie")

    p = polecenie("decyzja", p_decyzja, "rozstrzygnij pozycję (wariant albo wartość) lub wiersz tabeli (wariant)")
    p.add_argument("--pozycja", required=True)
    wybor = p.add_mutually_exclusive_group(required=True)
    wybor.add_argument("--wartosc")
    wybor.add_argument("--wariant", type=int, help="numer wariantu od 1 (jak w stan-prac.md)")
    p.add_argument("--wiersz", help="wartości klucza wiersza rozdzielone „|”, np. „15 01 01|MM1”")
    p.add_argument("--jednostka")
    p.add_argument("--zrodlo", choices=K.ZRODLA)
    p.add_argument("--uzasadnienie", required=True)

    p = polecenie("nie-dotyczy", p_nie_dotyczy, "oznacz pozycję albo wiersz tabeli jako niedotyczące obiektu")
    p.add_argument("--pozycja", required=True)
    p.add_argument("--wiersz", help="wartości klucza wiersza rozdzielone „|”, np. „15 01 01|MM1”")
    p.add_argument("--uzasadnienie", required=True)

    polecenie("kontrole", p_kontrole, "uruchom kontrole; wyniki do kontrole.json")

    p = polecenie("email", p_email, "złóż e-mail do kontrahenta; wynik do email.json")
    p.add_argument("--excel", help="ścieżka tabeli Excel dołączanej do e-maila")
    p.add_argument("--termin", type=_data, help="termin przesłania materiałów RRRR-MM-DD")

    p = polecenie("email-szkic", p_email_szkic, "zapisz w karcie szkic utworzony w Gmailu")
    p.add_argument("--draft-id", required=True)
    p.add_argument("--watek")

    p = polecenie("email-wyslany", p_email_wyslany, "oznacz e-mail jako wysłany")
    p.add_argument("--id", required=True, help="id korespondencji, np. E01")
    p.add_argument("--data", required=True, type=_data)

    p = polecenie("uwaga-zamknij", p_uwaga_zamknij, "zamknij uwagę do dokumentu (nie wróci w przypomnieniu)")
    p.add_argument("--dokument", required=True, help="id dokumentu, np. D01")
    p.add_argument("--nr", required=True, type=int, help="numer uwagi jak w stan-prac.md (D01/1 → 1)")
    p.add_argument("--uzasadnienie", required=True)

    polecenie("stan", p_stan, "odśwież stan-prac.md")

    polecenie("eksport", p_eksport, "spakuj kartę do karta/zlecenie-<czas>.json.gz.b64 (zapis w Dropboxie)")

    p = polecenie("import", p_import, "odtwórz kartę z pliku .json.gz.b64 (albo .json) pobranego z Dropboxa")
    p.add_argument("plik", type=Path)

    p = polecenie("wymagania-md", p_wymagania_md, "lista wymaganych danych w Markdown", katalog=False)
    p.add_argument("--rodzaj", required=True, choices=K.RODZAJE)
    return parser


def main(argv: list[str] | None = None) -> int:
    for strumien in (sys.stdout, sys.stderr):
        if hasattr(strumien, "reconfigure"):
            strumien.reconfigure(encoding="utf-8")
    a = _parser().parse_args(argv)
    a.teraz = a.teraz or dt.datetime.now().isoformat(timespec="seconds")
    try:
        wynik, tekst = a.funkcja(a)
    except BladPolecenia as e:
        komunikat = str(e)
    except jsonschema.ValidationError as e:
        komunikat = f"Karta zlecenia jest niezgodna ze schematem: {e.message}"
    except FileNotFoundError as e:
        komunikat = f"Nie znaleziono pliku: {e.filename}"
    except ValueError as e:
        komunikat = str(e)
    else:
        print(json.dumps(wynik, ensure_ascii=False, indent=2) if a.json else tekst)
        return 0
    print(f"Błąd: {komunikat}", file=sys.stderr)
    return 2
