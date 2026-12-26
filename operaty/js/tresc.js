// Składa treść operatu: rozdziały → bloki. Bloki czyta podgląd na ekranie i generator Word.
// Bloki: {t:'h1'|'h2'|'h3'|'p'|'li'|'nr', x}, {t:'tab', naglowki, wiersze, szer, podpis}, {t:'wzor'}, {t:'strona'}
import { fmt, liczba, takNie } from './liczby.js';
import { klasaPM, miejscaStrefy, odpadyMiejsca, polozenieStrefy, qdStrefy, roznice, sumyMas, wodaStrefy, zapasWody } from './obliczenia.js';
import { kontrole } from './kontrole.js';
import { KOLUMNY, POLA } from './model.js';

export const uzup = co => `[DO UZUPEŁNIENIA: ${co}]`;
const etykieta = (tab, kol, v) => KOLUMNY[tab].find(k => k.id === kol).opcje.find(o => o[0] === v)?.[1] ?? '';
const pole = (op, id, co) => String(op.met[id] ?? '').trim() || uzup(co);
const wart = (v, co) => (String(v ?? '').trim() ? String(v).trim() : uzup(co));
const licz = (v, co, m) => { const x = liczba(v); return x == null ? uzup(co) : fmt(x, m); };
const lista = xs => xs.map(x => `- ${x}`).join('\n');

export const RODZIALY = [
  { id: 'podstawa', nr: '1', tytul: 'Podstawa opracowania' },
  { id: 'odpowiedzialnosc', nr: '2', tytul: 'Zasady odpowiedzialności w zakresie ochrony przeciwpożarowej' },
  { id: 'akty', nr: '3', tytul: 'Podstawy prawne wykorzystane w opracowaniu' },
  { id: 'wlasciciel', nr: '4', tytul: 'Informacje dotyczące właściciela obiektu' },
  { id: 'proces', nr: '5', tytul: 'Opis procesu technologicznego' },
  { id: 'odpady', nr: '6', tytul: 'Rodzaje odpadów, ich ilość, miejsce i sposób magazynowania, określenie palności' },
  { id: 'warunki', nr: '7', tytul: 'Warunki ochrony przeciwpożarowej' },
  { id: 'zagrozenie', nr: '7.1', tytul: 'Charakterystyka zagrożenia pożarowego' },
  { id: 'kategoria', nr: '7.2', tytul: 'Kategoria zagrożenia' },
  { id: 'strefy', nr: '7.3', tytul: 'Strefy pożarowe zawierające odpady palne i wymagane odległości' },
  { id: 'qd', nr: '7.4', tytul: 'Przewidywana gęstość obciążenia ogniowego' },
  { id: 'klasa', nr: '7.5', tytul: 'Klasa odporności pożarowej budynków i odporność ogniowa elementów' },
  { id: 'ewakuacja', nr: '7.6', tytul: 'Warunki i strategia ewakuacji ludzi' },
  { id: 'urzadzenia', nr: '7.7', tytul: 'Dobór urządzeń przeciwpożarowych' },
  { id: 'gasnice', nr: '7.8', tytul: 'Wyposażenie w gaśnice i rozwiązania ograniczające rozlewisko' },
  { id: 'dzialania', nr: '7.9', tytul: 'Przygotowanie obiektu i terenu do działań ratowniczo-gaśniczych' },
  { id: 'wnioski', nr: '8', tytul: 'Podsumowanie i wnioski' },
];

