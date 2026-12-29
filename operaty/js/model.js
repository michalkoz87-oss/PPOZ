// Dane jednego operatu. Pola tekstowe są napisami tak, jak wpisał je autor; puste = nie ustalono.
export const WERSJA = 1;
let licznik = 0;
export const nowyId = () => Date.now().toString(36) + (licznik++).toString(36) + Math.random().toString(36).slice(2, 7);

export const TN = [['', '–'], ['tak', 'tak'], ['nie', 'nie']];
export const PALNOSC = [['', '–'], ['P', 'palny'], ['C', 'częściowo palny'], ['N', 'niepalny']];
export const POSTAC = [['', '–'], ['stałe', 'stałe'], ['ciekłe', 'ciekłe']];
export const POLOZENIE = [['', '–'], ['budynek', 'w budynku'], ['poza', 'poza budynkiem']];
export const OCHRONA = [['', '–'], ['brak', 'brak'], ['polstale', 'półstałe'], ['stale', 'stałe samoczynne']];
export const SPOSOB = [['', '–'], ['stosy', 'stosy'], ['pryzmy', 'pryzmy'], ['kontenery', 'kontenery'], ['big_bag', 'big-bagi'], ['inne', 'inne']];
export const ODDZIELENIE = [['', '–'], ['sciana', 'ściana'], ['pas', 'pas terenu']];
export const SASIAD = [['', '–'], ['ZL', 'ZL'], ['IN', 'IN'], ['PM', 'PM'], ['odpady', 'strefa z odpadami']];
export const ZAPLON = [['', '–'], ['do60', 'do 60 °C'], ['pow60', 'powyżej 60 °C']];
export const WYSOKOSC = [['', '–'], ['1', 'jedna kondygnacja'], ['N', 'niski (N)'], ['SW', 'średniowysoki (SW)'], ['W', 'wysoki (W)'], ['WW', 'wysokościowy (WW)']];
export const ZEZWOLENIE = [['', '–'], ['zbieranie', 'zbieranie odpadów'], ['przetwarzanie', 'przetwarzanie odpadów'], ['zbieranie i przetwarzanie', 'zbieranie i przetwarzanie odpadów'], ['wytwarzanie', 'wytwarzanie z uwzględnieniem zbierania lub przetwarzania']];

const k = (id, nazwa, typ = 'tekst', inne = {}) => ({ id, nazwa, typ, ...inne });

