"""Rejestr dokumentów zlecenia, przygotowanie plików do odczytu i zastosowanie wyniku odczytu w karcie.

Odczyt treści robi Claude (tekst i obrazy z `przygotuj_do_odczytu`); wynik w formacie
`schematy/odczyt.schema.json` trafia do karty przez `zastosuj_odczyt` – w całości albo wcale.
"""
import copy
import functools
import hashlib
import json
import shutil
import subprocess
import unicodedata
from importlib import resources
from pathlib import Path

import jsonschema
import pymupdf

from . import karta as K
from .kody import normalizuj_kod
from .liczby import liczba_w_jednostce
from .wymagania import wczytaj_wymagania

RODZAJE_DOKUMENTOW = ("wniosek_o_zezwolenie", "wykaz_odpadow", "opis_procesu", "rzut", "plan_zagospodarowania",
                      "karta_charakterystyki", "dtr", "badanie", "procedura", "poprzednie_opracowanie",
                      "odpowiedz_email", "tabela_kontrahenta", "wizja", "inne")

_ZRODLA = {"badanie": "B", "odpowiedz_email": "K", "tabela_kontrahenta": "K", "wizja": "I"}

# Dokument danego rodzaju sam jest pozycją typu „dokument” z listy wymagań – odczyt zalicza ją od razu,
# żeby e-mail nie prosił o plik, który już jest.
POZYCJA_DOKUMENTU = {
    "operat": {"wniosek_o_zezwolenie": "operat.wniosek", "rzut": "budynki.rzuty",
               "plan_zagospodarowania": "teren.plan_zagospodarowania"},
    "ozw": {"karta_charakterystyki": "ozw.karty_charakterystyki", "opis_procesu": "ozw.opis_procesu",
            "dtr": "ozw.dtr", "procedura": "ozw.procedury", "rzut": "ozw.rzuty"},
}
# Wartość pozycji „dokument” (forma dokument): kilka plików to kilka wkładów tej samej wartości, nie sprzeczność;
# które pliki – mówią dokument i potwierdzenia pozycji.
PRZEKAZANO = "przekazano"
_MIN_ZNAKOW_NA_STRONIE = 200
_OBRAZY = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".gif", ".webp"}
_TEKSTOWE = {".txt", ".md", ".eml", ".csv", ".tsv", ".json"}
_BOK_OBRAZU = 2200


def zrodlo_dla(rodzaj: str | None) -> str:
    """Oznaczenie źródła danych z rodzaju dokumentu: badanie → B, informacja zleceniodawcy → K, wizja → I, reszta → P."""
    return _ZRODLA.get(rodzaj, "P")


# --- rejestr dokumentów ---------------------------------------------------------------------------

