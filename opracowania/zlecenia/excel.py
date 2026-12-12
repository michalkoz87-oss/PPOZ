"""Tabela Excel dla kontrahenta: utworzenie z listy wymagań i karty oraz wczytanie odpowiedzi do karty.

Odpowiedź jest wczytywana w całości do pamięci i sprawdzana; do karty trafia dopiero po sukcesie
(wszystkie błędy naraz w `BladTabeli`). Arkusze rozpoznaje ukryty arkusz `_mapa` – po kolejności
i nagłówkach, więc kontrahent może zmieniać nazwy arkuszy i dopisywać wiersze.
"""
import copy
import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import karta as K
from .kody import normalizuj_kod
from .liczby import liczba_w_jednostce
from .odczyt import _tak_nie, dodaj_dokument, zastosuj_odczyt
from .wymagania import pozycje_dla

ARKUSZ_INFO = "Informacje"
ARKUSZ_OGOLNE = "Dane ogólne"
ARKUSZ_MAPA = "_mapa"
ZAPAS_WIERSZY = 200
_MAPA_KOLUMNY = ("arkusz", "kolumna", "pozycja", "klucz_kolumny", "wersja_karty", "nr_arkusza", "rola", "naglowek")
_RODZAJ_W_NAZWIE = {"operat": "operatu", "ozw": "OZW"}
_NAGLOWEK = PatternFill("solid", fgColor="D9E1F2")
_ZABLOKOWANA = PatternFill("solid", fgColor="EDEDED")
_ODBLOKOWANA = Protection(locked=False)


class BladTabeli(ValueError):
    """Tabela od kontrahenta nie da się wczytać; komunikat wymienia wszystkie znalezione problemy."""


@dataclass
class _Kolumna:
    naglowek: str
    rola: str                       # klucz | dane | wg | obecny | id | opis
    klucz: str | None = None        # klucz kolumny z listy wymagań
    definicja: dict = field(default_factory=dict)


# --- pomocnicze -----------------------------------------------------------------------------------

def _data_pl(data: str | None) -> str:
    try:
        return dt.date.fromisoformat(data[:10]).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return data or "?"


def _etykieta(definicja: dict) -> str:
    j = definicja.get("jednostka")
    return f"{definicja['nazwa']} ({j})" if j else definicja["nazwa"]


def _opcje(definicja: dict) -> list[str] | None:
    if definicja.get("typ") == "tak_nie":
        return ["tak", "nie"]
    return definicja.get("opcje")


def _nazwa_arkusza(nazwa: str, uzyte: set[str]) -> str:
    nazwa = re.sub(r"[\[\]:*?/\\]", " ", nazwa).strip()
    if len(nazwa) > 31:
        skrot = nazwa[:31]
        nazwa = skrot[:skrot.rfind(" ")] if " " in skrot else skrot
    wynik, n = nazwa, 2
    while wynik.lower() in {u.lower() for u in uzyte}:
        sufiks = f" ({n})"
        wynik, n = nazwa[:31 - len(sufiks)] + sufiks, n + 1
    uzyte.add(wynik)
    return wynik


def _nazwa_pliku(kontrahent: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', " ", kontrahent).strip()


def _nastepna_wersja(folder: Path, prefiks: str) -> int:
    wzor = re.compile(re.escape(prefiks) + r" v(\d+)\.xlsx$")
    numery = [int(m.group(1)) for p in folder.glob("*.xlsx") if (m := wzor.match(p.name))]
    return max(numery, default=0) + 1


def _do_komorki(v):
    if isinstance(v, bool):
        return "tak" if v else "nie"
    return v


def _wypelniona(rec: dict | None) -> bool:
    """Czy pozycja ma wartość wpisywaną do tabeli; sprzecznej nie wpisuje się – kontrahent ma ją podać."""
    return bool(rec) and rec["stan"] not in ("brak", "sprzeczne") and rec.get("wartosc") is not None


def _kanon(v, definicja: dict):
    """Wartość komórki w postaci porównywalnej z kartą (tak/nie → bool)."""
    return _tak_nie(v)[0] if definicja.get("typ") == "tak_nie" else v


def _z_poprzedniego(karta: dict, rec: dict) -> bool:
    if rec.get("stan") == "do_potwierdzenia":
        return True
    rodzaje = {d["id"]: d["rodzaj"] for d in karta["dokumenty"]}
    return rodzaje.get(rec.get("dokument")) == "poprzednie_opracowanie"


def _stylizuj_naglowek(ws, kolumny: list[_Kolumna]) -> None:
    for i, k in enumerate(kolumny, start=1):
        c = ws.cell(1, i, k.naglowek)
        c.font = Font(bold=True)
        c.fill = _NAGLOWEK
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(i)].width = max(12, min(45, len(k.naglowek) * 0.6 + 4))
    ws.row_dimensions[1].height = 48
    ws.freeze_panes = "A2"