// Kolumny tabel: wspólne dla ekranu, wklejania z Excela i wczytywania karty zlecenia.
export const KOLUMNY = {
  odpady: [
    k('kod', 'Kod odpadu', 'tekst', { szer: 8, wzor: /kod/ }),
    k('nazwa', 'Rodzaj odpadu', 'dlugi', { szer: 18, wzor: /nazwa|rodzaj/ }),
    k('postac', 'Postać', 'wybor', { opcje: POSTAC, szer: 7, wzor: /posta/ }),
    k('palny', 'Palność', 'wybor', { opcje: PALNOSC, szer: 11, wzor: /paln/ }),
    k('chw', 'Masa w jednym czasie [Mg]', 'liczba', { szer: 7, wzor: /chwil|jednym czasie|tym samym czasie|maks/ }),
    k('rok', 'Masa roczna [Mg]', 'liczba', { szer: 7, wzor: /rocz|w roku|rok/ }),
    k('miejsce', 'Miejsce', 'miejsce', { szer: 7, wzor: /miejsc|oznacz/ }),
    k('sposob', 'Sposób magazynowania', 'tekst', { szer: 11, wzor: /spos/ }),
    k('material', 'Materiał palny', 'tekst', { szer: 9, wzor: /materia/ }),
    k('udzial', 'Część palna (0–1)', 'liczba', { szer: 5, wzor: /cz[eę][sś][cć] paln|przelicz|udzia/ }),
    k('hc', 'Ciepło spalania [MJ/kg]', 'liczba', { szer: 6, wzor: /ciep/ }),
    k('samo', 'Samonagrzewanie', 'wybor', { opcje: TN, szer: 9, wzor: /samonagrz/ }),
  ],
  miejsca: [
    k('ozn', 'Oznaczenie'), k('nazwa', 'Opis miejsca', 'dlugi'),
    k('polozenie', 'Położenie', 'wybor', { opcje: POLOZENIE }),
    k('pow', 'Powierzchnia [m²]', 'liczba'),
    k('sposob', 'Sposób składowania', 'wybor', { opcje: SPOSOB }),
    k('wys', 'Wysokość składowania [m]', 'liczba'),
    k('objetosc', 'Objętość odpadów [m³]', 'liczba'),
    k('punkt', 'Punkt ze sprzętem gaśniczym', 'wybor', { opcje: TN }),
    k('przekrycie', 'Odległość od przekrycia [m]', 'liczba', { dla: 'budynek' }),
    k('kondygnacja', 'Kondygnacja', 'liczba', { dla: 'budynek' }),
    k('sekcja', 'Największa sekcja [m²]', 'liczba', { dla: 'poza' }),
    k('rozpietosc', 'Rozpiętość sekcji w głąb [m]', 'liczba', { dla: 'poza' }),
    k('dwaboki', 'Dostęp z dwóch przeciwległych boków', 'wybor', { opcje: TN, dla: 'poza' }),
    k('drogazal', 'Droga pożarowa wzdłuż załadunku', 'wybor', { opcje: TN, dla: 'poza' }),
    k('drogaprz', 'Droga wzdłuż boku przeciwległego', 'wybor', { opcje: TN, dla: 'poza' }),
    k('oddzielenie', 'Oddzielenie sekcji', 'wybor', { opcje: ODDZIELENIE, dla: 'poza' }),
    k('pas', 'Szerokość pasa [m]', 'liczba', { dla: 'poza' }),
    k('kontenery', 'Kontenery stalowe', 'wybor', { opcje: TN, dla: 'poza' }),
    k('stabilne', 'Stabilne skupisko', 'wybor', { opcje: TN, dla: 'poza' }),
  ],
  strefy: [
    k('ozn', 'Oznaczenie'), k('nazwa', 'Opis strefy', 'dlugi'),
    k('pow', 'Powierzchnia strefy F [m²]', 'liczba'),
    k('ochrona', 'Urządzenia gaśnicze', 'wybor', { opcje: OCHRONA }),
    k('qrecz', 'Qd przyjęte przez autora [MJ/m²]', 'liczba'),
    k('droga', 'Droga pożarowa doprowadzona', 'wybor', { opcje: TN }),
    k('tworzywa', 'Tworzywa, guma lub opony (także ponad 20% mieszaniny)', 'wybor', { opcje: TN, dla: 'poza' }),
    k('droga2', 'Droga pożarowa z dwóch stron', 'wybor', { opcje: TN, dla: 'poza' }),
    k('szer', 'Szerokość strefy [m]', 'liczba', { dla: 'poza' }),
    k('woda41', 'Woda według § 41', 'wybor', { opcje: TN, dla: 'poza' }),
    k('granica', 'Odległość od granicy działki [m]', 'liczba', { dla: 'poza' }),
    k('sciana', 'Ściana oddzielenia od strony granicy', 'wybor', { opcje: TN, dla: 'poza' }),
    k('las', 'Odległość od lasu [m]', 'liczba', { dla: 'poza' }),
    k('ssp', 'System sygnalizacji pożarowej', 'wybor', { opcje: TN, dla: 'budynek' }),
    k('oddym', 'Samoczynne oddymianie', 'wybor', { opcje: TN, dla: 'budynek' }),
  ],
  inne: [k('nazwa', 'Materiał (poza odpadami)', 'dlugi'), k('strefa', 'Strefa', 'strefa'), k('masa', 'Masa [kg]', 'liczba'),
    k('udzial', 'Część palna (0–1)', 'liczba'), k('hc', 'Ciepło spalania [MJ/kg]', 'liczba')],
  sasiedzi: [k('strefa', 'Strefa', 'strefa'), k('obiekt', 'Sąsiedni obiekt', 'dlugi'), k('typ', 'Rodzaj', 'wybor', { opcje: SASIAD }),
    k('q', 'Qd sąsiada [MJ/m²]', 'liczba'), k('odl', 'Odległość [m]', 'liczba')],
  ciecze: [k('nazwa', 'Odpad ciekły', 'dlugi'), k('miejsce', 'Miejsce', 'miejsce'), k('objetosc', 'Objętość [m³]', 'liczba'),
    k('zaplon', 'Temperatura zapłonu', 'wybor', { opcje: ZAPLON })],
  budynki: [k('nazwa', 'Budynek', 'dlugi'), k('pow', 'Powierzchnia [m²]', 'liczba'), k('grupa', 'Wysokość', 'wybor', { opcje: WYSOKOSC }),
    k('q', 'Qd [MJ/m²]', 'liczba'), k('klasa', 'Klasa istniejąca', 'tekst'), k('opis', 'Konstrukcja i elementy', 'dlugi')],
  gasnice: [k('miejsce', 'Miejsce', 'tekst'), k('rodzaj', 'Gaśnica lub sprzęt', 'dlugi'), k('ile', 'Liczba [szt.]', 'liczba')],
  urzadzenia: [k('nazwa', 'Urządzenie przeciwpożarowe', 'dlugi'), k('miejsce', 'Miejsce', 'tekst'), k('przeglad', 'Ostatni przegląd', 'tekst')],
  karta: [k('data', 'Data', 'tekst'), k('opis', 'Zakres aktualizacji', 'dlugi')],
};

