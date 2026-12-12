"""Plik `stan-prac.md`: metryka, decyzje, przyjęte dane, otwarte punkty i wyniki kontroli – do czytania przez autora."""
import datetime as dt

from .karta import kolumny_sprzeczne, opis_klucza, wpisy_autora, zmiana_wzgledem_poprzedniego
from .kontrole import Wynik, fmt
from .wymagania import FORMY, NAZWY_RODZAJOW, opis_warunku, pozycje_dla, wczytaj_wymagania

SEKCJE = ("Metryka", "Decyzje użytkownika", "Przyjęte dane", "Otwarte: braki", "Otwarte: sprzeczności",
          "Otwarte: do potwierdzenia", "Do ustalenia przez autora", "Wyniki kontroli")
_FORMY_AUTORA = ("wizja", "uzytkownik")
_GRUPY_KONTROLI = (("przekroczenie", "Przekroczenia"), ("niespojnosc", "Niespójności"),
                   ("brak_danych", "Brak danych"), ("uwaga", "Uwagi"))
_BRAK = "(brak)"


def _data(tekst: str | None) -> str:
    try:
        return dt.date.fromisoformat(tekst[:10]).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        return tekst or ""


def _wartosc(v, jednostka: str | None = None) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        tekst = "tak" if v else "nie"
    elif isinstance(v, (int, float)):
        tekst = fmt(float(v))
    else:
        tekst = str(v)
    return f"{tekst} {jednostka}" if jednostka else tekst


def _komorka(v) -> str:
    return _wartosc(v).replace("|", "\\|").replace("\n", " ")


def _dokument(karta: dict, id: str | None) -> str | None:
    return next((d["nazwa"] for d in karta["dokumenty"] if d["id"] == id), id)


def _skad(karta: dict, zrodlo: str | None, dokument: str | None, strona: int | None, *, mysl: bool = True) -> str:
    """„[P] – wniosek.pdf, s. 3” (albo bez myślnika do komórki tabeli); puste, gdy brak źródła."""
    czesci = [f"[{zrodlo}]"] if zrodlo else []
    if dokument:
        miejsce = _dokument(karta, dokument) + (f", s. {strona}" if strona else "")
        czesci.append(f"– {miejsce}" if mysl else miejsce)
    return " ".join(czesci)


def _potwierdzenia(karta: dict, rec: dict) -> str:
    inne = [_dokument(karta, d) for d in rec.get("potwierdzenia", [])]
    return f"; potwierdzone w: {', '.join(inne)}" if inne else ""


def _naglowek(w: dict) -> str:
    return f"{w['nazwa']} (`{w['id']}`)"


def _etykieta(kolumna: dict) -> str:
    return f"{kolumna['nazwa']} ({kolumna['jednostka']})" if kolumna.get("jednostka") else kolumna["nazwa"]


def _klucz(wiersz: dict) -> str:
    return opis_klucza(wiersz["klucz"])


def _lista(linie: list[str]) -> list[str]:
    return linie or [_BRAK]


# --- sekcje ---------------------------------------------------------------------------------------

def _z_metryki(karta: dict, pole: str):
    """Pole metryki albo – gdy puste – przyjęta wartość pozycji `uzytkownik.<pole>` (ustawianej poleceniem ustaw)."""
    if karta["metryka"].get(pole):
        return karta["metryka"][pole]
    rec = karta["pozycje"].get(f"uzytkownik.{pole}")
    return rec["wartosc"] if rec and rec["stan"] in ("otrzymano", "decyzja") else None