def _lista(ws, kolumna: int, od: int, do: int, opcje: list[str] | None) -> None:
    if not opcje:
        return
    formula = '"' + ",".join(opcje) + '"'
    if any("," in o or '"' in o for o in opcje) or len(formula) > 255:
        return
    dv = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True,
                        errorTitle="Wartość spoza listy", error="Proszę wybrać wartość z listy.")
    litera = get_column_letter(kolumna)
    dv.add(f"{litera}{od}:{litera}{do}")
    ws.add_data_validation(dv)


# --- tworzenie ------------------------------------------------------------------------------------

def _informacje(ws, karta: dict, aktualizacja: bool, etykieta_wg: str, tabele: list[tuple[str, dict]]) -> None:
    rodzaj = {"operat": "Operat przeciwpożarowy", "ozw": "Ocena zagrożenia wybuchem"}[karta["metryka"]["rodzaj"]]
    linie = [
        f"{rodzaj} – {karta['metryka']['zaklad']}",
        "",
        "Uprzejmie proszę o uzupełnienie danych w kolejnych arkuszach.",
        "• Wiersze już wypełnione pochodzą z otrzymanych dokumentów – proszę je sprawdzić i poprawić, jeżeli są "
        "nieaktualne.",
        "• Jednostki są podane w nagłówkach kolumn w nawiasach (Mg – tony, m2, m, m3/h). Liczby można wpisywać "
        "z przecinkiem.",
        "• W kolumnach z listą wyboru proszę wybrać wartość z listy.",
        "• Można dodawać wiersze poniżej istniejących; puste wiersze są pomijane.",
        "• Proszę nie zmieniać nagłówków kolumn ani nie usuwać arkuszy – na tej podstawie dane są wczytywane "
        "automatycznie. Nazwy arkuszy można zmieniać.",
    ]
    if aktualizacja:
        linie.append(f"• Kolumny „{etykieta_wg}” zawierają dane z poprzedniego opracowania (zablokowane). Jeżeli są "
                     "nadal aktualne, proszę zostawić kolumnę „stan obecny” pustą; jeżeli się zmieniły – proszę "
                     "wpisać nową wartość w kolumnie „stan obecny”.")
    linie += ["", "Arkusze:"]
    for nazwa, w in tabele:
        opis = w.get("opis_dla_kontrahenta", w["nazwa"]).replace(" – w załączonej tabeli Excel:", ":")
        linie.append(f"• {nazwa}: {opis}")
    for i, tekst in enumerate(linie, start=1):
        c = ws.cell(i, 1, tekst)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws["A1"].font = Font(bold=True, size=13)
    ws.column_dimensions["A"].width = 120


_NAGLOWEK_JEDNOSTKI = "Jednostka"
_OPISOWE_OGOLNE = ("Dane", "Opis", _NAGLOWEK_JEDNOSTKI)   # kolumny poza mapą, wypełniane przez program


