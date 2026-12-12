import re

from conftest import TERAZ, odczyt_wniosku
from zlecenia import karta as K
from zlecenia.email import oznacz_wyslany, zapisz_szkic, zloz_email
from zlecenia.kontrole import Wynik, uruchom_kontrole
from zlecenia.odczyt import dodaj_dokument, zastosuj_odczyt


def _email(karta, kontrole=None, **kw):
    if kontrole is None:
        kontrole = uruchom_kontrole(karta, teraz=TERAZ)
    kw.setdefault("zalacznik_excel", None)
    return zloz_email(karta, kontrole, teraz=TERAZ, **kw)


def _pozycje(email):
    return [p["pozycja"] for p in email["punkty"]]


def test_pierwszy_email_operatu(karta_operat_po_wniosku):
    e = _email(karta_operat_po_wniosku, zalacznik_excel="tabela v1.xlsx")
    assert e["temat"] == "Operat przeciwpożarowy – Zakład Przykładowy sp. z o.o. – prośba o dane"
    assert e["tekst"].startswith("Dzień dobry,\n\nw związku z przygotowaniem operatu przeciwpożarowego "
                                 "(Zakład Przykładowy sp. z o.o., ul. Testowa 1, 00-000 Przykładowo) uprzejmie proszę "
                                 "o przekazanie poniższych informacji i dokumentów.")
    ids = _pozycje(e)
    assert "odpady.wykaz" not in ids and "odpady.masa_laczna_chwilowa" not in ids
    assert "operat.rodzaj_zezwolenia" not in ids
    assert "budynki.rzuty" in ids and "ciekle.rozlewisko" in ids
    assert not any(i.startswith(("wizja.", "uzytkownik.", "miejsca.sasiedztwo")) for i in ids)
    assert "Brakujące informacje i dokumenty" in e["tekst"]
    assert "Rzut każdej kondygnacji budynków" in e["tekst"]
    assert e["zalaczniki"] == ["tabela v1.xlsx"]
    assert e["tekst"].rstrip().endswith("Dokumenty można przesłać w odpowiedzi na tę wiadomość. Dane do tabel proszę "
                                        "wpisać w załączonym pliku Excel – można dodawać wiersze.\n\nZ poważaniem")


def test_numeracja_ciagla_i_rodzaje(karta_operat_po_wniosku):
    e = _email(karta_operat_po_wniosku)
    assert [p["nr"] for p in e["punkty"]] == list(range(1, len(e["punkty"]) + 1))
    assert {p["rodzaj"] for p in e["punkty"]} <= {"brak", "niespojnosc", "potwierdzenie", "jakosc"}
    numery = [int(n) for n in re.findall(r"^(\d+)\. ", e["tekst"], flags=re.M)]
    assert numery == [p["nr"] for p in e["punkty"]]


def test_link_i_termin(karta_operat_po_wniosku):
    karta_operat_po_wniosku["metryka"]["link_przesylania"] = "https://www.dropbox.com/request/abc"
    e = _email(karta_operat_po_wniosku, termin="18.12.2026")
    assert "Uprzejmie proszę o przesłanie materiałów do 18.12.2026.\n\nDokumenty można przesłać w odpowiedzi na tę " \
           "wiadomość albo przez link: https://www.dropbox.com/request/abc.\n\nZ poważaniem" in e["tekst"]
    assert "załączonym pliku Excel" not in e["tekst"]


def test_niespojnosc_mas_w_emailu(karta_operat):
    odczyt = odczyt_wniosku()
    odczyt["wartosci"].append({"pozycja": "odpady.masa_max_z_wymiarow", "wartosc": "10", "jednostka": "Mg",
                               "strona": 1, "pewnosc": "wysoka", "cytat": "10 Mg"})
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    e = _email(karta_operat)
    tekst = e["tekst"]
    sekcja = tekst[tekst.index("Niespójności w przekazanych danych"):]
    assert "13 Mg" in sekcja and "10 Mg" in sekcja
    assert any(p["rodzaj"] == "niespojnosc" and p["pozycja"].startswith("kontrola:M3") for p in e["punkty"])
    assert tekst.index("Brakujące informacje i dokumenty") < tekst.index("Niespójności w przekazanych danych")