def _metryka(karta: dict) -> list[str]:
    m = karta["metryka"]
    tryb = "aktualizacja" if m["tryb"] == "aktualizacja" else "nowe opracowanie"
    linie = [
        f"- Rodzaj: {NAZWY_RODZAJOW[m['rodzaj']]}, tryb: {tryb}",
        f"- Zakład: {m['zaklad']}, {m['adres']}",
        f"- Kontrahent: {m['kontrahent']}; kontakty: {', '.join(m['kontakty']) or 'brak'}",
        f"- Folder w Dropboxie: {m['folder_dropbox']}",
        f"- Data założenia: {_data(m['data_zalozenia'])}",
        f"- Stan prawny WT: {_z_metryki(karta, 'stan_prawny_wt') or 'nieustalony'}",
        f"- Autor: {_z_metryki(karta, 'autor') or 'nieustalony'}; "
        f"osoba podpisująca: {_z_metryki(karta, 'osoba_podpisujaca') or 'nieustalona'}",
    ]
    poprzednie = m.get("poprzednie_opracowanie")
    if poprzednie:
        plik = _dokument(karta, poprzednie["dokument"]) if poprzednie.get("dokument") else None
        czesci = [plik, f"z {_data(poprzednie['data'])}" if poprzednie.get("data") else None]
        uwagi = [u for u, brak in (("plik niezarejestrowany", not plik), ("data nieustalona", not poprzednie.get("data")))
                 if brak]
        linie.append(f"- Poprzednie opracowanie: {' '.join(c for c in czesci if c)}"
                     + (f" ({', '.join(uwagi)})" if uwagi else ""))
    linie += [f"- Wątek Gmail: {m.get('watek_gmail') or 'brak'}",
              f"- Link do przesyłania plików: {m.get('link_przesylania') or 'brak'}"]

    linie += ["", "### Dokumenty", ""]
    if karta["dokumenty"]:
        linie += ["| Id | Plik | Rodzaj | Otrzymano | Skąd | Przeczytany |", "|---|---|---|---|---|---|"]
        linie += [f"| {d['id']} | {_komorka(d['nazwa'])} | {d.get('rodzaj') or 'nieokreślony'} | "
                  f"{_data(d['data_otrzymania'])} | {_komorka(d['skad'])} | {'tak' if d['przeczytany'] else 'nie'} |"
                  for d in karta["dokumenty"]]
    else:
        linie.append(_BRAK)
    uwagi = [f"- {d['id']}/{nr} {d['nazwa']}: {u['opis']}" + (" (do kontrahenta)" if u.get("do_kontrahenta") else "")
             + (f" – zamknięta {_data(u['zamknieta']['data'])}: {u['zamknieta']['uzasadnienie']}"
                if u.get("zamknieta") else "")
             for d in karta["dokumenty"] for nr, u in enumerate(d.get("uwagi_jakosci", []), start=1)]
    if uwagi:
        linie += ["", "### Uwagi do dokumentów", "", *uwagi]
    if karta["korespondencja"]:
        linie += ["", "### Korespondencja", "", "| Id | Stan | Temat | Utworzono | Wysłano | Punktów |",
                  "|---|---|---|---|---|---|"]
        linie += [f"| {k['id']} | {k['stan']} | {_komorka(k['temat'])} | {_data(k['data_utworzenia'])} | "
                  f"{_data(k.get('data_wyslania'))} | {len(k['punkty'])} |" for k in karta["korespondencja"]]
    return linie


def _decyzje(karta: dict, wymagania: list[dict]) -> list[str]:
    linie = []
    for w in wymagania:
        rec = karta["pozycje"].get(w["id"])
        if rec is None:
            continue
        if rec["stan"] == "nie_dotyczy":
            linie.append(f"- {_naglowek(w)}: nie dotyczy – {rec.get('uzasadnienie') or ''}".rstrip(" –"))
        elif rec["stan"] == "decyzja" and w["typ"] != "tabela":
            linie.append(f"- {_naglowek(w)}: {_wartosc(rec['wartosc'], rec.get('jednostka'))} – "
                         f"{rec.get('uzasadnienie') or ''}".rstrip(" –"))
        for wiersz in rec.get("wiersze", []):
            if wiersz["stan"] == "decyzja":
                skad = _dokument(karta, wiersz["dokument"]) if wiersz["dokument"] else f"[{wiersz['zrodlo']}]"
                linie.append(f"- {_naglowek(w)}, wiersz {_klucz(wiersz)}: wariant z {skad} – "
                             f"{wiersz.get('uzasadnienie') or ''}".rstrip(" –"))
            elif wiersz["stan"] == "nie_dotyczy":
                linie.append(f"- {_naglowek(w)}, wiersz {_klucz(wiersz)}: nie dotyczy – "
                             f"{wiersz.get('uzasadnienie') or ''}".rstrip(" –"))
                continue
            linie += _wpisy_autora(karta, w, wiersz)
    return _lista(linie)


def _wpisy_autora(karta: dict, w: dict, wiersz: dict) -> list[str]:
    """Kolumny wiersza ustalone przez autora: wartość, źródło, uzasadnienie i zastąpione wartości z dokumentów."""
    definicje = {c["klucz"]: c for c in w.get("kolumny", [])}
    linie = []
    for kolumna, c in wpisy_autora(wiersz).items():
        etykieta = _etykieta(definicje[kolumna]) if kolumna in definicje else kolumna
        linia = (f"- {_naglowek(w)}, wiersz {_klucz(wiersz)}: {etykieta} = {_wartosc(c['dane'][kolumna])} "
                 f"[{c['zrodlo']}] – {c.get('uzasadnienie') or ''}").rstrip(" –")
        z_dokumentow = [f"{_wartosc(x['dane'][kolumna])} – {_dokument(karta, x['dokument'])}"
                        for x in wiersz.get("wklady") or []
                        if x.get("dokument") and x["dane"].get(kolumna) is not None]
        if z_dokumentow:
            linia += f" (w dokumentach: {'; '.join(z_dokumentow)})"
        linie.append(linia)
    return linie