def _arkusz_ogolny(ws, pozycje: list[dict], karta: dict, aktualizacja: bool, etykieta_wg: str) -> list[_Kolumna]:
    kolumny = [_Kolumna("Id", "id"), _Kolumna("Dane", "opis"), _Kolumna("Opis", "opis")]
    if aktualizacja:
        kolumny += [_Kolumna(f"Wartość – {etykieta_wg}", "wg"), _Kolumna("Wartość – stan obecny", "obecny")]
    else:
        kolumny.append(_Kolumna("Wartość", "dane"))
    kolumny.append(_Kolumna(_NAGLOWEK_JEDNOSTKI, "opis"))
    _stylizuj_naglowek(ws, kolumny)
    ws.column_dimensions["A"].hidden = True
    ws.column_dimensions["B"].width = 45
    ws.column_dimensions["C"].width = 70
    indeks = {k.rola: i for i, k in enumerate(kolumny, start=1)}
    for r, w in enumerate(pozycje, start=2):
        ws.cell(r, 1, w["id"])
        ws.cell(r, 2, w["nazwa"]).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(r, 3, w.get("opis_dla_kontrahenta", "")).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(r, len(kolumny), w.get("jednostka"))
        rec = karta["pozycje"].get(w["id"])
        edytowalna = indeks["obecny"] if aktualizacja else indeks["dane"]
        if _wypelniona(rec):
            cel = indeks["wg"] if aktualizacja and _z_poprzedniego(karta, rec) else edytowalna
            ws.cell(r, cel, _do_komorki(rec["wartosc"]))
        _lista(ws, edytowalna, r, r, _opcje(w))
        if aktualizacja:
            ws.cell(r, edytowalna).protection = _ODBLOKOWANA
            ws.cell(r, indeks["wg"]).fill = _ZABLOKOWANA
    if aktualizacja:
        _chron(ws)
    return kolumny


def _kolumny_tabeli(w: dict, aktualizacja: bool, etykieta_wg: str) -> list[_Kolumna]:
    kolumny = []
    for d in w["kolumny"]:
        if not d.get("dla_kontrahenta"):
            continue
        etykieta = _etykieta(d)
        if d["klucz"] in w["klucz"]:
            kolumny.append(_Kolumna(etykieta, "klucz", d["klucz"], d))
        elif aktualizacja:
            kolumny += [_Kolumna(f"{etykieta} – {etykieta_wg}", "wg", d["klucz"], d),
                        _Kolumna(f"{etykieta} – stan obecny", "obecny", d["klucz"], d)]
        else:
            kolumny.append(_Kolumna(etykieta, "dane", d["klucz"], d))
    return kolumny


def _chron(ws) -> None:
    ws.protection.sheet = True
    for atrybut in ("formatColumns", "formatRows", "formatCells", "insertRows", "sort", "autoFilter"):
        setattr(ws.protection, atrybut, False)


def _arkusz_tabeli(ws, w: dict, karta: dict, aktualizacja: bool, etykieta_wg: str) -> list[_Kolumna]:
    kolumny = _kolumny_tabeli(w, aktualizacja, etykieta_wg)
    _stylizuj_naglowek(ws, kolumny)
    rec = karta["pozycje"].get(w["id"]) or {}
    # Bez wierszy niejednoznacznych: o nie kontrahenta się nie pyta (najpierw przypisuje je użytkownik).
    wiersze = [x for x in K.wiersze_aktywne(rec) if not x.get("niejednoznaczny")] if rec else []
    for r, wiersz in enumerate(wiersze, start=2):
        z_poprzedniego = aktualizacja and _z_poprzedniego(karta, wiersz)
        sprzeczne = set(K.kolumny_sprzeczne(wiersz)) if wiersz["stan"] == "sprzeczne" else set()
        for i, k in enumerate(kolumny, start=1):
            v = None if k.klucz in sprzeczne else wiersz["dane"].get(k.klucz)
            if k.rola == "klucz" or k.rola == "dane" or (k.rola == "wg" and z_poprzedniego) or \
                    (k.rola == "obecny" and not z_poprzedniego):
                ws.cell(r, i, _do_komorki(v))
    ostatni = 1 + len(wiersze) + ZAPAS_WIERSZY
    for i, k in enumerate(kolumny, start=1):
        if k.klucz == "kod":
            for r in range(2, ostatni + 1):
                ws.cell(r, i).number_format = "@"
        if k.rola != "wg":
            _lista(ws, i, 2, ostatni, _opcje(k.definicja))
    if aktualizacja:
        for i, k in enumerate(kolumny, start=1):
            for r in range(2, ostatni + 1):
                c = ws.cell(r, i)
                if k.rola == "wg":
                    c.fill = _ZABLOKOWANA
                elif k.rola == "obecny" or r > 1 + len(wiersze):
                    c.protection = _ODBLOKOWANA
        _chron(ws)
    return kolumny


