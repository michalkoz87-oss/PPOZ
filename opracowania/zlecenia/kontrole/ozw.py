"""Kontrole danych do oceny zagrożenia wybuchem: O1 źródło parametrów substancji, O2 kubatura, O3 wentylacja."""
from . import SPOJNOSC, Wynik, braki, fmt, liczba, tekst, wiersze

TOLERANCJA_KUBATURY = 0.02
_ZRODLA_PARAMETROW = ("karta_charakterystyki", "badanie")


def _wynik(regula, pozycja, stan, opis, **kw) -> Wynik:
    return Wynik(regula=regula, przepis=SPOJNOSC, pozycja=pozycja, stan=stan, opis=opis, **kw)


def _dokumenty_wiersza(w) -> set[str]:
    surowy = w.zrodlo
    ids = {surowy.get("dokument")} | set(surowy.get("potwierdzenia", []))
    ids |= {war.get("dokument") for war in surowy.get("warianty", [])}
    return {i for i in ids if i}


def _o1(karta: dict) -> list[Wynik]:
    substancje = wiersze(karta, "ozw.substancje")
    if substancje is None:
        return [_wynik("O1", "ozw.substancje", "brak_danych", "Brak wykazu substancji palnych (ozw.substancje).")]
    rodzaje = {d["id"]: d["rodzaj"] for d in karta["dokumenty"]}
    wyniki = []
    for w in substancje:
        if not any(rodzaje.get(d) in _ZRODLA_PARAMETROW for d in _dokumenty_wiersza(w)):
            wyniki.append(_wynik("O1", "ozw.substancje", "uwaga",
                                 f"{w.dane.get('nazwa')}: parametry bez źródła – brak karty charakterystyki "
                                 "lub badania potwierdzającego substancję."))
    pyly = [str(w.dane.get("nazwa")) for w in substancje if tekst(w.dane.get("postac")) in ("pył", "pyl")]
    badania = karta["pozycje"].get("ozw.badania_pylow")
    if pyly and (badania is None or badania["stan"] == "brak"):
        wyniki.append(_wynik("O1", "ozw.badania_pylow", "uwaga",
                             f"Pyły palne ({', '.join(pyly)}) bez wyników badań (ozw.badania_pylow) ani informacji, "
                             "że badań nie ma."))
    return wyniki or [_wynik("O1", "ozw.substancje", "zgodne", "Parametry wszystkich substancji mają źródło.")]


def _o2_o3(karta: dict) -> list[Wynik]:
    pomieszczenia = wiersze(karta, "ozw.pomieszczenia")
    if pomieszczenia is None:
        return [_wynik("O2", "ozw.pomieszczenia", "brak_danych", "Brak wykazu pomieszczeń (ozw.pomieszczenia).")]
    wyniki = []
    for p in pomieszczenia:
        nazwa = p.dane.get("nazwa")
        wymiary = {k: liczba(p.dane.get(k)) for k in ("dlugosc", "szerokosc", "wysokosc", "kubatura")}
        brak = [k for k, v in wymiary.items() if v is None]
        if brak:
            wyniki.append(_wynik("O2", "ozw.pomieszczenia", "brak_danych", f"{nazwa}: {braki(p, brak)}."))
        else:
            iloczyn = wymiary["dlugosc"] * wymiary["szerokosc"] * wymiary["wysokosc"]
            kub = wymiary["kubatura"]
            if iloczyn > 0 and abs(kub - iloczyn) / iloczyn > TOLERANCJA_KUBATURY:
                wyniki.append(_wynik("O2", "ozw.pomieszczenia", "niespojnosc",
                                     f"{nazwa}: kubatura {fmt(kub)} m3 nie zgadza się z wymiarami "
                                     f"{fmt(wymiary['dlugosc'])} × {fmt(wymiary['szerokosc'])} × "
                                     f"{fmt(wymiary['wysokosc'])} m = {fmt(iloczyn)} m3.",
                                     wartosc=kub, limit=iloczyn, dla_kontrahenta=True))
            else:
                wyniki.append(_wynik("O2", "ozw.pomieszczenia", "zgodne",
                                     f"{nazwa}: kubatura zgodna z wymiarami.", wartosc=kub, limit=iloczyn))

        wentylacja = tekst(p.dane.get("wentylacja"))
        if wentylacja is None:
            wyniki.append(_wynik("O3", "ozw.pomieszczenia", "brak_danych", f"{nazwa}: {braki(p, ['wentylacja'])}."))
        elif wentylacja == "mechaniczna":
            brak = [k for k in ("wydajnosc", "praca") if p.dane.get(k) in (None, "")]
            if brak:
                wyniki.append(_wynik("O3", "ozw.pomieszczenia", "brak_danych",
                                     f"{nazwa}: wentylacja mechaniczna – {braki(p, brak)}."))
            else:
                wyniki.append(_wynik("O3", "ozw.pomieszczenia", "zgodne", f"{nazwa}: dane wentylacji kompletne."))
        else:
            wyniki.append(_wynik("O3", "ozw.pomieszczenia", "zgodne", f"{nazwa}: wentylacja {wentylacja}."))
    return wyniki


def kontrole(karta: dict, *, teraz: str) -> list[Wynik]:
    return _o1(karta) + _o2_o3(karta)