def test_roznica_sumy_mas_tylko_dla_autora(karta_operat):
    odczyt = odczyt_wniosku()
    odczyt["wartosci"][0]["wartosc"] = "12"
    zastosuj_odczyt(karta_operat, odczyt, teraz=TERAZ)
    e = _email(karta_operat)
    assert "7 + 2 + 4" not in e["tekst"] and "Niespójności w przekazanych danych" not in e["tekst"]
    assert not any(p["pozycja"].startswith("kontrola:M1") for p in e["punkty"])


def test_sprzecznosc_dwoch_dokumentow(karta_operat, katalog_zlecenia):
    zastosuj_odczyt(karta_operat, odczyt_wniosku(), teraz=TERAZ)
    plik = katalog_zlecenia.parent / "zrodla" / "wykaz.pdf"
    plik.write_bytes(b"wykaz")
    d02 = dodaj_dokument(karta_operat, katalog_zlecenia, plik, skad="test", data_otrzymania="2026-12-10")
    zastosuj_odczyt(karta_operat, {
        "dokument": d02, "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None, "data_dokumentu": None, "uwagi_jakosci": [],
        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": 15, "jednostka": "Mg", "strona": 1,
                      "pewnosc": "wysoka"}],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "nazwa": "Opakowania z papieru i tektury", "postac": "stałe",
                              "palne": "P", "masa_chwilowa": 8, "masa_roczna": 2000, "miejsce": "MM1"}}]},
        teraz=TERAZ)
    e = _email(karta_operat)
    tekst = e["tekst"]
    assert re.search(r"13 Mg wg wniosek\.pdf.*15 Mg wg wykaz\.pdf", tekst)
    assert re.search(r"15 01 01.*7 \(wniosek\.pdf\).*8 \(wykaz\.pdf\)", tekst)
    assert {"odpady.masa_laczna_chwilowa", "odpady.wykaz#15 01 01|MM1"} <= set(_pozycje(e))


def test_przekroczenie_nie_trafia_do_emaila(karta_operat_po_wniosku):
    wynik = Wynik(regula="§ 12", przepis="§ 12 rozp.", pozycja="miejsca.wykaz", stan="przekroczenie",
                  opis="MM1: rozpiętość sekcji 12 m > dopuszczalne 10 m.", wartosc=12, limit=10)
    e = _email(karta_operat_po_wniosku, kontrole=[wynik])
    assert "rozpiętość sekcji" not in e["tekst"] and "rozpiętość sekcji" not in e["html"]


def test_uwaga_dla_kontrahenta_w_uwagach(karta_operat_po_wniosku):
    wynik = Wynik(regula="W2", przepis="kontrola spójności", pozycja="ozw.karty_charakterystyki", stan="uwaga",
                  opis="D05 kch.pdf: karta charakterystyki z 10.01.2020 – starsza niż 5 lat; proszę o aktualne wydanie.",
                  dla_kontrahenta=True)
    e = _email(karta_operat_po_wniosku, kontrole=[wynik])
    tekst = e["tekst"]
    assert tekst.index("Uwagi do przesłanych dokumentów") < tekst.index("starsza niż 5 lat")
    assert "Brak podpisu i daty na stronie tytułowej wniosku." in tekst


def _wyslij_pierwszy(karta):
    e = _email(karta)
    id = zapisz_szkic(karta, e, draft_id="r123", watek="t456", teraz=TERAZ)
    return id, e