def _sha256(plik: Path) -> str:
    h = hashlib.sha256()
    with open(plik, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def _nastepne_id(karta: dict) -> str:
    numery = [int(d["id"][1:]) for d in karta["dokumenty"]]
    return f"D{max(numery, default=0) + 1:02d}"


def dodaj_dokument(karta: dict, katalog: Path, plik: Path, *, skad: str, data_otrzymania: str,
                   rodzaj: str | None = None) -> str:
    """Kopiuje plik do `katalog/pliki/` (nazwa w NFC) i rejestruje go w karcie; zwraca D01, D02…

    Ten sam plik (SHA-256) zarejestrowany drugi raz zwraca istniejące id. Inny plik o tej samej nazwie
    dostaje w nazwie swoje id, np. „rzut (D02).pdf”.
    """
    if rodzaj is not None and rodzaj not in RODZAJE_DOKUMENTOW:
        raise ValueError(f"Nieznany rodzaj dokumentu: {rodzaj!r} (dozwolone: {', '.join(RODZAJE_DOKUMENTOW)})")
    plik = Path(plik)
    skrot = _sha256(plik)
    for d in karta["dokumenty"]:
        if d["sha256"] == skrot:
            return d["id"]

    id = _nastepne_id(karta)
    nazwa = unicodedata.normalize("NFC", plik.name)
    pliki = Path(katalog) / "pliki"
    pliki.mkdir(parents=True, exist_ok=True)
    cel = pliki / nazwa
    if cel.exists():
        cel = pliki / f"{Path(nazwa).stem} ({id}){Path(nazwa).suffix}"
    shutil.copy2(plik, cel)
    karta["dokumenty"].append({
        "id": id, "nazwa": nazwa, "plik": f"pliki/{cel.name}", "sha256": skrot, "skad": skad,
        "data_otrzymania": data_otrzymania, "rodzaj": rodzaj, "przeczytany": False,
        "nazwa_zakladu": None, "data_dokumentu": None, "uwagi_jakosci": [],
    })
    return id


def zamknij_uwage(karta: dict, dokument: str, nr: int, *, uzasadnienie: str, teraz: str) -> None:
    """Zamyka uwagę nr (od 1, jak w stan-prac.md) dokumentu – nie wraca już w e-mailach z przypomnieniem."""
    uwagi = _dokument(karta, dokument).get("uwagi_jakosci", [])
    if not 1 <= nr <= len(uwagi):
        raise ValueError(f"Dokument {dokument} nie ma uwagi nr {nr} (uwag: {len(uwagi)}).")
    uwagi[nr - 1]["zamknieta"] = {"data": teraz, "uzasadnienie": uzasadnienie}


def _dokument(karta: dict, id: str) -> dict:
    for d in karta["dokumenty"]:
        if d["id"] == id:
            return d
    raise ValueError(f"Dokument {id} nie jest zarejestrowany w karcie")


# --- przygotowanie do odczytu ---------------------------------------------------------------------

def _tekst_pdf(plik: Path) -> str:
    wynik = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(plik), "-"],
                           capture_output=True, check=True)
    return wynik.stdout.decode("utf-8", errors="replace")


def _strony_bez_tekstu(plik: Path) -> list[int]:
    with pymupdf.open(plik) as doc:
        return [i + 1 for i, strona in enumerate(doc) if len(strona.get_text().strip()) < _MIN_ZNAKOW_NA_STRONIE]


def _renderuj_strone(plik: Path, nr: int, cel_bez_rozszerzenia: Path) -> Path:
    subprocess.run(["pdftoppm", "-jpeg", "-r", "150", "-scale-to", str(_BOK_OBRAZU), "-f", str(nr), "-l", str(nr),
                    "-singlefile", str(plik), str(cel_bez_rozszerzenia)], capture_output=True, check=True)
    return cel_bez_rozszerzenia.with_suffix(".jpg")


def _obraz_pomniejszony(plik: Path, cel: Path) -> Path:
    pix = pymupdf.Pixmap(str(plik))
    if pix.alpha:
        pix = pymupdf.Pixmap(pix, 0)
    if pix.colorspace and pix.colorspace.n not in (1, 3):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    bok = max(pix.width, pix.height)
    if bok > _BOK_OBRAZU:
        skala = _BOK_OBRAZU / bok
        pix = pymupdf.Pixmap(pix, max(1, int(pix.width * skala)), max(1, int(pix.height * skala)), None)
    pix.save(str(cel), output="jpeg")
    return cel


def _tekst_docx(plik: Path) -> str:
    import docx
    d = docx.Document(str(plik))
    linie = [p.text for p in d.paragraphs]
    for t in d.tables:
        linie.append("")
        for wiersz in t.rows:
            linie.append("\t".join(c.text.strip() for c in wiersz.cells))
    return "\n".join(linie)