const akty = op => {
  const wt = op.met.wt === '2026'
    ? 'Rozporządzenie Ministra Finansów i Gospodarki z dnia 20 listopada 2026 r. w sprawie warunków technicznych, jakim powinny odpowiadać budynki i ich usytuowanie, oraz warunków technicznych użytkowania budynków mieszkalnych (Dz. U. 2026 poz. 1579)'
    : op.met.wt === '2002'
      ? 'Rozporządzenie Ministra Infrastruktury z dnia 12 kwietnia 2002 r. w sprawie warunków technicznych, jakim powinny odpowiadać budynki i ich usytuowanie (Dz. U. 2022 poz. 1225 z późn. zm.), stosowane na podstawie przepisów przejściowych'
      : uzup('które warunki techniczne budynków mają zastosowanie');
  return [
    `[1] ${wt}`,
    '[2] Rozporządzenie Ministra Spraw Wewnętrznych i Administracji z dnia 19 lutego 2020 r. w sprawie wymagań w zakresie ochrony przeciwpożarowej, jakie mają spełniać obiekty budowlane lub ich części oraz inne miejsca przeznaczone do zbierania, magazynowania lub przetwarzania odpadów (Dz. U. 2020 poz. 296)',
    '[3] Rozporządzenie Ministra Spraw Wewnętrznych i Administracji z dnia 7 czerwca 2010 r. w sprawie ochrony przeciwpożarowej budynków, innych obiektów budowlanych i terenów (Dz. U. 2023 poz. 822 z późn. zm.)',
    '[4] Rozporządzenie Ministra Spraw Wewnętrznych i Administracji z dnia 24 lipca 2009 r. w sprawie przeciwpożarowego zaopatrzenia w wodę oraz dróg pożarowych (Dz. U. 2009 nr 124 poz. 1030)',
    '[5] Ustawa z dnia 14 grudnia 2012 r. o odpadach (Dz. U. 2026 poz. 1328)',
    '[6] Ustawa z dnia 24 sierpnia 1991 r. o ochronie przeciwpożarowej (Dz. U. 2025 poz. 188 z późn. zm.)',
    '[7] PN-B-02852:2001 Ochrona przeciwpożarowa budynków. Obliczanie gęstości obciążenia ogniowego oraz wyznaczanie względnego czasu trwania pożaru',
    '[8] Ustawa z dnia 7 lipca 1994 r. Prawo budowlane (Dz. U. 2026 poz. 524 z późn. zm.)',
    '[9] Ustawa z dnia 27 kwietnia 2001 r. Prawo ochrony środowiska (Dz. U. 2026 poz. 1453)',
    '[10] Rozporządzenie Ministra Klimatu z dnia 2 stycznia 2020 r. w sprawie katalogu odpadów (Dz. U. 2020 poz. 10)',
    '[11] Dokumentacja i informacje udostępnione przez Zleceniodawcę',
  ];
};

const wykazStref = op => op.strefy.map(s => `${s.ozn || uzup('oznaczenie strefy')} (${miejscaStrefy(op, s).map(m => m.ozn).join(', ') || uzup('miejsca w strefie')})`);

function wnioskiAuto(op) {
  const w = [], masa = liczba(op.met.laczna);
  w.push('Nie przekraczać podanych w Tabeli 1 największych ilości odpadów w poszczególnych miejscach magazynowania.');
  if (masa != null) w.push(`Nie przekraczać łącznej masy odpadów magazynowanych w tym samym czasie, wynoszącej ${fmt(masa)} Mg.`);
  const wys = op.miejsca.filter(m => liczba(m.wys) != null).map(m => `${m.ozn}: ${fmt(liczba(m.wys))} m`);
  if (wys.length) w.push(`Nie przekraczać wysokości składowania: ${wys.join('; ')}.`);
  if (op.miejsca.some(m => m.polozenie === 'poza')) w.push('Oznaczyć granice stref pożarowych i sekcji poza budynkami na powierzchni terenu lub trwale zamocowanymi tablicami.');
  if (op.miejsca.some(m => liczba(m.pow) > 500)) w.push(`Utrzymywać punkty ze sprzętem gaśniczym według § 38 rozporządzenia [2] przy miejscach: ${op.miejsca.filter(m => liczba(m.pow) > 500).map(m => m.ozn).join(', ')}.`);
  if (op.odpady.some(o => takNie(o.samo))) w.push('Stosować ustalone w operacie zabezpieczenia odpadów skłonnych do samonagrzewania.');
  w.push('Utrzymywać w sprawności urządzenia przeciwpożarowe i gaśnice oraz poddawać je przeglądom co najmniej raz w roku.');
  w.push('Utrzymywać stały dostęp do miejsc magazynowania, źródeł wody i dróg pożarowych.');
  w.push('Zweryfikować operat przed wprowadzeniem nowych kodów odpadów, zwiększeniem ich ilości albo zmianą sposobu lub miejsca magazynowania.');
  for (const [i, k] of kontrole(op).filter(x => x.stan === 'przekroczenie').entries()) {
    const d = String(op.decyzje[k.klucz] ?? '').trim();
    w.push(d ? `${k.obiekt}: ${d}` : `${k.obiekt} (${k.przepis}): ${uzup(`ustalenie autora ${i + 1}: ${k.opis}`)}`);
  }
  return w;
}