def test_zapisz_szkic_i_wyslany(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    id, e = _wyslij_pierwszy(k)
    assert id == "E01"
    wpis = k["korespondencja"][0]
    assert (wpis["stan"], wpis["draft_id"], wpis["watek"], wpis["temat"]) == ("szkic", "r123", "t456", e["temat"])
    assert k["metryka"]["watek_gmail"] == "t456"
    K.waliduj(k)
    oznacz_wyslany(k, "E01", data="2026-12-09")
    assert (wpis["stan"], wpis["data_wyslania"]) == ("wyslany", "2026-12-09")
    assert zapisz_szkic(k, e, draft_id="r124", watek="t456", teraz=TERAZ) == "E02"
    K.waliduj(k)


def test_przypomnienie(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-09")
    e = _email(k)
    rzuty = next(p for p in e["punkty"] if p["pozycja"] == "budynki.rzuty")
    assert rzuty["przypomnienie"] is True
    assert re.search(r"^\d+\. Rzut każdej kondygnacji.*\(przypomnienie\)$", e["tekst"], flags=re.M)


def test_szkic_nie_liczy_sie_jako_wyslany(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    e = _email(k)
    assert not any(p["przypomnienie"] for p in e["punkty"])
    assert "(przypomnienie)" not in e["tekst"]
    assert e["tekst"].startswith("Dzień dobry,\n\nw związku z przygotowaniem")


def test_kolejny_email_dziekuje_za_dokumenty(karta_operat_po_wniosku, katalog_zlecenia):
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-10")
    plik = katalog_zlecenia.parent / "zrodla" / "Rzut parteru.pdf"
    plik.write_bytes(b"rzut")
    dodaj_dokument(k, katalog_zlecenia, plik, skad="e-mail", data_otrzymania="2026-12-11", rodzaj="rzut")
    e = _email(k)
    assert e["tekst"].startswith("Dzień dobry,\n\ndziękuję za przesłane materiały: Rzut parteru.pdf. Do przygotowania "
                                 "opracowania potrzebne są jeszcze:")
    assert "wniosek.pdf" not in e["tekst"].split("\n\n")[1]


def test_kolejny_email_bez_nowych_dokumentow(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-10")
    e = _email(k)
    assert e["tekst"].startswith("Dzień dobry,\n\nuprzejmie przypominam, że do przygotowania opracowania potrzebne są "
                                 "jeszcze:")


def test_aktualizacja_wstep_i_zmiany(karta_operat_aktualizacja):
    e = _email(karta_operat_aktualizacja, zalacznik_excel="tabela.xlsx")
    assert e["temat"] == "Aktualizacja – Operat przeciwpożarowy – Zakład Przykładowy sp. z o.o. – prośba o dane"
    assert e["tekst"].startswith("Dzień dobry,\n\nw związku z aktualizacją operatu przeciwpożarowego z 10.05.2023 r. "
                                 "(Zakład Przykładowy sp. z o.o.) uprzejmie proszę o informację, co zmieniło się od "
                                 "tego czasu, oraz o potwierdzenie lub poprawienie danych w załączonej tabeli.")
    assert "aktualizacja.zmiany" in _pozycje(e)
    potwierdzenia = [p for p in e["punkty"] if p["rodzaj"] == "potwierdzenie"]
    assert {p["pozycja"] for p in potwierdzenia} >= {"odpady.wykaz", "odpady.masa_laczna_chwilowa"}
    assert "Do potwierdzenia" in e["tekst"]


def test_warunkowe_jezeli(karta_operat):
    e = _email(karta_operat)
    assert re.search(r"^\d+\. Jeżeli w zakładzie są magazynowane odpady ciekłe palne – w czym i gdzie są "
                     r"magazynowane odpady ciekłe", e["tekst"], flags=re.M)
    assert "Jeżeli w zakładzie są magazynowane odpady ciekłe palne – w czym" in e["html"]


def test_bez_warunku_gdy_dotyczy(karta_operat_po_wniosku):
    e = _email(karta_operat_po_wniosku)
    assert "Jeżeli w zakładzie są magazynowane odpady ciekłe palne" not in e["tekst"]
    assert "W czym i gdzie są magazynowane odpady ciekłe" in e["tekst"]


def test_html_i_tekst_te_same_punkty(karta_operat_po_wniosku):
    e = _email(karta_operat_po_wniosku)
    li = re.findall(r"<li[^>]*>(.*?)</li>", e["html"], flags=re.S)
    assert len(li) == len(e["punkty"])
    starty = [int(s) for s in re.findall(r'<ol start="(\d+)"', e["html"])]
    assert starty[0] == 1
    assert "<script" not in e["html"]


def test_html_escapuje(karta_operat_po_wniosku):
    karta_operat_po_wniosku["metryka"]["zaklad"] = "Firma <b>X</b> & S-ka"
    e = _email(karta_operat_po_wniosku)
    assert "Firma &lt;b&gt;X&lt;/b&gt; &amp; S-ka" in e["html"]
    assert "Firma <b>X</b> & S-ka" in e["tekst"]


def test_sprzeczny_wiersz_tylko_rozne_kolumny(karta_operat_po_wniosku, katalog_zlecenia):
    plik = katalog_zlecenia.parent / "zrodla" / "wykaz.pdf"
    plik.write_bytes(b"wykaz")
    d02 = dodaj_dokument(karta_operat_po_wniosku, katalog_zlecenia, plik, skad="test", data_otrzymania="2026-12-10")
    zastosuj_odczyt(karta_operat_po_wniosku, {
        "dokument": d02, "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None, "data_dokumentu": None,
        "uwagi_jakosci": [], "wartosci": [],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 8}}]}, teraz=TERAZ)
    linia = next(l for l in _email(karta_operat_po_wniosku)["tekst"].splitlines() if "15 01 01 / MM1:" in l)
    assert "Masa magazynowana w tym samym czasie (Mg): 7 (wniosek.pdf), 8 (wykaz.pdf)" in linia
    assert "Nazwa odpadu" not in linia and "brak" not in linia


def test_wiersz_nie_dotyczy_i_klucz_bez_miejsca(karta_operat_po_wniosku, katalog_zlecenia):
    k = karta_operat_po_wniosku
    plik = katalog_zlecenia.parent / "zrodla" / "wykaz.pdf"
    plik.write_bytes(b"wykaz")
    d02 = dodaj_dokument(k, katalog_zlecenia, plik, skad="test", data_otrzymania="2026-12-10")
    zastosuj_odczyt(k, {
        "dokument": d02, "rodzaj": "wykaz_odpadow", "nazwa_zakladu": None, "data_dokumentu": None,
        "uwagi_jakosci": [], "wartosci": [],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": 8}},
                    {"pozycja": "odpady.wykaz", "strona": 1, "pewnosc": "niska",
                     "dane": {"kod": "17 01 01", "miejsce": None, "masa_chwilowa": 1}}]}, teraz=TERAZ)
    K.nie_dotyczy_wiersza(k, "odpady.wykaz", ["15 01 01", "MM1"], uzasadnienie="nieprzyjmowany", teraz=TERAZ)
    tekst = _email(k)["tekst"]
    assert "15 01 01 / MM1" not in tekst
    assert "17 01 01" in tekst and "17 01 01 / –" not in tekst and "None" not in tekst