def _tekst_xlsx(plik: Path) -> str:
    """Arkusze jako tekst rozdzielany tabulatorami. Komórka scalona ma wartość w każdym polu zakresu
    z dopiskiem „[scalona z B2]” – inaczej wartość wpisana raz dla grupy wierszy widać tylko w pierwszym."""
    import openpyxl
    wb = openpyxl.load_workbook(str(plik), data_only=True)
    linie = []
    for ws in wb.worksheets:
        scalone = {}
        for zakres in ws.merged_cells.ranges:
            lewa_gorna = ws.cell(zakres.min_row, zakres.min_col)
            if lewa_gorna.value is None:
                continue
            for r in range(zakres.min_row, zakres.max_row + 1):
                for c in range(zakres.min_col, zakres.max_col + 1):
                    if (r, c) != (zakres.min_row, zakres.min_col):
                        scalone[(r, c)] = f"{lewa_gorna.value} [scalona z {lewa_gorna.coordinate}]"
        linie.append(f"## Arkusz: {ws.title}")
        for r, wiersz in enumerate(ws.iter_rows(values_only=True), start=1):
            wartosci = [scalone.get((r, c), v) for c, v in enumerate(wiersz, start=1)]
            if any(v is not None for v in wartosci):
                linie.append("\t".join("" if v is None else str(v) for v in wartosci).rstrip("\t"))
        linie.append("")
    wb.close()
    return "\n".join(linie)


def _przygotuj_plik(plik: Path, odczyt: Path, id: str) -> tuple[str, list[Path], str | None]:
    rozszerzenie = plik.suffix.lower()
    tekst, obrazy, uwaga = "", [], None
    if rozszerzenie == ".pdf":
        tekst = _tekst_pdf(plik)
        obrazy = [_renderuj_strone(plik, nr, odczyt / f"{id}-{nr}") for nr in _strony_bez_tekstu(plik)]
    elif rozszerzenie == ".docx":
        tekst = _tekst_docx(plik)
    elif rozszerzenie in (".xlsx", ".xlsm"):
        tekst = _tekst_xlsx(plik)
    elif rozszerzenie in _OBRAZY:
        obrazy = [_obraz_pomniejszony(plik, odczyt / f"{id}-1.jpg")]
    elif rozszerzenie in _TEKSTOWE:
        tekst = plik.read_text("utf-8", errors="replace")
    else:
        uwaga = f"Format {rozszerzenie or 'bez rozszerzenia'} – program nie przygotowuje go do odczytu."
    return tekst, obrazy, uwaga


def przygotuj_do_odczytu(karta: dict, katalog: Path) -> list[dict]:
    """Dla nieprzeczytanych dokumentów zapisuje `odczyt/<id>.txt` i obrazy stron bez tekstu `odczyt/<id>-<n>.jpg`.

    Zwraca `[{"dokument", "tekst", "obrazy": [ścieżki], "uwaga"}]`; `uwaga` opisuje format, którego program
    nie umie przygotować (np. DWG) – taki dokument trzeba obejrzeć ręcznie.
    """
    katalog = Path(katalog)
    odczyt = katalog / "odczyt"
    odczyt.mkdir(parents=True, exist_ok=True)
    wyniki = []
    for d in karta["dokumenty"]:
        if d["przeczytany"]:
            continue
        plik = katalog / d["plik"]
        try:
            tekst, obrazy, uwaga = _przygotuj_plik(plik, odczyt, d["id"])
        except Exception as e:  # noqa: BLE001 – uszkodzony plik nie może zatrzymać pozostałych dokumentów
            tekst, obrazy = "", []
            uwaga = (f"Pliku nie da się otworzyć ({type(e).__name__}: {e}) – trzeba go obejrzeć ręcznie "
                     "albo poprosić kontrahenta o ponowne przesłanie.")
        (odczyt / f"{d['id']}.txt").write_text(tekst, "utf-8")
        wyniki.append({"dokument": d["id"], "tekst": tekst, "obrazy": [str(o) for o in obrazy], "uwaga": uwaga})
    return wyniki


# --- zastosowanie odczytu -------------------------------------------------------------------------

@functools.cache
def _schemat() -> dict:
    return json.loads(resources.files("zlecenia").joinpath("schematy/odczyt.schema.json").read_text("utf-8"))


def _liczba(wartosc, gdzie: str, docelowa: str | None, jednostka: str | None = None) -> tuple[float, bool]:
    try:
        return liczba_w_jednostce(wartosc, docelowa, jednostka)
    except ValueError as e:
        raise ValueError(f"{gdzie}: {e}") from None


def _opcja_poprawna(wartosc, opcje: list[str] | None) -> bool:
    if not opcje or wartosc is None:
        return True
    return str(wartosc).strip().lower() in {o.lower() for o in opcje}