// Tekst rozdziału wynikający z danych. Autor może go zastąpić własnym (op.teksty[id].tresc).
export function szablon(op, id) {
  const z = op.met.zezwolenie, s = sumyMas(op);
  switch (id) {
    case 'podstawa': return [
      `Opracowanie wykonano na zlecenie: ${pole(op, 'wl_nazwa', 'zleceniodawca')}, ${pole(op, 'wl_adres', 'siedziba zleceniodawcy')}.`,
      `Podstawą prawną jest art. 42 ust. 4b pkt 1 ustawy o odpadach [5]. Do wniosku o zezwolenie dołącza się operat przeciwpożarowy zawierający warunki ochrony przeciwpożarowej instalacji, obiektu budowlanego lub jego części albo innego miejsca magazynowania odpadów, uzgodnione z komendantem powiatowym (miejskim) Państwowej Straży Pożarnej. Uzgodnienia dokonuje ${pole(op, 'powiat', 'właściwa komenda PSP')}.`,
      `Operat dotyczy decyzji obejmującej: ${z || uzup('rodzaj decyzji')}.`,
      `Wymagania dla miejsc przeznaczonych do zbierania, magazynowania lub przetwarzania odpadów określa rozporządzenie [2]. W zakresie w nim nieuregulowanym stosuje się rozporządzenia [1], [3] i [4].`,
      ...(op.tryb === 'aktualizacja' ? ['## Zakres aktualizacji', `Niniejszy operat zastępuje operat ${op.poprzedni?.numer ? `nr ${op.poprzedni.numer}` : uzup('numer poprzedniego operatu')} z ${op.poprzedni?.data || uzup('data poprzedniego operatu')}. Przyczyna aktualizacji: ${op.karta.at(-1)?.opis || uzup('przyczyna aktualizacji')}.`] : []),
      '## Zakres opracowania',
      op.miejsca.length ? `Operat obejmuje miejsca:\n${lista(op.miejsca.map(m => `${wart(m.ozn, 'oznaczenie')} – ${wart(m.nazwa, 'opis miejsca')}`))}` : uzup('miejsca magazynowania'),
    ].join('\n');
    case 'odpowiedzialnosc': return [
      'Ochrona przeciwpożarowa polega na realizacji przedsięwzięć mających na celu ochronę życia, zdrowia, mienia lub środowiska przed pożarem, klęską żywiołową lub innym miejscowym zagrożeniem poprzez:',
      lista(['zapobieganie powstawaniu i rozprzestrzenianiu się pożaru, klęski żywiołowej lub innego miejscowego zagrożenia,', 'zapewnienie sił i środków do zwalczania pożaru, klęski żywiołowej lub innego miejscowego zagrożenia,', 'prowadzenie działań ratowniczych.']),
      'Zgodnie z art. 4 ustawy [6] właściciel budynku, obiektu budowlanego lub terenu, zapewniając ich ochronę przeciwpożarową, jest obowiązany:',
      lista(['przestrzegać przeciwpożarowych wymagań techniczno-budowlanych, instalacyjnych i technologicznych,', 'wyposażyć budynek, obiekt budowlany lub teren w wymagane urządzenia przeciwpożarowe i gaśnice,', 'zapewnić konserwację oraz naprawy urządzeń przeciwpożarowych i gaśnic w sposób gwarantujący ich sprawne i niezawodne funkcjonowanie,', 'zapewnić osobom przebywającym w budynku, obiekcie budowlanym lub na terenie bezpieczeństwo i możliwość ewakuacji,', 'przygotować budynek, obiekt budowlany lub teren do prowadzenia akcji ratowniczej,', 'zapoznać pracowników z przepisami przeciwpożarowymi,', 'ustalić sposoby postępowania na wypadek powstania pożaru, klęski żywiołowej lub innego miejscowego zagrożenia.']),
      'Odpowiedzialność za realizację tych obowiązków przejmuje w całości lub w części zarządca lub użytkownik na podstawie zawartej umowy cywilnoprawnej. Gdy takiej umowy nie zawarto, odpowiada faktycznie władający budynkiem, obiektem budowlanym lub terenem.',
      'Zasady dotyczące miejsc przeznaczonych do zbierania, magazynowania lub przetwarzania odpadów wynikają także z art. 43 ust. 7 ustawy o odpadach [5].',
    ].join('\n');
    case 'akty': return `Opracowanie wykonano na podstawie udostępnionej dokumentacji, informacji Zleceniodawcy, obowiązujących aktów prawnych i zasad wiedzy technicznej:\n${lista(akty(op))}`;
    case 'wlasciciel': return [
      `Zakład ${pole(op, 'zaklad', 'nazwa zakładu')} znajduje się pod adresem: ${pole(op, 'adres', 'adres zakładu')}, działki: ${pole(op, 'dzialki', 'działki i obręb')}.`,
      `Prowadzący: ${pole(op, 'wl_nazwa', 'właściciel lub prowadzący')}, siedziba: ${pole(op, 'wl_adres', 'siedziba')}.`,
      `NIP: ${pole(op, 'nip', 'NIP')}\nREGON: ${pole(op, 'regon', 'REGON')}${op.met.krs ? `\nKRS: ${op.met.krs}` : ''}`,
      `Tytuł prawny do terenu: ${pole(op, 'tytul', 'tytuł prawny')}.`,
    ].join('\n');
    case 'proces': return uzup('opis przyjęcia, magazynowania i przetwarzania odpadów, używanych urządzeń oraz organizacji pracy');
    case 'odpady': return [
      `W Tabeli 1 podano rodzaje odpadów, największe ilości magazynowane w tym samym czasie i w ciągu roku, miejsca i sposób magazynowania oraz palność.`,
      `Łączna masa odpadów magazynowanych w tym samym czasie: ${licz(op.met.laczna, 'masa łączna z wniosku')} Mg, w ciągu roku: ${licz(op.met.roczna, 'masa roczna z wniosku')} Mg.`,
      `Masa wynikająca z wymiarów miejsc magazynowania: ${licz(op.met.wymiary, 'masa wynikająca z wymiarów miejsc')} Mg, całkowita pojemność: ${licz(op.met.pojemnosc, 'całkowita pojemność')} Mg.`,
      `Masa stałych odpadów palnych i częściowo palnych według wykazu: ${s.palneStale.brak || s.nieustalone || !op.odpady.length ? uzup('palność, postać lub masa w wykazie') : fmt(s.palneStale.suma)} Mg.`,
    ].join('\n');
    case 'warunki': return `Miejsca magazynowania podzielono na strefy pożarowe: ${wykazStref(op).join('; ') || uzup('strefy pożarowe')}.`;
    case 'zagrozenie': return uzup('właściwości pożarowe odpadów, źródła zapłonu, przebieg możliwego pożaru, zagrożenie wybuchem') + (op.odpady.some(o => takNie(o.samo)) ? `\nOdpady skłonne do samonagrzewania: ${[...new Set(op.odpady.filter(o => takNie(o.samo)).map(o => o.kod))].join(', ')}. ${uzup('zabezpieczenia według § 40 rozporządzenia [2]')}` : '');
    case 'kategoria': return `Miejsca magazynowania odpadów zalicza się do stref produkcyjnych i magazynowych (PM), dla których wyznacza się gęstość obciążenia ogniowego.\n${uzup('budynki lub części zaliczone do kategorii zagrożenia ludzi, liczba osób')}`;
    case 'strefy': return op.strefy.length ? 'Zestawienie stref pożarowych i odległości od sąsiednich obiektów podano w tabelach.' : uzup('strefy pożarowe');
    case 'qd': return [
      'Gęstość obciążenia ogniowego obliczono według normy [7]. W obliczeniach ujęto odpady palne i częściowo palne oraz inne materiały palne wskazane w tabelach.',
      op.odpady.some(o => o.palny === 'P' && !String(o.udzial).trim()) ? 'Dla odpadów palnych bez ustalonego udziału części palnej przyjęto zachowawczo udział równy 1.' : '',
      ...op.strefy.map(x => { const q = qdStrefy(op, x); return `Strefa ${x.ozn}: Qd = ${q.q == null ? uzup('dane do obliczenia') : fmt(q.q, 0)} MJ/m².${q.reczne ? ` Wartość przyjęta przez autora${q.obliczone != null ? `, obliczona z wykazu: ${fmt(q.obliczone, 0)} MJ/m²` : ''}.` : ''}`; }),
    ].filter(Boolean).join('\n');
    case 'klasa': return op.budynki.length ? 'Wymaganą klasę odporności pożarowej podano w tabeli. Klasę ustalono według gęstości obciążenia ogniowego i wysokości budynku.' : uzup('budynki, ich konstrukcja i klasa odporności pożarowej albo informacja, że odpadów nie magazynuje się w budynkach');
    case 'ewakuacja': return uzup('długości przejść i dojść, wyjścia, oświetlenie awaryjne, oznakowanie, miejsce zbiórki');
    case 'urzadzenia': return op.urzadzenia.length ? 'Zakład jest wyposażony w urządzenia przeciwpożarowe podane w tabeli.' : uzup('urządzenia przeciwpożarowe, w tym przeciwpożarowy wyłącznik prądu, albo informacja, że nie są wymagane');
    case 'gasnice': {
      const duze = op.miejsca.filter(m => liczba(m.pow) > 500).map(m => m.ozn);
      const ciekle = op.ciecze.length || op.odpady.some(o => o.postac === 'ciekłe');
      return [
        op.gasnice.length ? 'Rozmieszczenie gaśnic i sprzętu podano w tabeli.' : uzup('rodzaje, liczba i rozmieszczenie gaśnic'),
        duze.length ? `Miejsca ${duze.join(', ')} mają ponad 500 m². Zgodnie z § 38 rozporządzenia [2] punkt ze sprzętem gaśniczym obejmuje:\n${lista(['2 gaśnice przewoźne po 25 kg lub 20 dm³ do pożarów grup A i B,', '2 gaśnice przenośne o skuteczności co najmniej 55A i 183B każda,', '2 koce gaśnicze o wymiarach co najmniej 2 m × 3 m.'])}\nDojście do punktu nie może przekraczać 50 m, a dostęp musi mieć co najmniej 1 m szerokości.` : '',
        '## Rozwiązania ograniczające rozlewisko',
        ciekle ? uzup('wanny, progi lub inne rozwiązania ograniczające rozlewisko i ich pojemność') : op.odpady.length && op.odpady.every(o => o.postac === 'stałe') ? 'W zakładzie nie magazynuje się odpadów ciekłych. Rozwiązania ograniczające rozlewisko nie są wymagane.' : uzup('czy w zakładzie są odpady ciekłe palne'),
      ].filter(Boolean).join('\n');
    }
    case 'dzialania': {
      const w = op.strefy.map(x => ({ x, ...wodaStrefy(op, x) })), znane = w.filter(a => a.ile != null);
      const max = znane.reduce((a, b) => (!a || b.ile > a.ile ? b : a), null), d = liczba(op.met.wydajnosc);
      const komplet = w.length && znane.length === w.length;
      return [
        '## Drogi pożarowe i dojazd', pole(op, 'droga', 'dojazd, drogi pożarowe i ich parametry'),
        '## Woda do zewnętrznego gaszenia pożaru',
        !komplet ? `Wymagana ilość wody: ${uzup('gęstość obciążenia ogniowego, powierzchnia i położenie wszystkich stref')}.`
          : max.ile ? `Największą wymaganą ilość wody, ${max.ile} dm³/s, wyznaczono dla strefy ${max.x.ozn} (${max.zrodlo}).` : 'Strefy pożarowe poza budynkami mają powierzchnię do 200 m². Tabela w § 41 ust. 1 rozporządzenia [2] nie określa dla nich wymaganej ilości wody.',
        `Dostępna wydajność: ${licz(op.met.wydajnosc, 'wydajność wodociągu')} dm³/s. Źródło wody: ${pole(op, 'zrodlo', 'hydranty, zbiorniki, protokół badania')}.`,
        komplet && max.ile && d != null && d < max.ile ? `Brakującą wydajność ${fmt(max.ile - d)} dm³/s uzupełnia się zapasem wody na 4 godziny: ${fmt(zapasWody(max.ile, d), 1)} m³. Dostępny zapas: ${licz(op.met.zapas, 'zapas wody w zbiorniku')} m³.` : '',
        '## Jednostki ratowniczo-gaśnicze', `Najbliższa jednostka: ${pole(op, 'jrg', 'nazwa jednostki')}. Odległość i czas dojazdu: ${pole(op, 'jrgodl', 'odległość i czas dojazdu')}.`,
      ].filter(Boolean).join('\n');
    }
    case 'wnioski': return `Dla miejsc magazynowania odpadów ustala się następujące warunki:\n${wnioskiAuto(op).map((x, i) => `${i + 1}. ${x}`).join('\n')}\n## Załączniki\n1. ${uzup('plan zagospodarowania terenu z miejscami magazynowania')}`;
    default: return '';
  }
}