def test_nie_prosi_o_otrzymany_wniosek(karta_operat_po_wniosku):
    e = _email(karta_operat_po_wniosku)
    assert "operat.wniosek" not in _pozycje(e)
    assert "Wniosek o wydanie (zmianę) zezwolenia" not in e["tekst"]


# --- aktualizacja: zmiana względem poprzedniego opracowania to nie niespójność (I7) ----------------

def _odpowiedz_kontrahenta(karta, katalog, *, masa=12, masa_wiersza=9, rodzaj="odpowiedz_email", nazwa="odp.txt"):
    from conftest import zarejestruj
    d = zarejestruj(karta, katalog, nazwa, rodzaj=rodzaj)
    zastosuj_odczyt(karta, {
        "dokument": d, "rodzaj": rodzaj, "nazwa_zakladu": None, "data_dokumentu": None, "uwagi_jakosci": [],
        "wartosci": [{"pozycja": "odpady.masa_laczna_chwilowa", "wartosc": masa, "jednostka": "Mg",
                      "strona": None, "pewnosc": "wysoka"}],
        "wiersze": [{"pozycja": "odpady.wykaz", "strona": None, "pewnosc": "wysoka",
                     "dane": {"kod": "15 01 01", "miejsce": "MM1", "masa_chwilowa": masa_wiersza}}]}, teraz=TERAZ)
    return d