_TAK_NIE = {"tak": True, "t": True, "nie": False, "n": False}


def _tak_nie(wartosc) -> tuple:
    """(True/False, rozpoznana) dla „tak”/„nie” w dowolnej wielkości liter albo wartości logicznej."""
    if isinstance(wartosc, bool):
        return wartosc, True
    if isinstance(wartosc, str) and wartosc.strip().lower() in _TAK_NIE:
        return _TAK_NIE[wartosc.strip().lower()], True
    return wartosc, False


def _przygotuj_wartosc(w: dict, wym: dict) -> tuple:
    """Zwraca (wartość, jednostka, pewność) po sprawdzeniu typu, jednostki i listy opcji."""
    gdzie = f"pozycja {w['pozycja']}"
    wartosc, jednostka, pewnosc = w["wartosc"], w["jednostka"], w["pewnosc"]
    wymagana = wym.get("jednostka")
    if wym["typ"] == "wartosc" and wymagana:
        liczba, dwuznaczna = _liczba(wartosc, gdzie, wymagana, jednostka)
        wartosc, jednostka = liczba, wymagana
        if dwuznaczna:
            pewnosc = "niska"
    elif wym["typ"] == "tak_nie" and wartosc is not None:
        wartosc, rozpoznana = _tak_nie(wartosc)
        if not rozpoznana:
            pewnosc = "niska"
    elif wym["typ"] == "wybor" and not _opcja_poprawna(wartosc, wym.get("opcje")):
        pewnosc = "niska"
    elif wym["typ"] == "dokument" and wym["forma"] == "dokument":
        wartosc, jednostka = PRZEKAZANO, None
    return wartosc, jednostka, pewnosc


def _przygotuj_wiersz(w: dict, wym: dict) -> tuple[dict, str]:
    """Zwraca (dane, pewność) po normalizacji kodów, liczb i sprawdzeniu kolumn."""
    gdzie = f"wiersz pozycji {w['pozycja']}"
    kolumny = {c["klucz"]: c for c in wym["kolumny"]}
    nieznane = sorted(set(w["dane"]) - set(kolumny))
    if nieznane:
        raise ValueError(f"{gdzie}: nieznane kolumny {nieznane} (dozwolone: {sorted(kolumny)})")
    dane, pewnosc = {}, w["pewnosc"]
    for klucz, wartosc in w["dane"].items():
        kol = kolumny[klucz]
        if wartosc is None or (isinstance(wartosc, str) and not wartosc.strip()):
            dane[klucz] = None
            continue
        if klucz == "kod":
            try:
                wartosc = normalizuj_kod(str(wartosc))
            except ValueError as e:
                raise ValueError(f"{gdzie}: {e}") from None
        elif kol["typ"] == "liczba":
            wartosc, dwuznaczna = _liczba(wartosc, f"{gdzie}, kolumna {klucz}", kol.get("jednostka"))
            if dwuznaczna:
                pewnosc = "niska"
        elif kol["typ"] == "tak_nie":
            wartosc, rozpoznana = _tak_nie(wartosc)
            if not rozpoznana:
                pewnosc = "niska"
        elif kol["typ"] == "wybor" and not _opcja_poprawna(wartosc, kol.get("opcje")):
            pewnosc = "niska"
        dane[klucz] = wartosc
    pierwsza = wym["klucz"][0]
    if dane.get(pierwsza) is None:
        raise ValueError(f"{gdzie}: brak wartości kolumny identyfikującej wiersz ({pierwsza}): {w['dane']}")
    return dane, pewnosc


def przygotuj_wartosc(karta: dict, pozycja: str, wartosc, jednostka: str | None) -> tuple:
    """Sprawdza wartość podaną przez użytkownika tak jak wartość z odczytu; zwraca (wartość, jednostka, pewność)."""
    rodzaj = karta["metryka"]["rodzaj"]
    wym = next((w for w in wczytaj_wymagania(rodzaj) if w["id"] == pozycja), None)
    if wym is None:
        raise ValueError(f"Pozycja {pozycja!r} nie występuje na liście wymagań {rodzaj}")
    if wym["typ"] == "tabela":
        raise ValueError(f"Pozycja {pozycja!r} jest tabelą – wiersze wpisuje się przez odczyt albo tabelę Excel")
    return _przygotuj_wartosc({"pozycja": pozycja, "wartosc": wartosc, "jednostka": jednostka,
                               "pewnosc": "wysoka"}, wym)