export const trescRozdzialu = (op, id) => op.teksty[id]?.tresc ?? szablon(op, id);
// Własny tekst powstał na innym tekście wyjściowym niż dzisiejszy, czyli dane od tego czasu się zmieniły.
export const nieaktualny = (op, id) => op.teksty[id] != null && op.teksty[id].wzor !== szablon(op, id);

export function naBloki(tekst) {
  return String(tekst).split('\n').map(l => l.trim()).filter(Boolean).map(l => {
    if (l.startsWith('## ')) return { t: 'h3', x: l.slice(3) };
    if (/^[-•] /.test(l)) return { t: 'li', x: l.slice(2) };
    const n = l.match(/^(\d+)\. (.*)$/);
    return n ? { t: 'nr', n: n[1], x: n[2] } : { t: 'p', x: l };
  });
}

const tab = (podpis, naglowki, wiersze, szer, pogrub = []) => ({ t: 'tab', podpis, naglowki, wiersze, szer, pogrub });

export function tabele(op, id) {
  if (id === 'podstawa') {
    const r = roznice(op);
    return r.length ? [tab('Zmiany w wykazie odpadów względem poprzedniego operatu', ['Kod', 'Miejsce', 'Zmiana', 'Było [Mg]', 'Jest [Mg]'],
      r.map(x => [x.kod, x.miejsce, x.rodzaj, x.bylo ? fmt(x.bylo.chw) : '–', x.rodzaj === 'usunięty' ? '–' : fmt(x.chw)]), [2, 2, 3, 2, 2])] : [];
  }
  if (id === 'odpady' && op.odpady.length) {
    const wiersze = [], pogrub = [];
    const grupy = [...op.miejsca.map(m => [`${m.ozn} – ${m.nazwa || uzup('opis miejsca')}`, odpadyMiejsca(op, m)])];
    const ujete = new Set(grupy.flatMap(g => g[1]));
    const reszta = op.odpady.filter(o => !ujete.has(o));
    if (reszta.length) grupy.push([uzup('miejsce magazynowania'), reszta]);
    let lp = 0;
    const sum = (nazwa, l, pole2 = 'chw') => { const b = l.some(o => liczba(o[pole2]) == null); return b ? uzup(nazwa) : fmt(l.reduce((a, o) => a + liczba(o[pole2]), 0)); };
    for (const [nazwa, l] of grupy) {
      if (!l.length) continue;
      pogrub.push(wiersze.length); wiersze.push([{ x: nazwa, scal: 7 }]);
      for (const o of l) wiersze.push([String(++lp), wart(o.kod, 'kod'), wart(o.nazwa, 'rodzaj'), licz(o.chw, 'masa'), licz(o.rok, 'masa'), wart(o.sposob, 'sposób'), o.palny ? etykieta('odpady', 'palny', o.palny) : uzup('palność')]);
      const pal = l.filter(o => o.palny !== 'N');
      pogrub.push(wiersze.length); wiersze.push([{ x: 'Razem, w tym palne i częściowo palne', scal: 3 }, `${sum('masy', l)} / ${l.some(o => !o.palny) ? uzup('palność') : sum('masy', pal)}`, sum('masy', l, 'rok'), '', '']);
    }
    return [tab('Tabela 1. Wykaz odpadów', ['Lp.', 'Kod', 'Rodzaj odpadu', 'Masa w jednym czasie [Mg]', 'Masa roczna [Mg]', 'Sposób magazynowania', 'Palność'], wiersze, [1, 2, 5, 2.4, 2, 3, 2], pogrub)];
  }
  if (id === 'strefy' && op.strefy.length) {
    const t = [tab('Strefy pożarowe', ['Strefa', 'Miejsca', 'Położenie', 'Powierzchnia [m²]', 'Qd [MJ/m²]'], op.strefy.map(s => {
      const p = polozenieStrefy(op, s), q = qdStrefy(op, s).q;
      return [wart(s.ozn, 'oznaczenie') + (s.nazwa ? ` – ${s.nazwa}` : ''), miejscaStrefy(op, s).map(m => m.ozn).join(', ') || uzup('miejsca'), p.nieznane ? uzup('położenie') : [p.budynek && 'w budynku', p.poza && 'poza budynkiem'].filter(Boolean).join(' i '), licz(s.pow, 'powierzchnia'), q == null ? uzup('Qd') : fmt(q, 0)];
    }), [4, 2, 2.4, 2, 2])];
    if (op.sasiedzi.length) {
      const wyn = kontrole(op).filter(k => k.przepis.startsWith('§ 19 ust. 1 '));
      t.push(tab('Odległości od sąsiednich obiektów', ['Strefa', 'Obiekt', 'Rodzaj', 'Odległość [m]', 'Ocena'], op.sasiedzi.map((x, i) => [op.strefy.find(s => s.id === x.strefa)?.ozn || uzup('strefa'), wart(x.obiekt, 'obiekt'), x.typ ? etykieta('sasiedzi', 'typ', x.typ) : uzup('rodzaj'), licz(x.odl, 'odległość'), wyn[i].stan === 'brak' ? uzup(wyn[i].opis.replace(/^Brak danych: |\.$/g, '')) : wyn[i].opis]), [1.5, 3, 2, 1.8, 5]));
    }
    return t;
  }
  if (id === 'qd') return op.strefy.map(s => {
    const q = qdStrefy(op, s), wiersze = [], pogrub = [];
    for (const g of q.grupy) {
      if (!g.skladniki.length) continue;
      pogrub.push(wiersze.length); wiersze.push([{ x: `${g.miejsce.ozn} – ${g.miejsce.nazwa || uzup('opis miejsca')}${g.pow ? ` (F = ${fmt(g.pow)} m²)` : ''}`, scal: 6 }]);
      for (const x of g.skladniki) wiersze.push([x.nazwa, x.kg == null ? uzup('masa') : fmt(x.kg), x.material || uzup('materiał'), x.udzial == null ? uzup('udział') : fmt(x.udzial), x.hc == null ? uzup('ciepło spalania') : fmt(x.hc), x.mj == null ? uzup('dane') : fmt(x.mj, 0)]);
    }
    if (q.inne.skladniki.length) {
      pogrub.push(wiersze.length); wiersze.push([{ x: 'Inne materiały palne', scal: 6 }]);
      for (const x of q.inne.skladniki) wiersze.push([x.nazwa, x.kg == null ? uzup('masa') : fmt(x.kg), '–', x.udzial == null ? uzup('udział') : fmt(x.udzial), x.hc == null ? uzup('ciepło spalania') : fmt(x.hc), x.mj == null ? uzup('dane') : fmt(x.mj, 0)]);
    }
    const kon = (n, v) => { pogrub.push(wiersze.length); wiersze.push([{ x: n, scal: 5 }, v]); };
    kon('Łączna energia [MJ]', q.obliczone == null ? uzup('dane') : fmt(q.mj, 0));
    kon('Powierzchnia strefy pożarowej F [m²]', licz(s.pow, 'powierzchnia'));
    kon(q.reczne ? 'Gęstość obciążenia ogniowego Qd obliczona z wykazu [MJ/m²]' : 'Gęstość obciążenia ogniowego Qd [MJ/m²]', q.obliczone == null ? uzup('Qd') : fmt(q.obliczone, 0));
    if (q.reczne) kon('Gęstość obciążenia ogniowego Qd przyjęta przez autora [MJ/m²]', fmt(q.q, 0));
    return tab(`Strefa pożarowa ${s.ozn}`, ['Kod odpadu lub materiał', 'Masa [kg]', 'Materiał palny', 'Część palna', 'Ciepło spalania [MJ/kg]', 'Energia [MJ]'], wiersze, [2.6, 2, 3, 1.6, 2, 2.2], pogrub);
  });
  if (id === 'klasa' && op.budynki.length) return [tab('Klasa odporności pożarowej budynków', ['Budynek', 'Powierzchnia [m²]', 'Wysokość', 'Qd [MJ/m²]', 'Klasa wymagana', 'Klasa istniejąca', 'Konstrukcja'],
    op.budynki.map(b => [wart(b.nazwa, 'budynek'), licz(b.pow, 'powierzchnia'), b.grupa ? etykieta('budynki', 'grupa', b.grupa) : uzup('wysokość'), licz(b.q, 'Qd', 0), klasaPM(liczba(b.q), b.grupa) ?? uzup('klasa'), wart(b.klasa, 'klasa'), wart(b.opis, 'konstrukcja')]), [3, 1.9, 2.2, 1.7, 1.8, 1.8, 4])];
  if (id === 'urzadzenia' && op.urzadzenia.length) return [tab('Urządzenia przeciwpożarowe', ['Urządzenie', 'Miejsce', 'Ostatni przegląd'], op.urzadzenia.map(u => [wart(u.nazwa, 'urządzenie'), wart(u.miejsce, 'miejsce'), wart(u.przeglad, 'przegląd')]), [4, 3, 2])];
  if (id === 'gasnice' && op.gasnice.length) return [tab('Gaśnice i sprzęt gaśniczy', ['Miejsce', 'Gaśnica lub sprzęt', 'Liczba [szt.]'], op.gasnice.map(u => [wart(u.miejsce, 'miejsce'), wart(u.rodzaj, 'rodzaj'), licz(u.ile, 'liczba')]), [3, 4, 2])];
  return [];
}