export const POLA = {
  metryka: [
    k('zaklad', 'Zakład'), k('adres', 'Adres zakładu'), k('dzialki', 'Działki i obręb'), k('powiat', 'Komenda PSP właściwa dla zakładu'),
    k('numer', 'Numer opracowania'), k('data', 'Data opracowania'),
    k('zezwolenie', 'Decyzja, do której powstaje operat', 'wybor', { opcje: ZEZWOLENIE }),
    k('wt', 'Warunki techniczne budynków', 'wybor', { opcje: [['', '–'], ['2026', 'z 2026 r. (poz. 1579)'], ['2002', 'z 2002 r. (przepisy przejściowe)']] }),
  ],
  wlasciciel: [k('wl_nazwa', 'Właściciel lub prowadzący'), k('wl_adres', 'Siedziba'), k('nip', 'NIP'), k('regon', 'REGON'), k('krs', 'KRS'), k('tytul', 'Tytuł prawny do terenu')],
  autor: [k('autor', 'Autor opracowania'), k('upr', 'Uprawnienia')],
  masy: [k('laczna', 'Łączna masa w jednym czasie [Mg]', 'liczba'), k('roczna', 'Łączna masa roczna [Mg]', 'liczba'), k('wymiary', 'Masa wynikająca z wymiarów miejsc [Mg]', 'liczba'), k('pojemnosc', 'Całkowita pojemność [Mg]', 'liczba')],
  woda: [k('wydajnosc', 'Dostępna wydajność wodociągu [dm³/s]', 'liczba'), k('zapas', 'Zapas wody w zbiorniku [m³]', 'liczba'), k('zrodlo', 'Źródło wody, hydranty, protokół'), k('jrg', 'Najbliższa jednostka PSP lub OSP'), k('jrgodl', 'Odległość i czas dojazdu'), k('droga', 'Dojazd i drogi pożarowe')],
};

export function nowyOperat() {
  const op = { id: nowyId(), wersja: WERSJA, tryb: 'nowy', zmieniono: '', met: {}, teksty: {}, decyzje: {}, zrodla: {}, poprzedni: null };
  for (const t of Object.keys(KOLUMNY)) op[t] = [];
  return op;
}

export const nowyWiersz = (tabela, dane = {}) => {
  const w = { id: nowyId() };
  for (const kol of KOLUMNY[tabela]) w[kol.id] = dane[kol.id] ?? '';
  if (tabela === 'miejsca') w.strefa = dane.strefa ?? '';
  return w;
};

// Uzupełnia pola, których nie miała starsza wersja zapisu.
export function dopasuj(surowy) {
  if (!surowy || typeof surowy !== 'object' || Array.isArray(surowy)) throw new Error('To nie jest zapis operatu.');
  if ((surowy.wersja ?? 1) > WERSJA) throw new Error('Zapis pochodzi z nowszej wersji aplikacji.');
  const op = { ...nowyOperat(), ...structuredClone(surowy) };
  op.id = surowy.id ? String(surowy.id) : nowyId();
  for (const t of Object.keys(KOLUMNY)) {
    op[t] = (Array.isArray(op[t]) ? op[t] : []).map(w => {
      const n = { ...nowyWiersz(t, w), id: w.id || nowyId() };
      return n;
    });
  }
  for (const p of ['met', 'teksty', 'decyzje', 'zrodla']) if (!op[p] || typeof op[p] !== 'object') op[p] = {};
  return op;
}

export const nazwaOperatu = op => op.met.zaklad || 'Operat bez nazwy';

// Aktualizacja: nowy operat z danymi poprzedniego; poprzedni wykaz zostaje do porównania.
export function utworzAktualizacje(stary, dzis) {
  const op = dopasuj(stary);
  op.id = nowyId();
  op.tryb = 'aktualizacja';
  op.poprzedni = {
    numer: stary.met.numer || '', data: stary.met.data || '',
    odpady: stary.odpady.map(({ kod, nazwa, chw, rok, miejsce }) => ({ kod, nazwa, chw, rok, miejsce })),
  };
  op.met.numer = '';
  op.met.data = '';
  op.teksty = {};
  op.decyzje = {};
  op.zrodla = {};
  op.karta.push(nowyWiersz('karta', { data: dzis, opis: '' }));
  return op;
}

// Ustalenia autora z wcześniejszych operatów dla tego samego kodu. Wypełnia tylko puste pola
// i tylko wtedy, gdy wcześniejsze operaty są zgodne; zwraca liczbę uzupełnionych pól.
export function przeniesUstalenia(op, inne) {
  const kod = o => String(o.kod).replace(/\s/g, '');
  const pola = ['postac', 'palny', 'material', 'udzial', 'hc', 'samo'], znane = new Map();
  for (const x of inne) if (x.id !== op.id) for (const o of x.odpady) for (const p of pola) {
    if (!kod(o) || !String(o[p]).trim()) continue;
    const i = `${kod(o)}|${p}`;
    znane.set(i, (znane.get(i) ?? new Set()).add(String(o[p]).trim()));
  }
  let ile = 0;
  for (const o of op.odpady) for (const p of pola) {
    const w = znane.get(`${kod(o)}|${p}`);
    if (kod(o) && !String(o[p]).trim() && w?.size === 1) { o[p] = [...w][0]; ile++; }
  }
  return ile;
}