def przygotuj_kolumne(karta: dict, pozycja: str, kolumna: str, wartosc, jednostka: str | None):
    """Sprawdza wartość kolumny wiersza tabeli podaną przez użytkownika; zwraca ją w postaci karty.
    W odróżnieniu od odczytu wartość niepewna (spoza opcji, dwuznaczna liczba) jest błędem."""
    rodzaj = karta["metryka"]["rodzaj"]
    wym = next((w for w in wczytaj_wymagania(rodzaj) if w["id"] == pozycja), None)
    if wym is None or wym["typ"] != "tabela":
        raise ValueError(f"Pozycja {pozycja!r} nie jest tabelą na liście wymagań {rodzaj}")
    kolumny = {c["klucz"]: c for c in wym["kolumny"]}
    if kolumna not in kolumny:
        raise ValueError(f"Pozycja {pozycja} nie ma kolumny {kolumna!r} (dozwolone: {', '.join(kolumny)})")
    if kolumna in wym["klucz"]:
        raise ValueError(f"Kolumna {kolumna!r} identyfikuje wiersz – nie zmienia się jej poleceniem ustaw")
    kol, gdzie = kolumny[kolumna], f"pozycja {pozycja}, kolumna {kolumna}"
    if kol["typ"] == "liczba":
        liczba, dwuznaczna = _liczba(wartosc, gdzie, kol.get("jednostka"), jednostka)
        if dwuznaczna:
            raise ValueError(f"{gdzie}: zapis {wartosc!r} jest dwuznaczny – podaj liczbę bez separatora tysięcy")
        return liczba
    if kol["typ"] == "tak_nie":
        logiczna, rozpoznana = _tak_nie(wartosc)
        if not rozpoznana:
            raise ValueError(f"{gdzie}: podaj „tak” albo „nie” (jest {wartosc!r})")
        return logiczna
    if kol["typ"] == "wybor":
        opcja = next((o for o in kol["opcje"] if o.lower() == str(wartosc).strip().lower()), None)
        if opcja is None:
            raise ValueError(f"{gdzie}: wartość {wartosc!r} spoza opcji ({', '.join(kol['opcje'])})")
        return opcja
    return wartosc


def _bez_historii(rec: dict | None) -> str:
    if rec is None:
        return ""
    return json.dumps({k: v for k, v in rec.items() if k != "historia"}, sort_keys=True, ensure_ascii=False)


def _ma_wklad(rec: dict, dok_id: str) -> bool:
    return (any(c["dokument"] == dok_id for c in rec.get("wklady") or [])
            or any(c["dokument"] == dok_id for w in rec.get("wiersze", []) for c in w.get("wklady") or []))


