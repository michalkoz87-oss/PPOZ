"""Wymagania rozporządzenia MSWiA z dnia 19 lutego 2020 r. (Dz. U. z 2020 r. poz. 296): § 5 ust. 3, § 7, § 8,
§ 11–13, § 17–19 – dla miejsc magazynowania z `miejsca.wykaz` i sąsiedztwa z `miejsca.sasiedztwo`.

Gdy rozstrzygnięcie zależy od nieznanej danej, reguła liczy granicę pesymistyczną (nieznane warunki
niespełnione) i optymistyczną (spełnione): mieści się w pesymistycznej → `zgodne`, nie mieści się
w optymistycznej → `przekroczenie`, pomiędzy → `brak_danych` z nazwami brakujących kolumn.
"""
import math

from . import Wiersz, Wynik, braki, fmt, liczba, przepis_2020, tak_nie, tekst, wiersze

INF = math.inf

# § 19 ust. 1: wiersze – Q strefy z odpadami ≤ 1000 / ≤ 4000 / > 4000;
# kolumny – ZL, IN, PM lub strefa z odpadami: Q ≤ 1000 / 1000 < Q ≤ 4000 / Q > 4000.
TABELA_19 = [[8, 8, 8, 15, 20], [15, 15, 15, 15, 20], [20, 20, 20, 20, 20]]
TYPY_SASIADA = ("ZL", "IN", "PM", "strefa_odpadow")


def _przedzial_q(q: float) -> int:
    return 0 if q <= 1000 else 1 if q <= 4000 else 2


def odleglosc_19(q_strefy: float, sasiad_typ: str, q_sasiada: float | None) -> int:
    """Najmniejsza odległość [m] strefy z odpadami poza budynkiem od sąsiedniego budynku lub strefy (§ 19 ust. 1)."""
    if sasiad_typ in ("ZL", "IN"):
        kolumna = TYPY_SASIADA.index(sasiad_typ)
    elif sasiad_typ in ("PM", "strefa_odpadow"):
        if q_sasiada is None:
            raise ValueError("Dla sąsiada PM lub strefy z odpadami potrzebna jest jego gęstość obciążenia ogniowego")
        kolumna = 2 + _przedzial_q(q_sasiada)
    else:
        raise ValueError(f"Nieznany rodzaj sąsiada: {sasiad_typ!r} (dozwolone: {', '.join(TYPY_SASIADA)})")
    return TABELA_19[_przedzial_q(q_strefy)][kolumna]


# --- pomocnicze -----------------------------------------------------------------------------------

def _ochrona(v) -> str | None:
    t = tekst(v)
    if t is None:
        return None
    t = t.replace(" ", "_").replace("ó", "o").replace("ł", "l").replace("ę", "e")
    return {"polstale": "polstale", "stale_samoczynne": "stale_samoczynne", "brak": "brak"}.get(t, t)


def _polozenie(v) -> str | None:
    t = tekst(v)
    return t.replace(" ", "_") if t else None


def _wynik(regula: str, paragraf: str, stan: str, opis: str, **kw) -> Wynik:
    return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja="miejsca.wykaz", stan=stan, opis=opis, **kw)


def _brak(regula: str, paragraf: str, m: Wiersz, kolumny: list[str]) -> Wynik:
    return _wynik(regula, paragraf, "brak_danych", f"{_ozn(m)}: {braki(m, kolumny)}.")


def _ozn(m: Wiersz) -> str:
    return str(m.dane.get("oznaczenie") or "?")


def _maksimum(regula, paragraf, m, nazwa, wartosc, pesym, optym, brakuje, jedn) -> Wynik:
    """Wartość nie może przekraczać limitu (pesym ≤ optym)."""
    if wartosc <= pesym:
        return _wynik(regula, paragraf, "zgodne", f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} ≤ {fmt(pesym)} {jedn}.",
                      wartosc=wartosc, limit=pesym)
    if wartosc <= optym and brakuje:
        return _wynik(regula, paragraf, "brak_danych",
                      f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} – zgodność zależy od danych ({braki(m, brakuje)}).",
                      wartosc=wartosc, limit=pesym)
    return _wynik(regula, paragraf, "przekroczenie",
                  f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} > dopuszczalne {fmt(pesym)} {jedn}.",
                  wartosc=wartosc, limit=pesym)


