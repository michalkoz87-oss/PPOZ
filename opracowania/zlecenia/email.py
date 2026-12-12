"""Składanie e-maili do kontrahenta (szkice do Gmaila) i rejestr korespondencji w karcie.

Program nigdy nie wysyła poczty: tworzy treść szkicu, a wysłanie oznacza użytkownik (`oznacz_wyslany`).
"""
import datetime as dt
import functools

from jinja2 import Environment, PackageLoader, select_autoescape

from .karta import kolumny_sprzeczne, opis_klucza, warianty_obecne, wiersze_aktywne, zmiana_wzgledem_poprzedniego
from .kontrole import Wynik, fmt
from .wymagania import opis_warunku, pozycje_dla

NAZWY = {"operat": ("Operat przeciwpożarowy", "operatu przeciwpożarowego"),
         "ozw": ("Ocena zagrożenia wybuchem", "oceny zagrożenia wybuchem")}
SEKCJE = (("brak", "Brakujące informacje i dokumenty"),
          ("niespojnosc", "Niespójności w przekazanych danych"),
          ("potwierdzenie", "Do potwierdzenia"),
          ("jakosc", "Uwagi do przesłanych dokumentów"))
_FORMY_DLA_KONTRAHENTA = ("dokument", "excel", "pytanie")
_POMIJANE_STANY = ("otrzymano", "nie_dotyczy", "decyzja")


@functools.cache
def _srodowisko() -> Environment:
    return Environment(loader=PackageLoader("zlecenia", "szablony"),
                       autoescape=select_autoescape(enabled_extensions=("html.j2",), default=False),
                       trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=False)


# --- teksty pomocnicze ----------------------------------------------------------------------------

def _mala(tekst: str) -> str:
    """Pierwsza litera mała, chyba że pierwsze słowo to skrótowiec (np. „DTR”, „ZZR”)."""
    pierwsze = tekst.split(maxsplit=1)[0] if tekst.strip() else ""
    if len(pierwsze) > 1 and pierwsze.isupper():
        return tekst
    return tekst[:1].lower() + tekst[1:]


def _data_pl(data: str | None) -> str | None:
    try:
        return dt.date.fromisoformat(data[:10]).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return None


def _wartosc(v, jednostka: str | None = None) -> str:
    if isinstance(v, bool):
        tekst = "tak" if v else "nie"
    elif isinstance(v, (int, float)):
        tekst = fmt(float(v))
    else:
        tekst = str(v)
    return f"{tekst} {jednostka}" if jednostka else tekst


def _zrodlo(karta: dict, dokument: str | None, zrodlo: str | None = None) -> str:
    for d in karta["dokumenty"]:
        if d["id"] == dokument:
            return d["nazwa"]
    return "informacji przekazanej przez Państwa" if zrodlo == "K" else "wcześniejszych ustaleń"


def _etykieta_kolumny(wymaganie: dict, klucz: str) -> str:
    for c in wymaganie.get("kolumny", []):
        if c["klucz"] == klucz:
            return f"{c['nazwa']} ({c['jednostka']})" if c.get("jednostka") else c["nazwa"]
    return klucz


# --- punkty ---------------------------------------------------------------------------------------

def _punkt(rodzaj: str, pozycja: str, tekst: str) -> dict:
    return {"rodzaj": rodzaj, "pozycja": pozycja, "tekst": tekst}


def _punkty_pozycji(karta: dict, w: dict, dotyczy: bool | None, lista: list[dict], excel: bool) -> list[dict]:
    rec = karta["pozycje"].get(w["id"])
    stan = rec["stan"] if rec else "brak"
    if stan == "brak":
        opis = w["opis_dla_kontrahenta"]
        if dotyczy is None:
            opis = f"Jeżeli {opis_warunku(w.get('gdy'), lista)} – {_mala(opis)}"
        return [_punkt("brak", w["id"], opis)]
    if stan in ("nie_dotyczy", "decyzja"):
        return []
    if w["typ"] == "tabela":
        return _punkty_tabeli(karta, w, rec, excel)
    if stan == "sprzeczne":
        if zmiana_wzgledem_poprzedniego(karta, rec):
            return []
        warianty = "; ".join(f"{_wartosc(v['wartosc'], v.get('jednostka'))} wg {_zrodlo(karta, v['dokument'], v['zrodlo'])}"
                             for v in warianty_obecne(karta, rec))
        return [_punkt("niespojnosc", w["id"], f"{w['nazwa']}: {warianty} – proszę o wskazanie prawidłowej wartości.")]
    if stan in ("do_potwierdzenia", "niepewne"):
        wartosc = _wartosc(rec["wartosc"], rec.get("jednostka"))
        skad = _zrodlo(karta, rec.get("dokument"), rec.get("zrodlo"))
        if stan == "niepewne":
            tekst = f"{w['nazwa']}: odczytano {wartosc} ({skad}) – proszę o potwierdzenie tej wartości."
        elif w["forma"] == "excel" and excel:
            tekst = f"{w['nazwa']}: {wartosc} wg {skad} – proszę o potwierdzenie lub poprawienie w załączonej tabeli."
        else:
            tekst = f"{w['nazwa']}: {wartosc} wg {skad} – proszę o potwierdzenie, czy jest nadal aktualna."
        return [_punkt("potwierdzenie", w["id"], tekst)]
    return []


