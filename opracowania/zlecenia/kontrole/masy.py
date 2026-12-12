"""Spójność mas odpadów (art. 43 ust. 1 pkt 4 lit. b–c ustawy o odpadach): reguły M1–M6."""
from ..kody import czy_niebezpieczny
from . import SPOJNOSC, Wynik, fmt, liczba, wartosc_pozycji, wiersze

TOLERANCJA_MG = 0.001


def _wynik(regula, pozycja, stan, opis, **kw) -> Wynik:
    return Wynik(regula=regula, przepis=SPOJNOSC, pozycja=pozycja, stan=stan, opis=opis, **kw)


def _suma(regula: str, odpady, kolumna: str, pozycja: str, karta: dict, nazwa: str) -> Wynik:
    deklarowana, problem = wartosc_pozycji(karta, pozycja, "Mg")
    if odpady is None:
        return _wynik(regula, "odpady.wykaz", "brak_danych", "Brak wykazu odpadów (odpady.wykaz).")
    bez_masy = [w.dane.get("kod") or "?" for w in odpady if liczba(w.dane.get(kolumna)) is None]
    if bez_masy or problem:
        opis = "; ".join(([problem] if problem else []) +
                         ([f"brak lub sprzeczna {kolumna} dla: {', '.join(map(str, bez_masy))}"] if bez_masy else []))
        return _wynik(regula, pozycja, "brak_danych", opis)
    skladniki = [liczba(w.dane[kolumna]) for w in odpady]
    suma = sum(skladniki)
    if abs(suma - deklarowana) <= TOLERANCJA_MG:
        return _wynik(regula, pozycja, "zgodne", f"Suma {nazwa} z wykazu odpadów: {fmt(suma)} Mg – zgodna.",
                      wartosc=suma, limit=deklarowana)
    # Różnica w obie strony to tylko uwaga dla autora (decyzja użytkownika 2026-12-12): we wnioskach masa łączna
    # bywa mniejsza od sumy, bo nie wszystkie odpady osiągają największą masę w tym samym czasie.
    return _wynik(regula, pozycja, "uwaga",
                  f"Suma {nazwa} z wykazu odpadów: {' + '.join(fmt(x) for x in skladniki)} = {fmt(suma)} Mg, "
                  f"a podana łączna masa wynosi {fmt(deklarowana)} Mg (różnica {fmt(abs(suma - deklarowana))} Mg).",
                  wartosc=suma, limit=deklarowana)


def _oznaczenie(tekst) -> str:
    return "".join(str(tekst).split()).casefold()


def miejsca_spoza_wykazu(karta: dict) -> dict[str, list[str]]:
    """Miejsca z wykazu odpadów, których nie ma w wykazie miejsc: {miejsce: [kody]}; pusty bez wykazu miejsc."""
    odpady, miejsca = wiersze(karta, "odpady.wykaz"), wiersze(karta, "miejsca.wykaz")
    if not odpady or not miejsca:
        return {}
    znane = {_oznaczenie(m.dane["oznaczenie"]) for m in miejsca if m.dane.get("oznaczenie") is not None}
    wynik: dict[str, list[str]] = {}
    for w in odpady:
        miejsce = w.dane.get("miejsce")
        if miejsce is not None and _oznaczenie(miejsce) not in znane:
            kody = wynik.setdefault(str(miejsce), [])
            if w.dane.get("kod") not in kody:
                kody.append(w.dane.get("kod"))
    return wynik


def _m6(karta: dict) -> list[Wynik]:
    if not wiersze(karta, "odpady.wykaz") or not wiersze(karta, "miejsca.wykaz"):
        return []
    spoza = miejsca_spoza_wykazu(karta)
    if not spoza:
        return [_wynik("M6", "odpady.wykaz", "zgodne", "Miejsca z wykazu odpadów są w wykazie miejsc magazynowania.")]
    opis = "; ".join(f"{m} ({', '.join(map(str, kody))})" for m, kody in spoza.items())
    return [_wynik("M6", "odpady.wykaz", "niespojnosc",
                   f"W wykazie odpadów podano miejsca magazynowania, których nie ma w wykazie miejsc: {opis} – "
                   "proszę o wskazanie, którym miejscom z wykazu (i z planu) odpowiadają, albo o uzupełnienie "
                   "wykazu miejsc.", dla_kontrahenta=True)]


def kontrole(karta: dict, *, teraz: str) -> list[Wynik]:
    odpady = wiersze(karta, "odpady.wykaz")
    wyniki = [
        _suma("M1", odpady, "masa_chwilowa", "odpady.masa_laczna_chwilowa", karta,
              "mas magazynowanych w tym samym czasie"),
        _suma("M2", odpady, "masa_roczna", "odpady.masa_laczna_roczna", karta, "mas rocznych"),
    ]

    laczna, p1 = wartosc_pozycji(karta, "odpady.masa_laczna_chwilowa", "Mg")
    wymiary, p2 = wartosc_pozycji(karta, "odpady.masa_max_z_wymiarow", "Mg")
    if p1 or p2:
        wyniki.append(_wynik("M3", "odpady.masa_max_z_wymiarow", "brak_danych", "; ".join(p for p in (p1, p2) if p)))
    elif laczna > wymiary + TOLERANCJA_MG:
        wyniki.append(_wynik("M3", "odpady.masa_max_z_wymiarow", "niespojnosc",
                             f"Maksymalna łączna masa magazynowana w tym samym czasie ({fmt(laczna)} Mg) jest większa "
                             f"niż największa masa wynikająca z wymiarów miejsc magazynowania ({fmt(wymiary)} Mg).",
                             wartosc=laczna, limit=wymiary, dla_kontrahenta=True))
    else:
        wyniki.append(_wynik("M3", "odpady.masa_max_z_wymiarow", "zgodne",
                             "Masa łączna nie przekracza masy wynikającej z wymiarów.", wartosc=laczna, limit=wymiary))

    if odpady:
        uwagi = []
        for w in odpady:
            ch, r = liczba(w.dane.get("masa_chwilowa")), liczba(w.dane.get("masa_roczna"))
            if ch is not None and r is not None and ch > r + TOLERANCJA_MG:
                uwagi.append(_wynik("M4", "odpady.wykaz", "uwaga",
                                    f"{w.dane.get('kod')} ({w.dane.get('miejsce')}): masa w tym samym czasie "
                                    f"{fmt(ch)} Mg większa niż masa roczna {fmt(r)} Mg.", wartosc=ch, limit=r))
        wyniki.extend(uwagi or [_wynik("M4", "odpady.wykaz", "zgodne",
                                       "Masy chwilowe nie przekraczają rocznych (wiersze z obiema masami).")])

        niebezpieczne = []
        for w in odpady:
            kod = w.dane.get("kod")
            try:
                if kod and czy_niebezpieczny(str(kod)) and kod not in niebezpieczne:
                    niebezpieczne.append(kod)
            except ValueError:
                continue
        if niebezpieczne:
            wyniki.append(_wynik("M5", "odpady.wykaz", "uwaga",
                                 f"Odpady niebezpieczne: {', '.join(niebezpieczne)}."))
    return wyniki + _m6(karta)
