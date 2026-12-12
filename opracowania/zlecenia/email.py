"""Składanie e-maili do kontrahenta (szkice do Gmaila) i rejestr korespondencji w karcie.

Program nigdy nie wysyła poczty: tworzy treść szkicu, a wysłanie oznacza użytkownik (`oznacz_wyslany`).
"""
import datetime as dt
import functools

from jinja2 import Environment, PackageLoader, select_autoescape

from .karta import kolumny_sprzeczne, opis_klucza, warianty_obecne, wiersze_aktywne, zmiana_wzgledem_poprzedniego
from .kontrole import Wynik, fmt
from .kontrole.masy import miejsca_spoza_wykazu
from .wymagania import nieustalone_kolumny_odpadow, opis_warunku, pozycje_dla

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
            opis = f"Jeżeli {opis_warunku(w.get('gdy'), lista, karta)} – {_mala(opis)}"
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


def _klucz(klucz: list) -> str:
    """Klucz wiersza dla kontrahenta: bez pustych części (zamiast „17 01 01 / –” – „17 01 01”)."""
    return " / ".join(str(v) for v in klucz if v is not None)


def _wiersze_do_pytan(karta: dict, w: dict, rec: dict) -> list[dict]:
    """Wiersze, o które można pytać kontrahenta: bez niejednoznacznych (kilka pasujących wierszy – najpierw
    przypisuje je użytkownik) i bez wierszy z miejscem spoza wykazu miejsc (o to pyta kontrola M6)."""
    spoza = {m.casefold() for m in miejsca_spoza_wykazu(karta)} if w["id"] == "odpady.wykaz" else set()
    return [r for r in wiersze_aktywne(rec) if not r.get("niejednoznaczny")
            and not (spoza and str(r["dane"].get("miejsce")).casefold() in spoza)]


def _punkty_tabeli(karta: dict, w: dict, rec: dict, excel: bool) -> list[dict]:
    punkty, do_potwierdzenia = [], []
    wiersze = _wiersze_do_pytan(karta, w, rec)
    kontrahenta = {c["klucz"] for c in w["kolumny"] if c.get("dla_kontrahenta")}
    for wiersz in wiersze:
        klucz = _klucz(wiersz["klucz"])
        if wiersz["stan"] == "sprzeczne":
            if zmiana_wzgledem_poprzedniego(karta, wiersz):
                continue
            obecne = {"warianty": warianty_obecne(karta, wiersz)}
            roznice = []
            # O kolumny ustalane przez autora (np. palność) kontrahenta się nie pyta – rozstrzyga autor.
            for kol in [k for k in kolumny_sprzeczne(obecne) if k in kontrahenta]:
                opis = ", ".join(f"{_wartosc(v['dane'][kol])} ({_zrodlo(karta, v['dokument'], v['zrodlo'])})"
                                 for v in obecne["warianty"] if v["dane"].get(kol) is not None)
                roznice.append(f"{_etykieta_kolumny(w, kol)}: {opis}")
            if not roznice:
                continue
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
    braki = _brakujace_kolumny(w, wiersze)
    if braki:
        grupy = "; ".join(f"{', '.join(_etykieta_kolumny(w, k) for k in kolumny)} – "
                          + ("dla wszystkich wierszy" if klucze is None else f"dla: {', '.join(klucze)}")
                          for kolumny, klucze in braki)
        gdzie = " w załączonej tabeli" if w["forma"] == "excel" and excel else ""
        punkty.append(_punkt("brak", f"{w['id']}#kolumny",
                             f"{w['nazwa']} – brakujące dane (proszę o uzupełnienie{gdzie}, o ile dotyczy): "
                             f"{grupy}."))
    return punkty


def _brakujace_kolumny(w: dict, wiersze: list[dict]) -> list[tuple[tuple, list[str] | None]]:
    """Kolumny dla kontrahenta puste w otrzymanych wierszach: [(kolumny…, klucze wierszy albo None = wszystkie)].
    Kolumny z tym samym zbiorem wierszy są łączone; kolejność jak w tabeli."""
    kolumny = [c["klucz"] for c in w["kolumny"] if c.get("dla_kontrahenta")]
    klucze, puste = [], {k: [] for k in kolumny}
    for wiersz in wiersze:
        dane = dict(wiersz["dane"])
        for v in wiersz.get("warianty", []):
            for k, x in v["dane"].items():
                if dane.get(k) is None and x is not None:
                    dane[k] = x
        klucz = _klucz(wiersz["klucz"])
        klucze.append(klucz)
        for k in kolumny:
            if dane.get(k) is None:
                puste[k].append(klucz)
    grupy: dict[tuple, list[str]] = {}
    for k in kolumny:
        if puste[k]:
            grupy.setdefault(tuple(puste[k]), []).append(k)
    wszystkie = len(klucze) > 1
    return [(tuple(kol), None if wszystkie and list(wiersze_grupy) == klucze else list(wiersze_grupy))
            for wiersze_grupy, kol in grupy.items()]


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
            if u["do_kontrahenta"] and not u.get("zamknieta"):
                punkty.append(_punkt("jakosc", klucz, f"{d['nazwa']}: {u['opis']}"))
    kolejnosc = {r: i for i, (r, _) in enumerate(SEKCJE)}
    punkty.sort(key=lambda p: kolejnosc[p["rodzaj"]])
    for nr, p in enumerate(punkty, start=1):
        p["nr"] = nr
        p["przypomnienie"] = p["pozycja"] in wyslane
    return punkty