def utworz_tabele(karta: dict, katalog: Path, *, teraz: str) -> Path:
    """Tworzy `katalog/02 dla kontrahenta/<Kontrahent> – dane do <operatu|OZW> v<n>.xlsx` i zwraca ścieżkę."""
    metryka = karta["metryka"]
    aktualizacja = metryka["tryb"] == "aktualizacja"
    poprzednie = metryka.get("poprzednie_opracowanie") or {}
    etykieta_wg = f"wg opracowania z {_data_pl(poprzednie.get('data'))}" if poprzednie.get("data") \
        else "wg poprzedniego opracowania"
    pozycje = [p.wymaganie for p in pozycje_dla(karta) if p.wymaganie["forma"] == "excel"]
    tabele = [w for w in pozycje if w["typ"] == "tabela"]
    ogolne = [w for w in pozycje if w["typ"] in ("wartosc", "tak_nie", "wybor")]

    folder = Path(katalog) / "02 dla kontrahenta"
    folder.mkdir(parents=True, exist_ok=True)
    prefiks = f"{_nazwa_pliku(metryka['kontrahent'])} – dane do {_RODZAJ_W_NAZWIE[metryka['rodzaj']]}"
    n = _nastepna_wersja(folder, prefiks)
    wersja = f"v{n} {teraz}"

    wb = openpyxl.Workbook()
    info = wb.active
    info.title = ARKUSZ_INFO
    uzyte = {ARKUSZ_INFO, ARKUSZ_OGOLNE, ARKUSZ_MAPA}
    mapa: list[tuple] = []

    def do_mapy(ws, kolumny: list[_Kolumna], pozycja: str):
        nr = wb.worksheets.index(ws)
        for i, k in enumerate(kolumny, start=1):
            if k.rola != "opis":
                mapa.append((ws.title, get_column_letter(i), pozycja, k.klucz or k.rola, wersja, nr, k.rola,
                             k.naglowek))

    if ogolne:
        ws = wb.create_sheet(ARKUSZ_OGOLNE)
        do_mapy(ws, _arkusz_ogolny(ws, ogolne, karta, aktualizacja, etykieta_wg), "*")
    nazwy_tabel = []
    for w in tabele:
        ws = wb.create_sheet(_nazwa_arkusza(w["nazwa"], uzyte))
        do_mapy(ws, _arkusz_tabeli(ws, w, karta, aktualizacja, etykieta_wg), w["id"])
        nazwy_tabel.append((ws.title, w))
    _informacje(info, karta, aktualizacja, etykieta_wg, nazwy_tabel)

    m = wb.create_sheet(ARKUSZ_MAPA)
    m.append(_MAPA_KOLUMNY)
    for wiersz in mapa:
        m.append(wiersz)
    m.sheet_state = "hidden"

    plik = folder / f"{prefiks} v{n}.xlsx"
    wb.save(plik)
    return plik


# --- wczytanie ------------------------------------------------------------------------------------

@dataclass
class _GrupaMapy:
    nr: int
    arkusz: str
    pozycja: str
    kolumny: list[dict]


def _czytaj_mape(ws) -> list[_GrupaMapy]:
    wiersze = list(ws.iter_rows(values_only=True))
    if not wiersze or tuple(wiersze[0][:len(_MAPA_KOLUMNY)]) != _MAPA_KOLUMNY:
        raise BladTabeli("Arkusz _mapa jest uszkodzony (zmienione nagłówki) – proszę wysłać kontrahentowi nową tabelę.")
    grupy: dict[int, _GrupaMapy] = {}
    for w in wiersze[1:]:
        if not any(w):
            continue
        rekord = dict(zip(_MAPA_KOLUMNY, w))
        nr = int(rekord["nr_arkusza"])
        grupy.setdefault(nr, _GrupaMapy(nr, rekord["arkusz"], rekord["pozycja"], [])).kolumny.append(rekord)
    return [grupy[k] for k in sorted(grupy)]