def test_aktualizacja_zmiana_kontrahenta_bez_pytania(karta_operat_aktualizacja, katalog_zlecenia):
    _odpowiedz_kontrahenta(karta_operat_aktualizacja, katalog_zlecenia)
    assert karta_operat_aktualizacja["pozycje"]["odpady.masa_laczna_chwilowa"]["stan"] == "sprzeczne"
    e = _email(karta_operat_aktualizacja)
    assert not [p for p in e["punkty"] if p["rodzaj"] == "niespojnosc"]


def test_aktualizacja_rozne_obecne_wartosci_to_niespojnosc(karta_operat_aktualizacja, katalog_zlecenia):
    _odpowiedz_kontrahenta(karta_operat_aktualizacja, katalog_zlecenia)
    _odpowiedz_kontrahenta(karta_operat_aktualizacja, katalog_zlecenia, masa=14, masa_wiersza=8,
                           rodzaj="wykaz_odpadow", nazwa="wykaz.pdf")
    e = _email(karta_operat_aktualizacja)
    (masa,) = [p for p in e["punkty"] if p["pozycja"] == "odpady.masa_laczna_chwilowa"]
    assert masa["rodzaj"] == "niespojnosc"
    linia = next(l for l in e["tekst"].splitlines() if "12 Mg wg" in l)
    assert "14 Mg wg" in linia and "9 Mg" not in linia
    assert any(p["rodzaj"] == "niespojnosc" and p["pozycja"].startswith("odpady.wykaz#") for p in e["punkty"])


# --- brakujące kolumny w otrzymanych wierszach (I11) ----------------------------------------------

def test_brakujace_kolumny_wierszy(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "17 01 01", "miejsce": None, "nazwa": "Gruz", "postac": "stałe",
                                       "palne": "N", "masa_chwilowa": 1, "masa_roczna": 10, "sposob": "luzem",
                                       "samonagrzewanie": False},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    e = _email(k)
    assert "odpady.wykaz#kolumny" in _pozycje(e)
    linie = [l for l in e["tekst"].splitlines() if "brakujące dane" in l]
    assert len(linie) == 1
    assert "Sposób magazynowania – dla: 15 01 01 / MM1, 15 01 02 / MM1, 13 02 05* / MM2" in linie[0]
    assert "Miejsce magazynowania (oznaczenie) – dla: 17 01 01;" in linie[0]