def _tabela_przyjeta(karta: dict, w: dict, wiersze: list[dict]) -> list[str]:
    kolumny = [c for c in w["kolumny"] if any(r["dane"].get(c["klucz"]) is not None for r in wiersze)]
    linie = ["", f"### {_naglowek(w)}", "",
             "| " + " | ".join([_etykieta(c) for c in kolumny] + ["Źródło"]) + " |",
             "|" + "---|" * (len(kolumny) + 1)]
    for r in wiersze:
        skad = _skad(karta, r["zrodlo"], r["dokument"], r.get("strona"), mysl=False)
        if r["stan"] == "decyzja":
            skad += " (decyzja)"
        autora = wpisy_autora(r)
        # Komórka ustalona przez autora ma swoje źródło w nawiasie – kolumna „Źródło” dotyczy reszty wiersza.
        komorki = [_komorka(r["dane"].get(c["klucz"])) + (f" [{autora[c['klucz']]['zrodlo']}]" if c["klucz"] in autora
                                                          else "") for c in kolumny]
        linie.append("| " + " | ".join(komorki + [skad]) + " |")
    return linie


def _przyjete(karta: dict, wymagania: list[dict]) -> list[str]:
    wartosci, tabele = [], []
    for w in wymagania:
        rec = karta["pozycje"].get(w["id"])
        if rec is None:
            continue
        if w["typ"] == "tabela":
            wiersze = [r for r in rec.get("wiersze", []) if r["stan"] in ("otrzymano", "decyzja")]
            if wiersze and rec["stan"] != "nie_dotyczy":
                tabele += _tabela_przyjeta(karta, w, wiersze)
        elif rec["stan"] == "otrzymano" and w["typ"] == "dokument" and w["forma"] == "dokument":
            pliki = [_dokument(karta, d) for d in [rec.get("dokument"), *rec.get("potwierdzenia", [])] if d]
            wartosci.append(f"- {_naglowek(w)}: {', '.join(pliki) or _wartosc(rec['wartosc'])}")
        elif rec["stan"] in ("otrzymano", "decyzja"):
            skad = _skad(karta, rec.get("zrodlo"), rec.get("dokument"), rec.get("strona"))
            linia = f"- {_naglowek(w)}: {_wartosc(rec['wartosc'], rec.get('jednostka'))}"
            linia += f" {skad}" if skad else ""
            linia += " (decyzja)" if rec["stan"] == "decyzja" else _potwierdzenia(karta, rec)
            wartosci.append(linia)
    if not wartosci and not tabele:
        return [_BRAK]
    return wartosci + tabele


_ZMIANA = " – zmiana względem poprzedniego opracowania (kontrahent nie jest o nią pytany; przyjmij decyzją)"


def _sprzecznosci(karta: dict, wymagania: list[dict]) -> list[str]:
    linie = []
    for w in wymagania:
        rec = karta["pozycje"].get(w["id"])
        if rec is None:
            continue
        if w["typ"] != "tabela" and rec["stan"] == "sprzeczne":
            linie.append(f"- {_naglowek(w)}{_ZMIANA if zmiana_wzgledem_poprzedniego(karta, rec) else ''}:")
            linie += [f"  {nr}. {_wartosc(v['wartosc'], v.get('jednostka'))} "
                      f"{_skad(karta, v['zrodlo'], v['dokument'], v.get('strona'))}".rstrip()
                      for nr, v in enumerate(rec["warianty"], 1)]
        for wiersz in rec.get("wiersze", []):
            if wiersz["stan"] != "sprzeczne":
                continue
            definicje = {c["klucz"]: c for c in w["kolumny"]}
            rozne = kolumny_sprzeczne(wiersz)
            zmiana = _ZMIANA if zmiana_wzgledem_poprzedniego(karta, wiersz) else ""
            linie.append(f"- {_naglowek(w)}, wiersz {_klucz(wiersz)}{zmiana}:")
            for nr, v in enumerate(wiersz["warianty"], 1):
                dane = "; ".join(f"{_etykieta(definicje[k]) if k in definicje else k}: "
                                 f"{_wartosc(v['dane'].get(k)) or 'brak'}" for k in rozne)
                linie.append(f"  {nr}. {dane} {_skad(karta, v['zrodlo'], v['dokument'], v.get('strona'))}".rstrip())
    if not linie:
        return [_BRAK]
    return ["Rozstrzygnięcie: `python -m zlecenia decyzja <katalog> --pozycja <id> --wariant <nr> "
            "--uzasadnienie \"…\"`; dla wiersza tabeli także `--wiersz \"<wartości klucza rozdzielone |>\"`.",
            "", *linie]