def _minimum(regula, paragraf, m, nazwa, wartosc, pesym, optym, brakuje, jedn, *, ostra=False) -> Wynik:
    """Wartość musi być co najmniej (ostra: większa niż) wymagana; pesym ≥ optym."""
    def spelnia(granica):
        return wartosc > granica if ostra else wartosc >= granica
    znak = ">" if ostra else "≥"
    if spelnia(pesym):
        return _wynik(regula, paragraf, "zgodne", f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} {znak} {fmt(pesym)} {jedn}.",
                      wartosc=wartosc, limit=pesym)
    if spelnia(optym) and brakuje:
        return _wynik(regula, paragraf, "brak_danych",
                      f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} – zgodność zależy od danych ({braki(m, brakuje)}).",
                      wartosc=wartosc, limit=pesym)
    return _wynik(regula, paragraf, "przekroczenie",
                  f"{_ozn(m)}: {nazwa} {fmt(wartosc)} {jedn} – wymagane {znak} {fmt(pesym)} {jedn}.",
                  wartosc=wartosc, limit=pesym)


def _warunek(m: Wiersz, kolumna: str, brakuje: list[str]) -> bool | None:
    v = tak_nie(m.dane.get(kolumna))
    if v is None:
        brakuje.append(kolumna)
    return v


# --- § 5 ust. 3 -----------------------------------------------------------------------------------

def _par5(karta: dict) -> Wynik:
    regula, paragraf = "§ 5 ust. 3", "§ 5 ust. 3 pkt 1"
    pozycja = "odpady.wykaz"
    odpady = wiersze(karta, "odpady.wykaz")
    if odpady is None:
        return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja=pozycja, stan="brak_danych",
                     opis="Brak wykazu odpadów (odpady.wykaz).")
    suma, bez_rodzaju, bez_masy = 0.0, [], []
    for w in odpady:
        postac, palne = tekst(w.dane.get("postac")), tekst(w.dane.get("palne"))
        if postac in ("ciekłe", "ciekle") or palne in ("n", "niepalne"):
            continue
        masa = liczba(w.dane.get("masa_chwilowa"))
        kod = str(w.dane.get("kod") or "?")
        if postac not in ("stałe", "stale") or palne not in ("p", "palne"):
            bez_rodzaju.append(kod)
        elif masa is None:
            bez_masy.append(kod)
        else:
            suma += masa
    if suma > 50:
        objetosc = _objetosc_odpadow(karta)
        if objetosc is not None and objetosc <= 200:
            return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja=pozycja, stan="uwaga",
                         opis=f"Łączna objętość odpadów palnych {fmt(objetosc)} m3 ≤ 200 m3 – odrębna strefa "
                              "z odpadami stałymi nie jest wymagana z § 5 ust. 1.", wartosc=objetosc, limit=200)
        return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja=pozycja, stan="zgodne",
                     opis=f"Łączna masa stałych odpadów palnych {fmt(suma)} Mg > 50 Mg – miejsce magazynowania "
                          "stanowi odrębną strefę pożarową PM (§ 5 ust. 1).", wartosc=suma, limit=50)
    if bez_rodzaju or bez_masy:
        czesci = ([f"brak postac lub palne: {', '.join(bez_rodzaju)}"] if bez_rodzaju else []) + \
            ([f"brak masa_chwilowa: {', '.join(bez_masy)}"] if bez_masy else [])
        return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja=pozycja, stan="brak_danych",
                     opis=f"Nie da się ustalić łącznej masy stałych odpadów palnych ({'; '.join(czesci)}).",
                     wartosc=suma, limit=50)
    return Wynik(regula=regula, przepis=przepis_2020(paragraf), pozycja=pozycja, stan="uwaga",
                 opis=f"Łączna masa stałych odpadów palnych {fmt(suma)} Mg ≤ 50 Mg – odrębna strefa z odpadami "
                      "stałymi nie jest wymagana z § 5 ust. 1.", wartosc=suma, limit=50)


def _objetosc_odpadow(karta: dict) -> float | None:
    miejsca = wiersze(karta, "miejsca.wykaz")
    if not miejsca:
        return None
    objetosci = [liczba(m.dane.get("objetosc_odpadow")) for m in miejsca]
    return None if any(o is None for o in objetosci) else sum(objetosci)


# --- miejsca w budynku ----------------------------------------------------------------------------