# --- wstęp i zakończenie --------------------------------------------------------------------------

def _nowe_dokumenty(karta: dict, wyslane: list[dict]) -> list[dict]:
    """Dokumenty, których nie znał żaden wysłany e-mail (lista z chwili składania; starsze wpisy – po dacie)."""
    znane = {d for k in wyslane for d in k.get("dokumenty", [])}
    granica = max((k["data_wyslania"] or "" for k in wyslane if "dokumenty" not in k), default="")
    return [d for d in karta["dokumenty"] if d["id"] not in znane and d.get("rodzaj") != "wizja"
            and (not granica or (d.get("data_otrzymania") or "") > granica)]


def _wyliczenie(elementy: list[str]) -> str:
    return elementy[0] if len(elementy) == 1 else f"{', '.join(elementy[:-1])} i {elementy[-1]}"


def _podziekowanie(dokumenty: list[dict]) -> str:
    daty = sorted({d.get("data_otrzymania") or "" for d in dokumenty if d.get("rodzaj") == "odpowiedz_email"})
    daty = [_data_pl(x) or x for x in daty if x]
    pliki = [d["nazwa"] for d in dokumenty if d.get("rodzaj") != "odpowiedz_email"]
    czesci = []
    if daty:
        czesci.append(f"{'odpowiedź' if len(daty) == 1 else 'odpowiedzi'} z {_wyliczenie(daty)}")
    if pliki:
        czesci.append(f"przesłane materiały: {', '.join(pliki)}")
    return " oraz ".join(czesci)


def _wstep(karta: dict, excel: bool) -> str:
    m = karta["metryka"]
    dopelniacz = NAZWY[m["rodzaj"]][1]
    wyslane = [k for k in karta["korespondencja"] if k["stan"] == "wyslany"]
    if wyslane:
        nowe = _nowe_dokumenty(karta, wyslane)
        if nowe:
            return f"Dzień dobry,\n\ndziękuję za {_podziekowanie(nowe)}. Do przygotowania opracowania potrzebne są jeszcze:"
        return "Dzień dobry,\n\nuprzejmie przypominam, że do przygotowania opracowania potrzebne są jeszcze:"
    if m["tryb"] == "aktualizacja":
        data = _data_pl((m.get("poprzednie_opracowanie") or {}).get("data"))
        z_daty = f" z {data} r." if data else ""
        gdzie = "w załączonej tabeli" if excel else "wymienionych poniżej"
        return (f"Dzień dobry,\n\nw związku z aktualizacją {dopelniacz}{z_daty} ({m['zaklad']}) uprzejmie proszę "
                f"o informację, co zmieniło się od tego czasu, oraz o potwierdzenie lub poprawienie danych {gdzie}.")
    return (f"Dzień dobry,\n\nw związku z przygotowaniem {dopelniacz} ({m['zaklad']}, {m['adres']}) uprzejmie proszę "
            "o przekazanie poniższych informacji i dokumentów.")


def _zakonczenie(karta: dict, excel: bool) -> str:
    link = karta["metryka"].get("link_przesylania")
    tekst = "Dokumenty można przesłać w odpowiedzi na tę wiadomość" + (f" albo przez link: {link}" if link else "") + "."
    if excel:
        tekst += " Dane do tabel proszę wpisać w załączonym pliku Excel – można dodawać wiersze."
    return tekst + "\n\nZ poważaniem"


# --- API ------------------------------------------------------------------------------------------

_OSTRZEZENIA_KOLUMN = {
    "palne": "Palność nie jest ustalona w żadnym wierszu wykazu odpadów – punkty zależne od niej (np. o odpadach "
             "ciekłych palnych) mają postać „Jeżeli …”. Palność ustala autor przed szkicem: ustaw --pozycja "
             "odpady.wykaz --wiersz … --kolumna palne.",
    "samonagrzewanie": "Samonagrzewanie nie jest ustalone w żadnym wierszu wykazu odpadów – punkty o odpadach "
                       "samonagrzewających się mają postać „Jeżeli …”. Ustala je autor przed szkicem: ustaw --pozycja "
                       "odpady.wykaz --wiersz … --kolumna samonagrzewanie.",
}


def ostrzezenia_autora(karta: dict) -> list[str]:
    """Uwagi dla autora przed szkicem (nie trafiają do e-maila), np. nieustalona palność odpadów (O16)."""
    return [_OSTRZEZENIA_KOLUMN[k] for k in nieustalone_kolumny_odpadow(karta)]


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
            "zalaczniki": [zalacznik_excel] if excel else [], "dokumenty": [d["id"] for d in karta["dokumenty"]],
            "ostrzezenia": ostrzezenia_autora(karta)}


def zapisz_szkic(karta: dict, email: dict, *, draft_id: str, watek: str | None, teraz: str) -> str:
    """Dopisuje szkic do korespondencji karty (stan „szkic”) i zwraca jego id E01, E02…"""
    numery = [int(k["id"][1:]) for k in karta["korespondencja"]]
    id = f"E{max(numery, default=0) + 1:02d}"
    karta["korespondencja"].append({
        "id": id, "stan": "szkic", "draft_id": draft_id, "watek": watek, "temat": email["temat"],
        "data_utworzenia": teraz, "data_wyslania": None, "punkty": [dict(p) for p in email["punkty"]],
        "zalaczniki": list(email["zalaczniki"]),
        **({"dokumenty": list(email["dokumenty"])} if "dokumenty" in email else {}),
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