def _naglowki(ws) -> dict[str, int]:
    wynik = {}
    for c in ws[1]:
        if c.value is not None:
            wynik.setdefault(str(c.value).strip(), c.column)
    return wynik


def _arkusze_grupy(wb, grupa: _GrupaMapy) -> list:
    """Arkusze, które mają wszystkie nagłówki grupy z mapy (po nagłówkach, nie po nazwie arkusza)."""
    potrzebne = {str(k["naglowek"]).strip() for k in grupa.kolumny}
    return [ws for ws in wb.worksheets if ws.title != ARKUSZ_MAPA and potrzebne <= set(_naglowki(ws))]


def _ma_dane(ws) -> bool:
    return any(_wartosc_komorki(v) is not None for wiersz in ws.iter_rows(values_only=True) for v in wiersz)


def _kolumny_spoza_mapy(ws, grupa: _GrupaMapy) -> list[str]:
    """Błędy dla kolumn z danymi, których nie ma w mapie (kontrahent dopisał kolumnę)."""
    znane = {str(k["naglowek"]).strip() for k in grupa.kolumny}
    if grupa.pozycja == "*":
        znane |= set(_OPISOWE_OGOLNE)
    bledy = []
    for nr in range(1, ws.max_column + 1):
        naglowek = _wartosc_komorki(ws.cell(1, nr).value)
        if naglowek is not None and str(naglowek) in znane:
            continue
        przyklad = next((v for r in range(2, ws.max_row + 1)
                         if (v := _wartosc_komorki(ws.cell(r, nr).value)) is not None), None)
        if przyklad is not None:
            opis = f" („{naglowek}”)" if naglowek is not None else " (bez nagłówka)"
            bledy.append(f"Arkusz „{ws.title}”, kolumna {get_column_letter(nr)}{opis}: dane spoza tabeli "
                         f"(np. „{przyklad}”) nie zostałyby wczytane – proszę wpisać je w kolumny tabeli albo "
                         "przekazać osobno.")
    return bledy