def _par7(m: Wiersz) -> Wynik:
    regula = "§ 7"
    masa, obj = liczba(m.dane.get("masa_odpadow")), liczba(m.dane.get("objetosc_odpadow"))
    if (masa is not None and masa > 50) or (obj is not None and obj > 200):
        kondygnacja = liczba(m.dane.get("kondygnacja"))
        if kondygnacja is None:
            return _brak(regula, regula, m, ["kondygnacja"])
        if kondygnacja == 1:
            return _wynik(regula, regula, "zgodne", f"{_ozn(m)}: ponad 50 Mg lub 200 m3 odpadów – na pierwszej "
                          "kondygnacji nadziemnej.", wartosc=masa, limit=50)
        return _wynik(regula, regula, "przekroczenie",
                      f"{_ozn(m)}: ponad 50 Mg lub 200 m3 odpadów palnych na kondygnacji {fmt(kondygnacja)} – strefa "
                      "z odpadami stałymi musi być na pierwszej kondygnacji nadziemnej.", wartosc=masa, limit=50)
    if masa is None or obj is None:
        return _brak(regula, regula, m, [k for k, v in (("masa_odpadow", masa), ("objetosc_odpadow", obj)) if v is None])
    return _wynik(regula, regula, "zgodne", f"{_ozn(m)}: {fmt(masa)} Mg i {fmt(obj)} m3 – w granicach 50 Mg i 200 m3.",
                  wartosc=masa, limit=50)


def _par18(m: Wiersz) -> Wynik:
    regula = "§ 18"
    h, d = liczba(m.dane.get("wysokosc_skladowania")), liczba(m.dane.get("odleglosc_od_przekrycia"))
    if h is None or d is None:
        return _brak(regula, "§ 18 ust. 1", m, [k for k, v in (("wysokosc_skladowania", h),
                                                              ("odleglosc_od_przekrycia", d)) if v is None])
    wymagana = 1.0 if h <= 3 else 1.5 if h <= 6 else 2.0
    return _minimum(regula, "§ 18 ust. 1", m, f"odległość od przekrycia (wysokość składowania {fmt(h)} m)", d,
                    wymagana, wymagana, [], "m", ostra=True)


# --- miejsca poza budynkiem -----------------------------------------------------------------------

def _par8(m: Wiersz) -> Wynik:
    regula = "§ 8"
    pow_ = liczba(m.dane.get("powierzchnia"))
    if pow_ is None:
        return _brak(regula, regula, m, ["powierzchnia"])
    brakuje: list[str] = []
    tworzywa = _warunek(m, "grupa_tworzywa", brakuje)
    baza_p = 4000 if tworzywa is False else 2000
    baza_o = 2000 if tworzywa is True else 4000
    pesym, optym = [baza_p], [baza_o]

    droga = _warunek(m, "droga_pozarowa_dwustronna", brakuje)
    szer = liczba(m.dane.get("szerokosc_strefy"))
    if droga is not False:
        if szer is None:
            brakuje.append("szerokosc_strefy")
        if droga is True and szer is not None and szer <= 45:
            pesym.append(baza_p + 1000)
        if szer is None or szer <= 45:
            optym.append(baza_o + 1000)

    ochrona = _ochrona(m.dane.get("ochrona"))
    if ochrona is None:
        brakuje.append("ochrona")
        optym.append(baza_o * 2)
    elif ochrona == "polstale":
        # § 8 ust. 2 pkt 2: +50 % tylko „jeżeli zostanie zapewniona woda … zgodnie z § 41 ust. 1 i 3”
        woda = _warunek(m, "woda_par41", brakuje)
        if woda is True:
            pesym.append(baza_p * 1.5)
        if woda is not False:
            optym.append(baza_o * 1.5)
    elif ochrona == "stale_samoczynne":
        pesym.append(baza_p * 2)
        optym.append(baza_o * 2)
    return _maksimum(regula, "§ 8", m, "powierzchnia strefy", pow_, max(pesym), max(optym), brakuje, "m2")


def _droga_par11(m: Wiersz, brakuje: list[str]) -> bool | None:
    """§ 11 ust. 2 pkt 1 lit. a: droga wzdłuż miejsca załadunku, a przy rozpiętości sekcji w głąb > 10 m
    także wzdłuż boku przeciwległego."""
    zaladunek = _warunek(m, "droga_wzdluz_zaladunku", brakuje)
    if zaladunek is not True:
        return zaladunek
    r = liczba(m.dane.get("rozpietosc_sekcji"))
    if r is None:
        brakuje.append("rozpietosc_sekcji")
        return None
    if r <= 10:
        return True
    return _warunek(m, "droga_przeciwlegly_bok", brakuje)