def test_bez_brakujacych_kolumn_bez_punktu(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    for w in k["pozycje"]["odpady.wykaz"]["wiersze"]:
        w["dane"].update(sposob="luzem", samonagrzewanie=False)
    assert "odpady.wykaz#kolumny" not in _pozycje(_email(k))


def test_nie_pyta_o_palnosc_ani_samonagrzewanie(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    for w in k["pozycje"]["odpady.wykaz"]["wiersze"]:
        w["dane"].update(sposob="luzem", palne=None, samonagrzewanie=None)
    e = _email(k)
    assert "odpady.wykaz#kolumny" not in _pozycje(e)
    assert "palny" not in e["tekst"].lower() and "samonagrzew" not in e["tekst"].split("Jeżeli")[0]


def test_wiersz_niejednoznaczny_tylko_dla_uzytkownika(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": "MM2", "nazwa": "Tworzywa", "masa_chwilowa": 1},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 02", "miejsce": None, "masa_chwilowa": 3},
                   klucz=["kod", "miejsce"], zrodlo="K", dokument="D01", strona=3, teraz=TERAZ)
    wiersz = K.znajdz_wiersz(k["pozycje"]["odpady.wykaz"], ["15 01 02", None])
    assert wiersz["niejednoznaczny"] is True
    e = _email(k)
    assert "15 01 02 / –" not in e["tekst"]
    assert not [p for p in e["punkty"] if p["rodzaj"] == "potwierdzenie" and p["pozycja"] == "odpady.wykaz"]


def test_wiersz_bez_miejsca_w_emailu_bez_kreski(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "17 01 01", "miejsce": None, "nazwa": "Gruz", "postac": "stałe",
                                       "masa_chwilowa": 1, "masa_roczna": 10, "sposob": "luzem"},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    linia = next(l for l in _email(k)["tekst"].splitlines() if "brakujące dane" in l)
    assert "Miejsce magazynowania (oznaczenie) – dla: 17 01 01" in linia and "17 01 01 / –" not in linia


def test_brakujaca_kolumna_wszystkich_wierszy_skrocona(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    linia = next(l for l in _email(k)["tekst"].splitlines() if "brakujące dane" in l)
    assert "Sposób magazynowania – dla wszystkich wierszy" in linia
    assert "15 01 01 / MM1" not in linia


def test_wiersze_z_miejscem_spoza_wykazu_bez_pytan_o_kolumny(karta_operat_po_wniosku):
    from conftest import dodaj_miejsce
    k = karta_operat_po_wniosku
    for oznaczenie in ("MM1", "MM2"):
        dodaj_miejsce(k, oznaczenie, polozenie="budynek")
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "16 02 14", "miejsce": "Budynek", "masa_chwilowa": 1},
                   klucz=["kod", "miejsce"], zrodlo="P", dokument="D01", strona=2, teraz=TERAZ)
    e = _email(k)
    linia = next(l for l in e["tekst"].splitlines() if "Wykaz odpadów – brakujące dane" in l)
    assert "16 02 14" not in linia
    assert any(p["pozycja"].startswith("kontrola:M6") for p in e["punkty"])


def test_teksty_warunkowe_bez_powtorzen():
    from zlecenia.wymagania import wczytaj_wymagania
    w = {x["id"]: x for x in wczytaj_wymagania("operat")}
    for id in ("urzadzenia.oddymianie", "urzadzenia.hydranty_wewnetrzne", "instalacje.wylacznik_pradu",
               "instalacje.elektryczna", "instalacje.odgromowa"):
        assert "budynk" not in w[id]["opis_dla_kontrahenta"], id


def test_wstep_bez_mianownika_nazwy(karta_operat_po_wniosku):
    tekst = _email(karta_operat_po_wniosku)["tekst"]
    assert "dla Zakład" not in tekst
    assert "operatu przeciwpożarowego (Zakład Przykładowy sp. z o.o., ul. Testowa 1, 00-000 Przykładowo) " in tekst


def _dokument_z_data(k, katalog, nazwa, data, rodzaj):
    plik = katalog.parent / "zrodla" / nazwa
    plik.parent.mkdir(exist_ok=True)
    plik.write_bytes(nazwa.encode())
    return dodaj_dokument(k, katalog, plik, skad="e-mail", data_otrzymania=data, rodzaj=rodzaj)


def test_podziekowanie_nazywa_odpowiedzi_data_i_liczy_dzien_wyslania(karta_operat_po_wniosku, katalog_zlecenia):
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-10")
    _dokument_z_data(k, katalog_zlecenia, "odpowiedz-2026-12-10.txt", "2026-12-10", "odpowiedz_email")
    _dokument_z_data(k, katalog_zlecenia, "Rzut parteru.pdf", "2026-12-11", "rzut")
    _dokument_z_data(k, katalog_zlecenia, "odpowiedz-2026-12-11.txt", "2026-12-11", "odpowiedz_email")
    tekst = _email(k)["tekst"]
    assert tekst.startswith("Dzień dobry,\n\ndziękuję za odpowiedzi z 10.12.2026 i 11.12.2026 oraz przesłane "
                            "materiały: Rzut parteru.pdf. Do przygotowania opracowania potrzebne są jeszcze:")
    assert "odpowiedz-2026" not in tekst


def test_dokument_sprzed_szkicu_nie_jest_nowy(karta_operat_po_wniosku, katalog_zlecenia):
    k = karta_operat_po_wniosku
    _dokument_z_data(k, katalog_zlecenia, "Rzut parteru.pdf", "2026-12-10", "rzut")
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-10")
    assert _email(k)["tekst"].startswith("Dzień dobry,\n\nuprzejmie przypominam")