def _punkty_tabeli(karta: dict, w: dict, rec: dict, excel: bool) -> list[dict]:
    punkty, do_potwierdzenia = [], []
    for wiersz in wiersze_aktywne(rec):
        klucz = opis_klucza(wiersz["klucz"])
        if wiersz["stan"] == "sprzeczne":
            if zmiana_wzgledem_poprzedniego(karta, wiersz):
                continue
            obecne = {"warianty": warianty_obecne(karta, wiersz)}
            roznice = []
            for kol in kolumny_sprzeczne(obecne):
                opis = ", ".join(f"{_wartosc(v['dane'][kol])} ({_zrodlo(karta, v['dokument'], v['zrodlo'])})"
                                 for v in obecne["warianty"] if v["dane"].get(kol) is not None)
                roznice.append(f"{_etykieta_kolumny(w, kol)}: {opis}")
            punkty.append(_punkt("niespojnosc", f"{w['id']}#{'|'.join('' if k is None else str(k) for k in wiersz['klucz'])}",
                                 f"{w['nazwa']}, {klucz}: {'; '.join(roznice)} – proszę o wskazanie prawidłowych danych."))
        elif wiersz["stan"] in ("do_potwierdzenia", "niepewne"):
            do_potwierdzenia.append(klucz)
    if do_potwierdzenia:
        if w["forma"] == "excel" and excel:
            tekst = (f"{w['nazwa']}: proszę o potwierdzenie lub poprawienie danych w załączonej tabeli "
                     f"({', '.join(do_potwierdzenia)}).")
        else:
            tekst = f"{w['nazwa']}: proszę o potwierdzenie danych dla: {', '.join(do_potwierdzenia)}."
        punkty.append(_punkt("potwierdzenie", w["id"], tekst))
    braki = _brakujace_kolumny(w, rec)
    if braki:
        grupy = "; ".join(f"{', '.join(_etykieta_kolumny(w, k) for k in kolumny)} – dla: {', '.join(wiersze)}"
                          for kolumny, wiersze in braki.items())
        gdzie = " w załączonej tabeli" if w["forma"] == "excel" and excel else ""
        punkty.append(_punkt("brak", f"{w['id']}#kolumny",
                             f"{w['nazwa']} – brakujące dane (proszę o uzupełnienie{gdzie}, o ile dotyczy): "
                             f"{grupy}."))
    return punkty


def _brakujace_kolumny(w: dict, rec: dict) -> dict[tuple, list[str]]:
    """Kolumny dla kontrahenta puste w otrzymanych wierszach: {(kolumny…): [klucze wierszy]} w kolejności tabeli."""
    kolumny = [c["klucz"] for c in w["kolumny"] if c.get("dla_kontrahenta")]
    wynik: dict[tuple, list[str]] = {}
    for wiersz in wiersze_aktywne(rec):
        dane = dict(wiersz["dane"])
        for v in wiersz.get("warianty", []):
            for k, x in v["dane"].items():
                if dane.get(k) is None and x is not None:
                    dane[k] = x
        brak = tuple(k for k in kolumny if dane.get(k) is None)
        if brak:
            wynik.setdefault(brak, []).append(opis_klucza(wiersz["klucz"]))
    return wynik


def _wyslane_klucze(karta: dict) -> set[str]:
    return {p["pozycja"] for k in karta["korespondencja"] if k["stan"] == "wyslany" for p in k["punkty"]}


def _zbierz_punkty(karta: dict, kontrole: list[Wynik], excel: bool) -> list[dict]:
    wymagane = pozycje_dla(karta)
    lista = [p.wymaganie for p in wymagane]
    punkty = []
    for p in wymagane:
        if p.wymaganie["forma"] in _FORMY_DLA_KONTRAHENTA:
            punkty += _punkty_pozycji(karta, p.wymaganie, p.dotyczy, lista, excel)
    for w in kontrole:
        if not w.dla_kontrahenta or w.stan not in ("niespojnosc", "uwaga"):
            continue
        rodzaj = "niespojnosc" if w.stan == "niespojnosc" else "jakosc"
        punkty.append(_punkt(rodzaj, f"kontrola:{w.regula}:{w.pozycja}:{w.opis}", w.opis))
    wyslane = _wyslane_klucze(karta)
    for d in karta["dokumenty"]:
        for u in d.get("uwagi_jakosci", []):
            klucz = f"jakosc:{d['id']}:{u['opis']}"
            if u["do_kontrahenta"] and klucz not in wyslane:
                punkty.append(_punkt("jakosc", klucz, f"{d['nazwa']}: {u['opis']}"))
    kolejnosc = {r: i for i, (r, _) in enumerate(SEKCJE)}
    punkty.sort(key=lambda p: kolejnosc[p["rodzaj"]])
    for nr, p in enumerate(punkty, start=1):
        p["nr"] = nr
        p["przypomnienie"] = p["pozycja"] in wyslane
    return punkty