def _par11(m: Wiersz) -> Wynik:
    regula = "§ 11"
    pow_ = liczba(m.dane.get("sekcja_max_powierzchnia"))
    if pow_ is None:
        return _brak(regula, regula, m, ["sekcja_max_powierzchnia"])
    brakuje: list[str] = []
    droga = _droga_par11(m, brakuje)
    q = liczba(m.dane.get("q"))
    if q is None:
        brakuje.append("q")
    ochrona = _ochrona(m.dane.get("ochrona"))
    if ochrona is None:
        brakuje.append("ochrona")
    # lit. c: urządzenie półstałe i woda wg § 41 ust. 1 i 3
    polstale = _warunek(m, "woda_par41", brakuje) if ochrona == "polstale" else (None if ochrona is None else False)
    pol_p = droga is True or (q is not None and q <= 500) or polstale is True
    pol_o = droga is not False or q is None or q <= 500 or polstale is not False
    pesym = 800 if ochrona == "stale_samoczynne" else 600 if pol_p else 400
    optym = 800 if ochrona in (None, "stale_samoczynne") else 600 if pol_o else 400
    return _maksimum(regula, "§ 11", m, "powierzchnia sekcji magazynowej", pow_, pesym, optym, brakuje, "m2")


def _par12(m: Wiersz) -> Wynik:
    regula = "§ 12"
    r = liczba(m.dane.get("rozpietosc_sekcji"))
    if r is None:
        return _brak(regula, regula, m, ["rozpietosc_sekcji"])
    brakuje: list[str] = []
    dostep = _warunek(m, "dostep_z_dwoch_bokow", brakuje)
    return _maksimum(regula, "§ 12", m, "rozpiętość sekcji", r, 20 if dostep is True else 10,
                     10 if dostep is False else 20, brakuje, "m")


def _par13(m: Wiersz) -> Wynik:
    regula = "§ 13"
    oddzielenie = tekst(m.dane.get("oddzielenie"))
    if oddzielenie is None:
        return _brak(regula, "§ 13 ust. 1", m, ["oddzielenie"])
    if oddzielenie in ("sciana", "ściana"):
        return _wynik(regula, "§ 13 ust. 1", "zgodne", f"{_ozn(m)}: sekcje oddzielone ścianami separacyjnymi.")
    s = liczba(m.dane.get("szerokosc_pasa"))
    if s is None:
        return _brak(regula, "§ 13 ust. 1", m, ["szerokosc_pasa"])
    brakuje: list[str] = []
    kontenery = _warunek(m, "kontenery_stalowe", brakuje)
    return _minimum(regula, "§ 13 ust. 1", m, "szerokość pasa wolnego terenu", s, 2 if kontenery is True else 5,
                    5 if kontenery is False else 2, brakuje, "m")


def _par17(m: Wiersz) -> Wynik:
    regula = "§ 17"
    h = liczba(m.dane.get("wysokosc_skladowania"))
    ochrona = _ochrona(m.dane.get("ochrona"))
    if ochrona == "stale_samoczynne":
        return _wynik(regula, "§ 17 ust. 3", "uwaga", f"{_ozn(m)}: strefa chroniona stałymi samoczynnymi urządzeniami "
                      "gaśniczymi – wysokość ustalana indywidualnie, § 17 ust. 3.", wartosc=h)
    if h is None:
        return _brak(regula, "§ 17", m, ["wysokosc_skladowania"])
    brakuje: list[str] = []
    sposob = tekst(m.dane.get("sposob"))
    if sposob is None:
        brakuje.append("sposob")
    tworzywa = _warunek(m, "grupa_tworzywa", brakuje)
    stabilne = _warunek(m, "stabilne_skupisko", brakuje)
    niski_p = sposob in ("stosy", None) or tworzywa in (True, None)       # pesymistycznie: limit 4 m
    niski_o = sposob == "stosy" or tworzywa is True                         # optymistycznie
    pesym = 6 if (stabilne is True or not niski_p) else 4
    optym = 6 if (stabilne is not False or not niski_o) else 4
    if ochrona is None:
        brakuje.append("ochrona")
        optym = INF
    return _maksimum(regula, "§ 17", m, "wysokość składowania", h, pesym, optym, brakuje, "m")


def _par19_4(m: Wiersz) -> Wynik:
    regula = "§ 19 ust. 4"
    sciana = tak_nie(m.dane.get("sciana_od_granicy"))
    if sciana is True:
        return _wynik(regula, "§ 19 ust. 5", "zgodne",
                      f"{_ozn(m)}: od strony granicy ściana oddzielenia przeciwpożarowego – odległość nie jest wymagana.")
    d = liczba(m.dane.get("odleglosc_granica"))
    if d is None:
        return _brak(regula, "§ 19 ust. 4 pkt 1", m, ["odleglosc_granica"] + (["sciana_od_granicy"] if sciana is None else []))
    return _minimum(regula, "§ 19 ust. 4 pkt 1", m, "odległość od granicy działki", d, 4, 0 if sciana is None else 4,
                    ["sciana_od_granicy"] if sciana is None else [], "m")