def zastosuj_odczyt(karta: dict, odczyt: dict, *, teraz: str, ostrzezenia: list[str] | None = None) -> list[str]:
    """Wpisuje do karty wartości i wiersze odczytane z dokumentu; zwraca id pozycji, które się zmieniły.

    Najpierw sprawdza całość (schemat, dokument, pozycje, kolumny, liczby, kody, jednostki); przy błędzie
    rzuca wyjątek i karta zostaje bez zmian. Do `ostrzezenia` dopisuje wpisy autora, które zniknęły razem
    z wierszem, którego dokument po ponownym odczycie już nie podaje.
    """
    jsonschema.validate(odczyt, _schemat())
    _dokument(karta, odczyt["dokument"])
    wymagania = {w["id"]: w for w in wczytaj_wymagania(karta["metryka"]["rodzaj"])}

    def wymaganie(id: str, typ_tabela: bool) -> dict:
        if id not in wymagania:
            raise ValueError(f"Pozycja {id!r} nie występuje na liście wymagań {karta['metryka']['rodzaj']}")
        if (wymagania[id]["typ"] == "tabela") != typ_tabela:
            rodzaj = "wiersze" if typ_tabela else "wartości"
            raise ValueError(f"Pozycja {id!r} nie przyjmuje {rodzaj} (typ {wymagania[id]['typ']})")
        return wymagania[id]

    wartosci = [(w, *_przygotuj_wartosc(w, wymaganie(w["pozycja"], False))) for w in odczyt["wartosci"]]
    sama = POZYCJA_DOKUMENTU.get(karta["metryka"]["rodzaj"], {}).get(odczyt["rodzaj"])
    if sama in wymagania and all(w["pozycja"] != sama for w in odczyt["wartosci"]):
        wartosci.append(({"pozycja": sama, "strona": None}, PRZEKAZANO, None, "wysoka"))
    wiersze = [(w, *_przygotuj_wiersz(w, wymaganie(w["pozycja"], True))) for w in odczyt["wiersze"]]

    nowa = copy.deepcopy(karta)
    dok_id, rodzaj = odczyt["dokument"], odczyt["rodzaj"]
    zrodlo = zrodlo_dla(rodzaj)
    stan = "do_potwierdzenia" if rodzaj == "poprzednie_opracowanie" else None
    dotkniete = {w["pozycja"] for w, *_ in wartosci} | {w["pozycja"] for w in odczyt["wiersze"]}
    dotkniete |= {id for id, rec in nowa["pozycje"].items() if _ma_wklad(rec, dok_id)}
    przed = {id: _bez_historii(nowa["pozycje"].get(id)) for id in dotkniete}
    zawieszone = []
    if _dokument(nowa, dok_id)["przeczytany"]:
        # Ponowny odczyt zastępuje poprzedni: dokument nie może potwierdzać ani przeczyć sam sobie.
        zawieszone = K.usun_wklad(nowa, dok_id, teraz=teraz)

    for w, wartosc, jednostka, pewnosc in wartosci:
        K.ustaw_wartosc(nowa, w["pozycja"], wartosc, jednostka=jednostka, zrodlo=w.get("zrodlo") or zrodlo,
                        dokument=dok_id, strona=w["strona"], pewnosc=pewnosc, stan=stan, teraz=teraz)
    for w, dane, pewnosc in wiersze:
        K.dodaj_wiersz(nowa, w["pozycja"], dane, klucz=wymagania[w["pozycja"]]["klucz"],
                       zrodlo=w.get("zrodlo") or zrodlo,
                       dokument=dok_id, strona=w["strona"], pewnosc=pewnosc, stan=stan, teraz=teraz)
    usuniete = K.usun_wiersze_bez_dokumentu(nowa, zawieszone, dok_id, teraz=teraz)

    dok = _dokument(nowa, dok_id)
    zamkniete = {u["opis"]: u["zamknieta"] for u in dok.get("uwagi_jakosci", []) if u.get("zamknieta")}
    uwagi = copy.deepcopy(odczyt["uwagi_jakosci"])
    for u in uwagi:
        if u["opis"] in zamkniete:
            u["zamknieta"] = zamkniete[u["opis"]]
    dok.update(rodzaj=rodzaj, przeczytany=True, uwagi_jakosci=uwagi)
    if odczyt["nazwa_zakladu"] is not None:
        dok["nazwa_zakladu"] = odczyt["nazwa_zakladu"]
    if odczyt["data_dokumentu"] is not None:
        dok["data_dokumentu"] = odczyt["data_dokumentu"]
    if rodzaj == "poprzednie_opracowanie" and not nowa["metryka"].get("poprzednie_opracowanie"):
        nowa["metryka"]["poprzednie_opracowanie"] = {"dokument": dok_id, "data": odczyt["data_dokumentu"]}
    K.waliduj(nowa)

    karta.clear()
    karta.update(nowa)
    if ostrzezenia is not None:
        ostrzezenia += usuniete
    return sorted(id for id in dotkniete if _bez_historii(karta["pozycje"].get(id)) != przed[id])