_NIEJEDNOZNACZNY = ("klucz niejednoznaczny – kilka pasujących wierszy (kontrahent nie jest o niego pytany, "
                    "nie trafia do tabeli Excel ani do kontroli); "
                    "przypisz dane poleceniem `ustaw … --wiersz \"<kod>|<miejsce>\" --kolumna …` "
                    "i wyłącz ten wiersz poleceniem `nie-dotyczy … --wiersz`")


def _do_potwierdzenia(karta: dict, wymagania: list[dict]) -> list[str]:
    opis = {"do_potwierdzenia": "do potwierdzenia", "niepewne": "niepewny odczyt"}
    linie = []
    for w in wymagania:
        rec = karta["pozycje"].get(w["id"])
        if rec is None:
            continue
        if w["typ"] != "tabela" and rec["stan"] in opis:
            skad = _skad(karta, rec.get("zrodlo"), rec.get("dokument"), rec.get("strona"))
            linie.append(f"- {_naglowek(w)}: {_wartosc(rec['wartosc'], rec.get('jednostka'))} {skad} – "
                         f"{opis[rec['stan']]}")
        for wiersz in rec.get("wiersze", []):
            if wiersz["stan"] in opis:
                skad = _skad(karta, wiersz["zrodlo"], wiersz["dokument"], wiersz.get("strona"))
                stan = opis[wiersz["stan"]]
                if wiersz.get("niejednoznaczny"):
                    stan = _NIEJEDNOZNACZNY
                linie.append(f"- {_naglowek(w)}, wiersz {_klucz(wiersz)}: {skad} – {stan}")
    return _lista(linie)


def _braki(karta: dict, wymagania: list[dict], formy_autora: bool) -> list[str]:
    linie = []
    for p in pozycje_dla(karta):
        w = p.wymaganie
        if (w["forma"] in _FORMY_AUTORA) != formy_autora:
            continue
        rec = karta["pozycje"].get(w["id"])
        if rec is not None and rec["stan"] != "brak":
            continue
        linia = f"- {_naglowek(w)} – {FORMY[w['forma']]}"
        if p.dotyczy is None:
            linia += f"; o ile {opis_warunku(w.get('gdy'), wymagania)}"
        if not w.get("obowiazkowa", True):
            linia += "; nieobowiązkowa"
        linie.append(linia)
    return _lista(linie)


def _kontrole(kontrole: list[Wynik]) -> list[str]:
    if not kontrole:
        return [_BRAK]
    zgodne = sum(1 for k in kontrole if k.stan == "zgodne")
    linie = [f"Zgodne: {zgodne}."]
    for stan, tytul in _GRUPY_KONTROLI:
        grupa = [k for k in kontrole if k.stan == stan]
        if grupa:
            linie += ["", f"### {tytul}", ""]
            linie += [f"- {k.regula} (`{k.pozycja}`): {k.opis} ({k.przepis})" for k in grupa]
    return linie


# --- API ------------------------------------------------------------------------------------------

def generuj_stan_prac(karta: dict, kontrole: list[Wynik]) -> str:
    """Treść `stan-prac.md` dla karty i wyników kontroli."""
    wymagania = wczytaj_wymagania(karta["metryka"]["rodzaj"])
    m = karta["metryka"]
    tresc = {
        "Metryka": _metryka(karta),
        "Decyzje użytkownika": _decyzje(karta, wymagania),
        "Przyjęte dane": _przyjete(karta, wymagania),
        "Otwarte: braki": _braki(karta, wymagania, formy_autora=False),
        "Otwarte: sprzeczności": _sprzecznosci(karta, wymagania),
        "Otwarte: do potwierdzenia": _do_potwierdzenia(karta, wymagania),
        "Do ustalenia przez autora": _braki(karta, wymagania, formy_autora=True),
        "Wyniki kontroli": _kontrole(kontrole),
    }
    linie = [f"# Stan prac – {NAZWY_RODZAJOW[m['rodzaj']]} – {m['zaklad']}", "",
             "Plik generowany z `zlecenie.json` – zmiany wprowadza się poleceniami programu, nie w tym pliku."]
    for tytul in SEKCJE:
        linie += ["", f"## {tytul}", "", *tresc[tytul]]
    return "\n".join(linie) + "\n"