def _par19_6(m: Wiersz) -> Wynik:
    regula = "§ 19 ust. 6"
    d = liczba(m.dane.get("odleglosc_las"))
    if d is None:
        return _brak(regula, regula, m, ["odleglosc_las"])
    return _minimum(regula, regula, m, "odległość od lasu", d, 20, 20, [], "m")


def _par19_1(karta: dict, miejsca: list[Wiersz]) -> list[Wynik]:
    regula = "§ 19 ust. 1"
    sasiedztwo = wiersze(karta, "miejsca.sasiedztwo") or []
    po_oznaczeniu = {str(m.dane.get("oznaczenie")): m for m in miejsca}
    wyniki = []
    for s in sasiedztwo:
        ozn, obiekt = str(s.dane.get("miejsce")), s.dane.get("obiekt")
        opis = f"{ozn} – {obiekt}"
        m = po_oznaczeniu.get(ozn)
        if m is None:
            wyniki.append(_wynik(regula, regula, "brak_danych", f"{opis}: miejsca {ozn} nie ma w wykazie miejsc."))
            continue
        polozenie = _polozenie(m.dane.get("polozenie"))
        if polozenie == "budynek":
            continue
        brakuje = [k for k, v in (("polozenie miejsca", polozenie), ("q miejsca", liczba(m.dane.get("q"))),
                                  ("odleglosc", liczba(s.dane.get("odleglosc"))), ("typ", s.dane.get("typ")))
                   if v is None]
        typ = s.dane.get("typ")
        if typ in ("PM", "strefa_odpadow") and liczba(s.dane.get("q")) is None:
            brakuje.append("q sąsiada")
        if brakuje:
            wyniki.append(_wynik(regula, regula, "brak_danych", f"{opis}: brak: {', '.join(brakuje)}."))
            continue
        try:
            wymagana = odleglosc_19(liczba(m.dane["q"]), typ, liczba(s.dane.get("q")))
        except ValueError as e:
            wyniki.append(_wynik(regula, regula, "brak_danych", f"{opis}: {e}."))
            continue
        d = liczba(s.dane["odleglosc"])
        stan = "zgodne" if d >= wymagana else "przekroczenie"
        wyniki.append(_wynik(regula, regula, stan, f"{opis}: odległość {fmt(d)} m, wymagana ≥ {wymagana} m.",
                             wartosc=d, limit=wymagana))
    return wyniki


# --- całość ---------------------------------------------------------------------------------------

def _miejsca_tylko_niepalne(karta: dict) -> set[str]:
    palnosc: dict[str, set] = {}
    for w in wiersze(karta, "odpady.wykaz") or []:
        palnosc.setdefault(str(w.dane.get("miejsce")), set()).add(tekst(w.dane.get("palne")))
    return {m for m, p in palnosc.items() if p and p <= {"n", "niepalne"}}


def kontrole(karta: dict, *, teraz: str) -> list[Wynik]:
    wyniki = [_par5(karta)]
    miejsca = wiersze(karta, "miejsca.wykaz")
    if miejsca is None:
        wyniki.append(_wynik("§ 7–19", "§ 7–19", "brak_danych", "Brak wykazu miejsc magazynowania (miejsca.wykaz)."))
        return wyniki
    niepalne = _miejsca_tylko_niepalne(karta)
    do_sasiedztwa = []
    for m in miejsca:
        if _ozn(m) in niepalne:
            wyniki.append(_wynik("§ 7–19", "§ 7–19", "uwaga", f"{_ozn(m)}: według wykazu tylko odpady niepalne – "
                                 "wymagań dla odpadów palnych nie sprawdzano."))
            continue
        polozenie = _polozenie(m.dane.get("polozenie"))
        if polozenie == "budynek":
            wyniki += [_par7(m), _par18(m)]
        elif polozenie == "poza_budynkiem":
            wyniki += [_par8(m), _par11(m), _par12(m), _par13(m), _par17(m), _par19_4(m), _par19_6(m)]
        else:
            wyniki.append(_brak("§ 7–19", "§ 7–19", m, ["polozenie"]))
        do_sasiedztwa.append(m)
    wyniki += _par19_1(karta, do_sasiedztwa)
    return wyniki