export function rozdzial(op, r) {
  const b = [{ t: r.nr.includes('.') ? 'h2' : 'h1', x: `${r.nr}. ${r.tytul}` }, ...naBloki(trescRozdzialu(op, r.id))];
  if (r.id === 'qd') b.splice(2, 0, { t: 'wzor' }, { t: 'p', x: 'gdzie: Qd – gęstość obciążenia ogniowego [MJ/m²], Qci – ciepło spalania materiału [MJ/kg], Gi – masa części palnej materiału [kg], F – powierzchnia strefy pożarowej [m²].' });
  const t = tabele(op, r.id);
  // Załączniki i podpis zostają na końcu dokumentu, tabele idą po tekście rozdziału.
  return [...b, ...t];
}

export const dokument = op => RODZIALY.flatMap(r => rozdzial(op, r));

export function braki(op) {
  const wynik = [], szukaj = (tekst, gdzie) => { for (const m of String(tekst).matchAll(/\[DO UZUPEŁNIENIA: ([^\]]+)\]/g)) wynik.push({ gdzie, co: m[1] }); };
  for (const id of ['numer', 'data', 'autor', 'upr']) if (!String(op.met[id] ?? '').trim()) wynik.push({ gdzie: 'Strona tytułowa', co: [...POLA.metryka, ...POLA.autor].find(p => p.id === id).nazwa.toLowerCase() });
  for (const r of RODZIALY) for (const b of rozdzial(op, r)) {
    const gdzie = `${r.nr}. ${r.tytul}`;
    if (b.t === 'tab') for (const w of b.wiersze) for (const k of w) szukaj(k?.x ?? k, `${gdzie} (tabela „${b.podpis}”)`);
    else if (b.x) szukaj(b.x, gdzie);
  }
  const licznik = new Map();
  for (const b of wynik) { const i = `${b.gdzie}|${b.co}`; licznik.set(i, { ...b, ile: (licznik.get(i)?.ile ?? 0) + 1 }); }
  return [...licznik.values()];
}