# --- wstęp i zakończenie --------------------------------------------------------------------------

def _wstep(karta: dict, excel: bool) -> str:
    m = karta["metryka"]
    dopelniacz = NAZWY[m["rodzaj"]][1]
    wyslane = [k for k in karta["korespondencja"] if k["stan"] == "wyslany"]
    if wyslane:
        ostatni = max(k["data_wyslania"] or "" for k in wyslane)
        nowe = [d["nazwa"] for d in karta["dokumenty"]
                if (d.get("data_otrzymania") or "") > ostatni and d.get("rodzaj") != "wizja"]
        if nowe:
            return (f"Dzień dobry,\n\ndziękuję za przesłane materiały: {', '.join(nowe)}. Do przygotowania opracowania "
                    "potrzebne są jeszcze:")
        return "Dzień dobry,\n\nuprzejmie przypominam, że do przygotowania opracowania potrzebne są jeszcze:"
    if m["tryb"] == "aktualizacja":
        data = _data_pl((m.get("poprzednie_opracowanie") or {}).get("data"))
        z_daty = f" z {data} r." if data else ""
        gdzie = "w załączonej tabeli" if excel else "wymienionych poniżej"
        return (f"Dzień dobry,\n\nw związku z aktualizacją {dopelniacz}{z_daty} dla {m['zaklad']} uprzejmie proszę "
                f"o informację, co zmieniło się od tego czasu, oraz o potwierdzenie lub poprawienie danych {gdzie}.")
    return (f"Dzień dobry,\n\nw związku z przygotowaniem {dopelniacz} dla {m['zaklad']} ({m['adres']}) uprzejmie proszę "
            "o przekazanie poniższych informacji i dokumentów.")


def _zakonczenie(karta: dict, excel: bool) -> str:
    link = karta["metryka"].get("link_przesylania")
    tekst = "Dokumenty można przesłać w odpowiedzi na tę wiadomość" + (f" albo przez link: {link}" if link else "") + "."
    if excel:
        tekst += " Dane do tabel proszę wpisać w załączonym pliku Excel – można dodawać wiersze."
    return tekst + "\n\nZ poważaniem"


# --- API ------------------------------------------------------------------------------------------

def zloz_email(karta: dict, kontrole: list[Wynik], *, teraz: str, zalacznik_excel: str | None,
               termin: str | None = None) -> dict:
    """Treść e-maila do kontrahenta: temat, tekst, HTML, ponumerowane punkty i załączniki."""
    excel = zalacznik_excel is not None
    punkty = _zbierz_punkty(karta, kontrole, excel)
    sekcje = [{"tytul": tytul, "punkty": [p for p in punkty if p["rodzaj"] == rodzaj]} for rodzaj, tytul in SEKCJE]
    sekcje = [s for s in sekcje if s["punkty"]]
    wstep, zakonczenie = _wstep(karta, excel), _zakonczenie(karta, excel)
    m = karta["metryka"]
    temat = f"{NAZWY[m['rodzaj']][0]} – {m['zaklad']} – prośba o dane"
    if m["tryb"] == "aktualizacja":
        temat = f"Aktualizacja – {temat}"
    env = _srodowisko()
    tekst = env.get_template("email.txt.j2").render(wstep=wstep, sekcje=sekcje, termin=termin,
                                                     zakonczenie=zakonczenie).rstrip() + "\n"
    html = env.get_template("email.html.j2").render(wstep_akapity=wstep.split("\n\n"), sekcje=sekcje, termin=termin,
                                                    zakonczenie_akapity=zakonczenie.split("\n\n"))
    return {"temat": temat, "tekst": tekst, "html": html,
            "punkty": [{k: p[k] for k in ("nr", "pozycja", "rodzaj", "przypomnienie")} for p in punkty],
            "zalaczniki": [zalacznik_excel] if excel else []}


def zapisz_szkic(karta: dict, email: dict, *, draft_id: str, watek: str | None, teraz: str) -> str:
    """Dopisuje szkic do korespondencji karty (stan „szkic”) i zwraca jego id E01, E02…"""
    numery = [int(k["id"][1:]) for k in karta["korespondencja"]]
    id = f"E{max(numery, default=0) + 1:02d}"
    karta["korespondencja"].append({
        "id": id, "stan": "szkic", "draft_id": draft_id, "watek": watek, "temat": email["temat"],
        "data_utworzenia": teraz, "data_wyslania": None, "punkty": [dict(p) for p in email["punkty"]],
        "zalaczniki": list(email["zalaczniki"]),
    })
    if watek and not karta["metryka"].get("watek_gmail"):
        karta["metryka"]["watek_gmail"] = watek
    return id


def oznacz_wyslany(karta: dict, id_korespondencji: str, *, data: str) -> None:
    for k in karta["korespondencja"]:
        if k["id"] == id_korespondencji:
            k["stan"] = "wyslany"
            k["data_wyslania"] = data
            return
    raise ValueError(f"Brak wpisu korespondencji {id_korespondencji}")