def _wartosc_komorki(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    if isinstance(v, (dt.datetime, dt.date)):
        return v.isoformat()[:10]
    if isinstance(v, float) and v.is_integer():
        return int(v) if abs(v) < 1e15 else v
    return v


def _normalizuj(v, definicja: dict, gdzie: str, bledy: list[str], jednostka: str | None = None) -> tuple:
    """Zwraca (wartość, dwuznaczna)."""
    if v is None:
        return None, False
    if definicja.get("klucz") == "kod":
        tekst = str(v).zfill(6) if isinstance(v, int) else str(v)
        try:
            return normalizuj_kod(tekst), False
        except ValueError as e:
            bledy.append(f"{gdzie}: {e}")
            return None, False
    if definicja.get("typ") == "liczba" or (definicja.get("typ") == "wartosc" and definicja.get("jednostka")):
        try:
            return liczba_w_jednostce(v, definicja.get("jednostka"), jednostka)
        except ValueError as e:
            bledy.append(f"{gdzie}: „{v}” – {e}")
            return None, False
    return v, False


def _bez_wypelnienia_wstepnego(karta: dict, wymaganie: dict, dane: dict, aktualizacja: bool) -> dict | None:
    """Usuwa z wiersza kolumny równe temu, co program wpisał do tabeli (nietknięte przez kontrahenta).

    None, gdy wiersz istnieje w karcie i kontrahent niczego w nim nie zmienił."""
    rec = karta["pozycje"].get(wymaganie["id"])
    wiersz = K.znajdz_wiersz(rec, [dane.get(k) for k in wymaganie["klucz"]]) if rec else None
    if wiersz is None or wiersz["stan"] == "nie_dotyczy" or (aktualizacja and _z_poprzedniego(karta, wiersz)):
        return dane
    definicje = {d["klucz"]: d for d in wymaganie["kolumny"]}
    sprzeczne = set(K.kolumny_sprzeczne(wiersz)) if wiersz["stan"] == "sprzeczne" else set()
    wynik = dict(dane)
    for k, v in dane.items():
        stara = wiersz["dane"].get(k)
        if (k not in wymaganie["klucz"] and k not in sprzeczne and v is not None and stara is not None
                and K.rowne(_kanon(v, definicje[k]), None, stara, None)):
            wynik[k] = None
    if all(v is None for k, v in wynik.items() if k not in wymaganie["klucz"]):
        return None
    return wynik


def _czytaj_tabele(ws, grupa: _GrupaMapy, wymaganie: dict, bledy: list[str], karta: dict) -> list[dict]:
    naglowki = _naglowki(ws)
    aktualizacja = any(k["rola"] == "wg" for k in grupa.kolumny)
    kolumny = [(k, naglowki[str(k["naglowek"]).strip()]) for k in grupa.kolumny]
    definicje = {d["klucz"]: d for d in wymaganie["kolumny"]}
    nazwy = {d["klucz"]: d["nazwa"] for d in wymaganie["kolumny"]}
    wyniki = []
    for r in range(2, ws.max_row + 1):
        surowe = [(k, _wartosc_komorki(ws.cell(r, nr).value)) for k, nr in kolumny]
        if all(v is None for _, v in surowe):
            continue
        dane_wg, dane_obecne, dwuznaczne = {}, {}, False
        for k, v in surowe:
            klucz = k["klucz_kolumny"]
            gdzie = f"Arkusz „{ws.title}”, wiersz {r}, kolumna „{nazwy.get(klucz, klucz)}”"
            v, dwu = _normalizuj(v, definicje[klucz], gdzie, bledy)
            dwuznaczne |= dwu
            (dane_wg if k["rola"] == "wg" else dane_obecne)[klucz] = v
        dane = {**dane_wg, **{k: v for k, v in dane_obecne.items() if v is not None or k not in dane_wg}}
        brak = [nazwy[k] for k in wymaganie["klucz"][:1] if dane.get(k) is None]
        if brak:
            bledy.append(f"Arkusz „{ws.title}”, wiersz {r}: brak {', '.join(brak)} – wiersz nie może być wczytany")
            continue
        dane = _bez_wypelnienia_wstepnego(karta, wymaganie, dane, aktualizacja)
        if dane is None:
            continue
        wyniki.append({"pozycja": wymaganie["id"], "dane": dane, "strona": None,
                       "pewnosc": "niska" if dwuznaczne else "wysoka"})
    return wyniki


def _czytaj_ogolne(ws, grupa: _GrupaMapy, wymagania: dict, bledy: list[str], karta: dict) -> list[dict]:
    naglowki = _naglowki(ws)
    po_roli = {k["rola"]: naglowki[str(k["naglowek"]).strip()] for k in grupa.kolumny}
    kolumna_jednostki = naglowki.get(_NAGLOWEK_JEDNOSTKI)
    wyniki = []
    for r in range(2, ws.max_row + 1):
        id = _wartosc_komorki(ws.cell(r, po_roli["id"]).value)
        if id not in wymagania:
            continue
        w = wymagania[id]
        rec = karta["pozycje"].get(id)
        if "obecny" in po_roli:
            v = _wartosc_komorki(ws.cell(r, po_roli["obecny"]).value)
            wypelniona = _wypelniona(rec) and not _z_poprzedniego(karta, rec)
            if v is None:
                v = _wartosc_komorki(ws.cell(r, po_roli["wg"]).value)
                wypelniona = False
        else:
            v = _wartosc_komorki(ws.cell(r, po_roli["dane"]).value)
            wypelniona = _wypelniona(rec)
        if v is None:
            continue
        definicja = {"typ": w["typ"], "jednostka": w.get("jednostka")}
        jednostka = _wartosc_komorki(ws.cell(r, kolumna_jednostki).value) if kolumna_jednostki else None
        v, dwuznaczna = _normalizuj(v, definicja, f"Arkusz „{ws.title}”, wiersz {r} („{w['nazwa']}”)", bledy,
                                    str(jednostka) if jednostka is not None else None)
        if v is None:
            continue
        if wypelniona and K.rowne(_kanon(v, definicja), w.get("jednostka"), rec["wartosc"], rec.get("jednostka")):
            continue  # nietknięta wartość wpisana przez program – nie jest odpowiedzią kontrahenta
        wyniki.append({"pozycja": id, "wartosc": v, "jednostka": w.get("jednostka"), "strona": None,
                       "pewnosc": "niska" if dwuznaczna else "wysoka"})
    return wyniki


def wczytaj_tabele(karta: dict, katalog: Path, plik: Path, *, teraz: str,
                   ostrzezenia: list[str] | None = None) -> list[str]:
    """Wczytuje tabelę od kontrahenta (źródło K); rejestruje plik jako dokument `tabela_kontrahenta`.

    Zwraca id zmienionych pozycji. Przy jakimkolwiek błędzie rzuca `BladTabeli` i nie zmienia karty.
    """
    plik = Path(plik)
    try:
        wb = openpyxl.load_workbook(plik, data_only=True)
    except Exception as e:  # noqa: BLE001 – każdy problem z otwarciem pliku to błąd tabeli
        raise BladTabeli(f"Nie da się otworzyć pliku {plik.name}: {e}") from e
    if ARKUSZ_MAPA not in wb.sheetnames:
        raise BladTabeli("Brak arkusza _mapa – plik nie jest tabelą wygenerowaną przez program albo ukryty arkusz "
                         "został usunięty. Dane trzeba przepisać ręcznie albo wysłać kontrahentowi nową tabelę.")
    grupy = _czytaj_mape(wb[ARKUSZ_MAPA])
    wymagania = {p.wymaganie["id"]: p.wymaganie for p in pozycje_dla(karta)}

    bledy: list[str] = []
    wartosci, wiersze, uzyte = [], [], set()
    for g in grupy:
        kandydaci = _arkusze_grupy(wb, g)
        if not kandydaci:
            bledy.append(f"Nie znaleziono arkusza „{g.arkusz}” – nagłówki kolumn zostały zmienione albo arkusz "
                         "usunięto.")
            continue
        if len(kandydaci) > 1:
            bledy.append(f"Dane arkusza „{g.arkusz}” są w kilku arkuszach ({', '.join(f'„{a.title}”' for a in kandydaci)})"
                         " – proszę przenieść wszystkie wiersze do jednego arkusza.")
            continue
        ws = kandydaci[0]
        uzyte.add(ws.title)
        bledy += _kolumny_spoza_mapy(ws, g)
        if g.pozycja == "*":
            wartosci += _czytaj_ogolne(ws, g, wymagania, bledy, karta)
        elif g.pozycja in wymagania:
            wiersze += _czytaj_tabele(ws, g, wymagania[g.pozycja], bledy, karta)
    for nr, ws in enumerate(wb.worksheets):
        if ws.title in uzyte or ws.title in (ARKUSZ_MAPA, ARKUSZ_INFO) or nr == 0 or not _ma_dane(ws):
            continue
        bledy.append(f"Arkusz „{ws.title}” nie należy do tabeli – zawarte w nim dane nie zostałyby wczytane; "
                     "proszę przenieść je do właściwego arkusza.")
    if bledy:
        raise BladTabeli("Tabela nie została wczytana:\n" + "\n".join(f"– {b}" for b in bledy))

    nowa = copy.deepcopy(karta)
    istniejace = {d["id"] for d in nowa["dokumenty"]}
    id = dodaj_dokument(nowa, katalog, plik, skad=f"tabela Excel {plik.name}", data_otrzymania=teraz[:10],
                        rodzaj="tabela_kontrahenta")
    odczyt = {"dokument": id, "rodzaj": "tabela_kontrahenta", "nazwa_zakladu": None, "data_dokumentu": None,
              "wartosci": wartosci, "wiersze": wiersze, "uwagi_jakosci": []}
    try:
        zmienione = zastosuj_odczyt(nowa, odczyt, teraz=teraz, ostrzezenia=ostrzezenia)
    except (ValueError, jsonschema.ValidationError) as e:
        if id not in istniejace:
            nowy = next(d for d in nowa["dokumenty"] if d["id"] == id)
            (Path(katalog) / nowy["plik"]).unlink(missing_ok=True)
        raise BladTabeli(f"Tabela nie została wczytana: {e}") from e
    karta.clear()
    karta.update(nowa)
    return zmienione