def test_uwaga_do_dokumentu_wraca_w_przypomnieniu(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    _, e = _wyslij_pierwszy(k)
    assert "Brak podpisu i daty" in e["tekst"]
    oznacz_wyslany(k, "E01", data="2026-12-10")
    assert re.search(r"^\d+\. wniosek\.pdf: Brak podpisu i daty.*\(przypomnienie\)$", _email(k)["tekst"], flags=re.M)


def test_zamknieta_uwaga_nie_wraca(karta_operat_po_wniosku):
    from zlecenia.odczyt import zamknij_uwage
    k = karta_operat_po_wniosku
    _wyslij_pierwszy(k)
    oznacz_wyslany(k, "E01", data="2026-12-10")
    zamknij_uwage(k, "D01", 1, uzasadnienie="przesłano podpisany wniosek", teraz=TERAZ)
    assert "Brak podpisu i daty" not in _email(k)["tekst"]
    K.waliduj(k)


def test_sprzecznosc_palnosci_nie_trafia_do_kontrahenta(karta_operat_po_wniosku):
    k = karta_operat_po_wniosku
    K.dodaj_wiersz(k, "odpady.wykaz", {"kod": "15 01 01", "miejsce": "MM1", "palne": "N"}, klucz=["kod", "miejsce"],
                   zrodlo="K", dokument="D02", strona=1, teraz=TERAZ)
    assert K.znajdz_wiersz(k["pozycje"]["odpady.wykaz"], ["15 01 01", "MM1"])["stan"] == "sprzeczne"
    e = _email(k)
    assert not [p for p in e["punkty"] if p["pozycja"].startswith("odpady.wykaz#15 01 01")]
    assert "Palny" not in e["tekst"]


def test_prosba_o_protokol_bez_spelnionej_czesci_warunku(karta_operat_po_wniosku):
    from conftest import dodaj_miejsce
    k = karta_operat_po_wniosku
    tekst = " ".join(_email(k)["tekst"].split())
    assert ("Jeżeli odpady są magazynowane w budynku i w pomieszczeniach z odpadami jest instalacja elektryczna – "
            "proszę o protokół z ostatnich pomiarów instalacji elektrycznej.") in tekst
    dodaj_miejsce(k, "MM1", polozenie="budynek")
    tekst = " ".join(_email(k)["tekst"].split())
    assert ("Jeżeli w pomieszczeniach z odpadami jest instalacja elektryczna – proszę o protokół z ostatnich "
            "pomiarów instalacji elektrycznej.") in tekst


# --- O16: ostrzeżenie dla autora, gdy palność albo samonagrzewanie nie są ustalone ------------------------

def test_ostrzezenie_gdy_palnosc_nieustalona_we_wszystkich_wierszach(karta_operat):
    from conftest import dodaj_odpad
    k = karta_operat
    dodaj_odpad(k, "13 02 05*", 1, 10, postac="ciekłe", palne=None)
    dodaj_odpad(k, "15 01 01", 1, 10, palne=None)
    ostrzezenia = _email(k)["ostrzezenia"]
    assert any(o.startswith("Palność nie jest ustalona w żadnym wierszu wykazu odpadów") for o in ostrzezenia)
    assert any(o.startswith("Samonagrzewanie nie jest ustalone w żadnym wierszu wykazu odpadów") for o in ostrzezenia)
    K.ustaw_w_wierszach(k, "odpady.wykaz", ["15 01 01"], {"samonagrzewanie": "nie"}, zrodlo="O", teraz=TERAZ)
    assert not any(o.startswith("Samonagrzewanie") for o in _email(k)["ostrzezenia"])


def test_bez_ostrzezenia_gdy_palnosc_ustalona(karta_operat_po_wniosku):
    assert not any(o.startswith("Palność") for o in _email(karta_operat_po_wniosku)["ostrzezenia"])


def test_bez_ostrzezen_bez_wykazu_odpadow(karta_operat):
    assert _email(karta_operat)["ostrzezenia"] == []
