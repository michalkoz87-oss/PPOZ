import { KOLUMNY, POLA, dopasuj, nazwaOperatu, nowyOperat, nowyWiersz, przeniesUstalenia, utworzAktualizacje } from './model.js';
import { fmt, liczba } from './liczby.js';
import { klasaPM, miejscaStrefy, polozenieStrefy, qdMiejsca, qdStrefy, sumyMas, wodaStrefy } from './obliczenia.js';
import { NIE_SPRAWDZA, kontrole } from './kontrole.js';
import { RODZIALY, braki, nieaktualny, rozdzial, szablon, trescRozdzialu } from './tresc.js';
import { naOdpady, rozpoznaj } from './wklejka.js';
import { odczytajPlik, zKarty } from './karta.js';
import { otworzMagazyn } from './magazyn.js';
import { docx, nazwaPliku } from './docx.js';
import { czytajDokument, podziel, zakres } from './dokumenty.js';
import { TABELE, cel, polecenie, przyjmij, sprawdz, sprzeczne, stan, zrodla } from './odczyt.js';
import { wiadomosc as szkicWiadomosci } from './wiadomosc.js';

const $ = id => document.getElementById(id);
// Tekst zawsze trafia do strony jako tekst, nigdy jako HTML.
function h(tag, atr = {}, ...dzieci) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(atr ?? {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'class') e.className = v;
    else if (k === 'value') e.value = v;
    else e.setAttribute(k, v === true ? '' : v);
  }
  e.append(...dzieci.flat(Infinity).filter(d => d != null && d !== false));
  return e;
}
const KROKI = [['zlecenie', 'Zlecenie'], ['dokumenty', 'Dokumenty klienta'], ['odpady', 'Odpady'], ['miejsca', 'Miejsca i strefy'], ['qd', 'Obciążenie ogniowe'], ['kontrole', 'Kontrole'], ['ochrona', 'Warunki ochrony'], ['operat', 'Operat']];
const STANY = { zgodne: 'Zgodne', przekroczenie: 'Przekroczenie', uwaga: 'Uwaga', brak: 'Brak danych' };

let magazyn = null, operaty = [], op = null, krok = 'zlecenie', zegar = null, brudny = false, edytowany = null;

// ---------- zapis ----------
function stanZapisu(t) { $('zapis').textContent = t; }
function zmiana() {
  brudny = true;
  op.zmieniono = new Date().toISOString();
  stanZapisu('Zapisuję…');
  clearTimeout(zegar);
  zegar = setTimeout(zapisz, 700);
  odswiez();
}
async function zapisz() {
  clearTimeout(zegar);
  if (!op || !brudny) return true;
  const o = op, znak = o.zmieniono;
  try {
    await magazyn.zapisz(o);
    if (op === o && o.zmieniono === znak) { brudny = false; stanZapisu(magazyn.rodzaj === 'baza' ? 'Zapisano' : 'Zapisano w tej przeglądarce'); }
    return true;
  } catch (e) { stanZapisu(`Nie zapisano. ${e.message || 'Spróbuję przy następnej zmianie.'}`); return false; }
}

// ---------- okna ----------
function okno(tytul, ...tresc) {
  const d = $('okno');
  d.replaceChildren(h('h3', { id: 'okno-tytul' }, tytul), ...tresc.flat());
  if (!d.open) d.showModal();
  return d;
}
const zamknij = () => $('okno').close();
const przycisk = (t, f, kl = '', inne = {}) => h('button', { type: 'button', class: kl, onclick: f, ...inne }, t);
function potwierdz(tytul, opis, akcja, f) {
  okno(tytul, h('p', {}, opis), h('div', { class: 'rzad' }, przycisk(akcja, () => { zamknij(); f(); }, 'glowny'), przycisk('Anuluj', zamknij)));
}
const informuj = (tytul, ...t) => okno(tytul, ...t.map(x => (typeof x === 'string' ? h('p', {}, x) : x)), h('div', { class: 'rzad' }, przycisk('Zamknij', zamknij, 'glowny')));

// ---------- pola ----------
function kontrolka(kol, w, idp, poZmianie) {
  const id = `${idp}-${kol.id}`, wspolne = { id, 'aria-label': kol.nazwa };
  const opcje = kol.typ === 'wybor' ? kol.opcje
    : kol.typ === 'strefa' ? [['', '–'], ...op.strefy.map(s => [s.id, s.ozn || 'bez oznaczenia'])]
      : kol.typ === 'miejsce' && op.miejsca.length ? [['', '–'], ...op.miejsca.filter(m => m.ozn).map(m => [m.ozn, m.ozn])] : null;
  if (opcje) {
    const v = w[kol.id] ?? '';
    const lista = [...opcje];
    if (v && !lista.some(o => o[0] === v)) {
      const pas = kol.typ === 'miejsce' && lista.find(o => o[0].replace(/\s/g, '').toLowerCase() === v.replace(/\s/g, '').toLowerCase());
      if (pas) pas[0] = v; else lista.push([v, kol.typ === 'strefa' ? 'usunięta strefa' : `${v} (spoza wykazu)`]);
    }
    const s = h('select', { ...wspolne, onchange: e => { w[kol.id] = e.target.value; zmiana(); poZmianie?.(kol.id); } }, lista.map(([a, b]) => h('option', { value: a }, b)));
    s.value = v;
    return s;
  }
  const zla = () => kol.typ === 'liczba' && String(w[kol.id] ?? '').trim() !== '' && liczba(w[kol.id]) == null;
  return h('input', { ...wspolne, value: w[kol.id] ?? '', inputmode: kol.typ === 'liczba' ? 'decimal' : null, autocomplete: 'off', 'aria-invalid': zla() ? 'true' : null, title: zla() ? 'Wpisz samą liczbę' : null,
    oninput: e => { w[kol.id] = e.target.value; zla() ? (e.target.setAttribute('aria-invalid', 'true'), e.target.title = 'Wpisz samą liczbę') : (e.target.removeAttribute('aria-invalid'), e.target.removeAttribute('title')); zmiana(); },
    onchange: () => poZmianie?.(kol.id) });
}
const pola = (kolumny, w, idp, po) => h('div', { class: 'pola' }, kolumny.map(k => h('label', { class: k.typ === 'dlugi' ? 'dlugi' : '' }, k.nazwa, kontrolka(k, w, idp, po))));

function edytor(tabela, { klasa = '', dodaj = 'Dodaj wiersz', dodatkowa } = {}) {
  const kol = KOLUMNY[tabela];
  const wiersz = w => h('tr', {}, kol.map(k => h('td', { 'data-l': k.nazwa, class: [k.typ === 'dlugi' ? 'dlugi' : '', k.typ === 'liczba' ? 'liczba' : ''].join(' ').trim() }, kontrolka(k, w, w.id, dodatkowa ? rysuj : null))),
    dodatkowa && h('td', { 'data-l': dodatkowa.nazwa }, dodatkowa.f(w)),
    h('td', {}, przycisk('×', () => { op[tabela] = op[tabela].filter(x => x !== w); zmiana(); rysuj(); }, 'usun', { 'aria-label': 'Usuń wiersz', title: 'Usuń wiersz' })));
  const suma = kol.reduce((a, k) => a + (k.szer ?? 1), 0);
  return h('div', { class: 'scroll' }, op[tabela].length ? h('table', { class: `edycja ${klasa}` },
    kol[0].szer && h('colgroup', {}, kol.map(k => h('col', { style: `width:${k.szer / suma * 96}%` })), h('col', { style: 'width:4%' })),
    h('thead', {}, h('tr', {}, kol.map(k => h('th', { scope: 'col' }, k.nazwa)), dodatkowa && h('th', {}, dodatkowa.nazwa), h('th', {}, ''))),
    h('tbody', {}, op[tabela].map(wiersz))) : null,
  h('p', { style: 'margin-top:10px' }, przycisk(dodaj, () => { const w = nowyWiersz(tabela); op[tabela].push(w); zmiana(); rysuj(); $(`${w.id}-${kol[0].id}`)?.focus(); }, 'maly')));
}

// Fragmenty przeliczane po każdej zmianie, bez przerysowywania pól.
let zywe = [];
const zywy = f => { const e = h('div'); const r = () => e.replaceChildren(...[f()].flat().filter(Boolean)); zywe.push(r); r(); return e; };
const odswiez = () => zywe.forEach(f => f());

const naglowek = (t, opis) => h('div', {}, h('h2', {}, t), opis && h('p', { class: 'cichy waski', style: 'margin-top:8px' }, opis));
const uwagi = (t, xs) => xs.length ? h('div', { class: 'kom' }, h('strong', {}, t), h('ul', {}, xs.map(x => h('li', {}, x)))) : null;

// ---------- kroki ----------
const EKRANY = {
  zlecenie: () => [
    naglowek('Zlecenie'),
    h('section', {}, h('h3', {}, 'Zakład i opracowanie'), pola(POLA.metryka, op.met, 'met')),
    h('section', {}, h('h3', {}, 'Właściciel'), pola(POLA.wlasciciel, op.met, 'met')),
    h('section', {}, h('h3', {}, 'Autor'), pola(POLA.autor, op.met, 'met')),
    h('section', {}, h('h3', {}, 'Karta aktualizacji'),
      op.poprzedni && h('p', { class: 'cichy' }, `Dane przeniesiono z operatu ${op.poprzedni.numer || 'bez numeru'} (${op.poprzedni.data || 'bez daty'}). Zmiany w wykazie odpadów trafią do rozdziału 1.`),
      edytor('karta', { dodaj: 'Dodaj wpis' })),
  ],
  dokumenty: ekranDokumentow,
  odpady: () => [
    naglowek('Odpady', 'Wklej wykaz z Excela albo dodaj wiersze ręcznie. Palność i samonagrzewanie ustala autor.'),
    h('div', { class: 'rzad' }, przycisk('Wklej z Excela', wklejanie, 'glowny'), op.odpady.length > 0 && przycisk('Uzupełnij puste pola', uzupelnianie), op.odpady.length > 0 && operaty.length > 1 && przycisk('Przenieś ustalenia z wcześniejszych operatów', () => {
      const n = przeniesUstalenia(op, operaty);
      if (n) { zmiana(); rysuj(); }
      informuj('Ustalenia z wcześniejszych operatów', n ? `Uzupełniono puste pola: ${n}. Dotyczy postaci, palności, materiału, części palnej, ciepła spalania i samonagrzewania. Sprawdź je przed obliczeniami.` : 'Nie znaleziono zgodnych ustaleń dla pustych pól.');
    })),
    edytor('odpady', { klasa: 'odpady', dodaj: 'Dodaj odpad' }),
    h('section', {}, h('h3', {}, 'Masy łączne z wniosku'), pola(POLA.masy, op.met, 'met')),
    zywy(() => {
      const s = sumyMas(op);
      return h('p', { class: 'licznik' }, [['odpadów', String(op.odpady.length)], ['Mg w jednym czasie', fmt(s.chw.suma)], ['Mg stałych palnych', fmt(s.palneStale.suma)], ['Mg rocznie', fmt(s.rok.suma)]].map(([n, v]) => h('span', {}, h('b', {}, v), n)));
    }),
    h('section', {}, h('h3', {}, 'Odpady ciekłe palne'), h('p', { class: 'cichy waski' }, 'Podaj objętość i temperaturę zapłonu, żeby sprawdzić progi z § 20.'), edytor('ciecze', { dodaj: 'Dodaj odpad ciekły' })),
  ],
  miejsca: () => {
    const kartaW = (tab, w, dla, tytul, dod) => {
      const kol = KOLUMNY[tab], pod = kol.filter(k => !k.dla), reszta = kol.filter(k => k.dla && dla[k.dla]);
      return h('div', { class: 'karta' },
        h('div', { class: 'rzad rozstrzal' }, h('h4', {}, tytul), przycisk('Usuń', () => potwierdz(`Usunąć ${tytul}?`, tab === 'strefy' ? 'Miejsca z tej strefy zostaną bez strefy.' : 'Odpady przypisane do miejsca zostaną w wykazie.', 'Usuń', () => { op[tab] = op[tab].filter(x => x !== w); if (tab === 'strefy') op.miejsca.forEach(m => { if (m.strefa === w.id) m.strefa = ''; }); zmiana(); rysuj(); }), 'maly')),
        dod, pola(pod, w, w.id, k => { if (['ozn', 'polozenie'].includes(k)) rysuj(); }),
        reszta.length > 0 && h('details', { open: true }, h('summary', {}, dla.poza && dla.budynek ? 'Dane do kontroli' : dla.poza ? 'Dane do kontroli poza budynkiem' : 'Dane do kontroli w budynku'), pola(reszta, w, w.id)));
    };
    return [
      naglowek('Miejsca i strefy', 'Każde miejsce należy do jednej strefy pożarowej. Strefa może obejmować kilka miejsc.'),
      h('section', {}, h('h3', {}, 'Miejsca magazynowania'),
        op.miejsca.map(m => kartaW('miejsca', m, { budynek: m.polozenie === 'budynek', poza: m.polozenie === 'poza' }, m.ozn || 'Nowe miejsce',
          h('label', { class: 'lab', style: 'max-width:320px' }, 'Strefa pożarowa', kontrolka({ id: 'strefa', nazwa: 'Strefa pożarowa', typ: 'strefa' }, m, m.id, rysuj)))),
        h('div', { class: 'rzad' }, przycisk('Dodaj miejsce', () => { const s = op.strefy.length === 1 ? op.strefy[0].id : ''; const w = nowyWiersz('miejsca', { ozn: `M${op.miejsca.length + 1}`, strefa: s }); op.miejsca.push(w); zmiana(); rysuj(); $(`${w.id}-nazwa`)?.focus(); }),
          op.miejsca.some(m => !m.strefa) && przycisk('Utwórz strefę dla każdego miejsca bez strefy', () => { for (const m of op.miejsca.filter(x => !x.strefa)) { const s = nowyWiersz('strefy', { ozn: `SP${op.strefy.length + 1}`, nazwa: m.nazwa, pow: m.pow }); op.strefy.push(s); m.strefa = s.id; } zmiana(); rysuj(); }))),
      h('section', {}, h('h3', {}, 'Strefy pożarowe'),
        op.strefy.map(s => kartaW('strefy', s, polozenieStrefy(op, s), s.ozn || 'Nowa strefa', h('p', { class: 'cichy' }, `Miejsca: ${miejscaStrefy(op, s).map(m => m.ozn || 'bez oznaczenia').join(', ') || 'brak przypisanych'}`))),
        h('div', {}, przycisk('Dodaj strefę', () => { const w = nowyWiersz('strefy', { ozn: `SP${op.strefy.length + 1}` }); op.strefy.push(w); zmiana(); rysuj(); $(`${w.id}-nazwa`)?.focus(); }))),
      h('section', {}, h('h3', {}, 'Sąsiednie obiekty'), edytor('sasiedzi', { dodaj: 'Dodaj obiekt' })),
    ];
  },
  qd: () => [
    naglowek('Obciążenie ogniowe', 'Qd to suma iloczynów masy części palnej i ciepła spalania, podzielona przez powierzchnię strefy (PN-B-02852:2001).'),
    !op.strefy.length && h('p', {}, 'Najpierw dodaj strefy pożarowe w kroku „Miejsca i strefy”.'),
    zywy(() => op.strefy.map(s => {
      const q = qdStrefy(op, s), sk = q.grupy.flatMap(g => g.skladniki.map(x => [g.miejsce.ozn, x])).concat(q.inne.skladniki.map(x => ['inne', x]));
      return h('section', { style: 'margin-bottom:32px' }, h('h3', {}, `${s.ozn || 'Strefa bez oznaczenia'}${s.nazwa ? `, ${s.nazwa}` : ''}`),
        h('p', {}, h('span', { class: 'qd' }, q.q == null ? '–' : fmt(q.q, 0)), ' MJ/m²', q.reczne ? ` (przyjęte przez autora${q.obliczone != null ? `, obliczone ${fmt(q.obliczone, 0)}` : ''})` : q.q != null ? ` = ${fmt(q.mj, 0)} MJ / ${fmt(q.pow)} m²` : ''),
        q.obliczone == null && uwagi('Do obliczenia brakuje:', q.braki),
        sk.length > 0 && h('div', { class: 'scroll' }, h('table', { class: 'wynik' }, h('thead', {}, h('tr', {}, ['Miejsce', 'Odpad lub materiał', 'Masa [kg]', 'Część palna', 'Ciepło [MJ/kg]', 'Energia [MJ]'].map((t, i) => h('th', { class: i > 1 ? 'liczba' : '' }, t)))),
          h('tbody', {}, sk.map(([m, x]) => h('tr', {}, h('td', {}, m), h('td', {}, x.nazwa + (x.material ? `, ${x.material}` : '')), [fmt(x.kg), fmt(x.udzial), fmt(x.hc), fmt(x.mj, 0)].map(v => h('td', { class: 'liczba' }, v))))))),
        q.grupy.length > 1 && h('p', { class: 'cichy' }, `W poszczególnych miejscach: ${q.grupy.map(g => { const a = qdMiejsca(op, g.miejsce).q; return `${g.miejsce.ozn} ${a == null ? 'brak danych' : `${fmt(a, 0)} MJ/m²`}`; }).join(', ')}.`));
    })),
    h('section', {}, h('h3', {}, 'Inne materiały palne w strefie'), h('p', { class: 'cichy waski' }, 'Na przykład palety, surowce, wyroby gotowe albo wyposażenie, które nie jest odpadem.'), edytor('inne', { dodaj: 'Dodaj materiał' })),
  ],
  kontrole: () => {
    const wszystkie = kontrole(op), ile = s => wszystkie.filter(k => k.stan === s).length, kolej = ['przekroczenie', 'brak', 'uwaga', 'zgodne'];
    return [
      naglowek('Kontrole', 'Aplikacja pokazuje wynik i przepis. O przekroczeniach decyduje autor, a wpisane ustalenie trafia do wniosków operatu.'),
      h('p', { class: 'licznik' }, kolej.map(s => h('span', { class: s }, h('b', {}, String(ile(s))), STANY[s].toLowerCase()))),
      [...new Set(wszystkie.map(k => k.grupa))].map(g => h('section', {}, h('h3', {}, g), h('ul', { class: 'lista' },
        wszystkie.filter(k => k.grupa === g).sort((a, b) => kolej.indexOf(a.stan) - kolej.indexOf(b.stan)).map((k, i) => h('li', {}, h('span', { class: `stan ${k.stan}` }, STANY[k.stan]),
          h('div', { class: 'opis' }, h('strong', {}, k.obiekt), k.opis, h('span', { class: 'cichy' }, ` ${k.przepis}`),
            k.stan === 'przekroczenie' && h('label', { class: 'lab', style: 'margin-top:8px' }, 'Ustalenie autora do wniosków', h('textarea', { id: `dec-${g}-${i}`, rows: 2, oninput: e => { op.decyzje[k.klucz] = e.target.value; zmiana(); } }, op.decyzje[k.klucz] ?? '')))))))),
      h('details', {}, h('summary', {}, 'Czego aplikacja nie sprawdza'), h('ul', {}, NIE_SPRAWDZA.map(x => h('li', {}, x)))),
    ];
  },
  ochrona: () => [
    naglowek('Warunki ochrony'),
    h('section', {}, h('h3', {}, 'Woda, drogi i jednostki ratownicze'), pola(POLA.woda, op.met, 'met'),
      zywy(() => op.strefy.map(s => { const w = wodaStrefy(op, s); return h('p', {}, `${s.ozn}: `, w.ile == null ? 'brak danych do ustalenia wymaganej ilości wody' : w.ile === 0 ? 'strefa do 200 m², tabela w § 41 nie określa ilości wody' : `wymagane ${w.ile} dm³/s (${w.zrodlo})`); }))),
    h('section', {}, h('h3', {}, 'Budynki'), h('p', { class: 'cichy waski' }, 'Klasa wymagana wynika z Qd i wysokości budynku PM (§ 223 ust. 4 warunków z 2026 r., te same wartości co § 212 ust. 4 warunków z 2002 r.).'),
      edytor('budynki', { dodaj: 'Dodaj budynek', dodatkowa: { nazwa: 'Klasa wymagana', f: b => klasaPM(liczba(b.q), b.grupa) ?? '–' } })),
    h('section', {}, h('h3', {}, 'Urządzenia przeciwpożarowe'), edytor('urzadzenia', { dodaj: 'Dodaj urządzenie' })),
    h('section', {}, h('h3', {}, 'Gaśnice i sprzęt'), edytor('gasnice', { dodaj: 'Dodaj gaśnicę lub sprzęt' })),
  ],
  operat: () => {
    const b = braki(op), ileW = r => b.filter(x => x.gdzie.startsWith(`${r.nr}. `)).reduce((a, x) => a + x.ile, 0), razem = b.reduce((a, x) => a + x.ile, 0);
    return [
      naglowek('Operat', 'Tekst powstaje z danych. Każdy rozdział można poprawić. W dokumencie Word braki są zaznaczone na żółto.'),
      h('div', { class: 'rzad' }, przycisk('Pobierz Word', () => pobierz(nazwaPliku(op), docx(op), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'), 'glowny'), przycisk('Pobierz kopię danych', kopia)),
      h('p', { class: 'cichy waski' }, 'Przy otwarciu Word zapyta o aktualizację pól. Wybierz „Tak”, żeby uzupełnić numery stron w spisie treści.'),
      razem ? h('details', {}, h('summary', {}, `Do uzupełnienia: ${razem}`), h('ul', {}, b.map(x => h('li', {}, `${x.co}${x.ile > 1 ? ` (${x.ile} razy)` : ''}. `, h('span', { class: 'cichy' }, x.gdzie))))) : h('p', { class: 'zgodne' }, 'Wszystkie pola są uzupełnione.'),
      RODZIALY.map(r => {
        const wl = op.teksty[r.id] != null, st = nieaktualny(op, r.id), n = ileW(r);
        return h('section', { id: `r-${r.id}`, style: 'border-top:1px solid var(--linia);padding-top:18px' },
          h('div', { class: 'rzad rozstrzal' }, h('h3', {}, `${r.nr}. ${r.tytul}`), edytowany !== r.id && przycisk('Popraw tekst', () => { edytowany = r.id; rysuj(); $('edytor')?.focus(); }, 'maly', { 'aria-label': `Popraw tekst: ${r.tytul}` })),
          (n > 0 || wl) && h('p', { class: 'cichy' }, [n > 0 && `Do uzupełnienia: ${n}.`, wl && 'Tekst poprawiony przez autora.'].filter(Boolean).join(' ')),
          st && h('div', { class: 'kom' }, h('span', {}, 'Dane zmieniły się po poprawieniu tego tekstu. Sprawdź, czy liczby są aktualne.'), h('div', { class: 'rzad' }, przycisk('Tekst jest aktualny', () => { op.teksty[r.id].wzor = szablon(op, r.id); zmiana(); rysuj(); }, 'maly'), przycisk('Pokaż tekst z danych', () => informuj('Tekst z aktualnych danych', podglad([...szablon(op, r.id).split('\n').map(x => ({ t: 'p', x }))])), 'maly'))),
          edytowany === r.id ? edycjaTekstu(r) : podglad(rozdzial(op, r).slice(1)));
      }),
    ];
  },
};

function edycjaTekstu(r) {
  const t = h('textarea', { id: 'edytor', rows: 14, 'aria-label': r.tytul }, trescRozdzialu(op, r.id));
  const kon = () => { edytowany = null; rysuj(); $(`r-${r.id}`)?.scrollIntoView({ block: 'start' }); };
  return h('div', { class: 'lab' }, t, h('p', { class: 'cichy' }, 'Każdy wiersz to osobny akapit. „- ” na początku tworzy punkt listy, „1. ” numer, a „## ” śródtytuł. Tabele dodają się same.'),
    h('div', { class: 'rzad' }, przycisk('Zapisz tekst', () => { const wz = szablon(op, r.id); if (t.value === wz) delete op.teksty[r.id]; else op.teksty[r.id] = { tresc: t.value, wzor: wz }; zmiana(); kon(); }, 'glowny'), przycisk('Anuluj', kon),
      op.teksty[r.id] != null && przycisk('Przywróć tekst z danych', () => potwierdz('Przywrócić tekst z danych?', 'Poprawiony tekst tego rozdziału zostanie usunięty.', 'Przywróć', () => { delete op.teksty[r.id]; zmiana(); kon(); }))));
}

const zaznacz = t => String(t ?? '').split(/(\[DO [^\]]*\])/).filter(Boolean).map(c => (c.startsWith('[DO ') ? h('mark', {}, c) : c));
function podglad(bloki) {
  const w = [];
  for (const b of bloki) {
    if (b.t === 'li' || b.t === 'nr') {
      const tag = b.t === 'li' ? 'UL' : 'OL';
      if (w.at(-1)?.tagName !== tag) w.push(h(tag.toLowerCase()));
      w.at(-1).append(h('li', {}, zaznacz(b.x)));
    } else if (b.t === 'h3') w.push(h('h4', {}, b.x));
    else if (b.t === 'p') w.push(h('p', {}, zaznacz(b.x)));
    else if (b.t === 'wzor') w.push(h('p', {}, 'Qd = Σ(Qci · Gi) / F'));
    else if (b.t === 'tab') w.push(h('div', { class: 'scroll' }, h('strong', {}, b.podpis), h('table', { class: 'wynik' }, h('thead', {}, h('tr', {}, b.naglowki.map(n => h('th', {}, n)))), h('tbody', {}, b.wiersze.map((r, i) => h('tr', { class: b.pogrub.includes(i) ? 'grupa' : '' }, r.map(k => h('td', { colspan: k?.scal ?? null }, zaznacz(k?.x ?? k)))))))));
  }
  return h('div', { class: 'podglad' }, w);
}

// ---------- wklejanie i uzupełnianie ----------
function wklejanie() {
  const pole = h('textarea', { id: 'wklejka', rows: 7, placeholder: 'Zaznacz tabelę w Excelu razem z nagłówkami, skopiuj i wklej tutaj' }), wyn = h('div', { style: 'display:grid;gap:12px' });
  let r = null;
  const pokaz = () => {
    r = rozpoznaj(pole.value);
    if (!r.wiersze.length) return wyn.replaceChildren();
    const opcje = [['', 'pomiń'], ...KOLUMNY.odpady.map(k => [k.id, k.nazwa])];
    wyn.replaceChildren(h('p', {}, `Rozpoznano wierszy: ${r.wiersze.length}. Sprawdź znaczenie kolumn.`),
      h('div', { class: 'scroll', style: 'max-height:40vh;overflow:auto' }, h('table', { class: 'wynik' }, h('thead', {}, h('tr', {}, r.kolumny.map((k, i) => { const s = h('select', { id: `kol-${i}`, 'aria-label': `Kolumna ${i + 1}`, style: 'min-width:150px', onchange: e => { r.kolumny[i] = e.target.value; } }, opcje.map(([a, b]) => h('option', { value: a }, b))); s.value = k; return h('th', {}, s); }))),
        h('tbody', {}, r.wiersze.slice(0, 6).map(w => h('tr', {}, r.kolumny.map((_, i) => h('td', {}, w[i] ?? ''))))))),
      h('div', { class: 'rzad' }, przycisk('Dodaj do wykazu', () => wstaw(false), 'glowny'), op.odpady.length > 0 && przycisk('Zastąp cały wykaz', () => wstaw(true))));
  };
  const wstaw = zastap => {
    const uz = r.kolumny.filter(Boolean);
    if (!uz.includes('kod')) return void wyn.prepend(h('p', { class: 'przekroczenie' }, 'Wskaż kolumnę z kodem odpadu.'));
    if (new Set(uz).size !== uz.length) return void wyn.prepend(h('p', { class: 'przekroczenie' }, 'Dwie kolumny mają to samo znaczenie. Zostaw jedną.'));
    const w = naOdpady(r);
    if (zastap) op.odpady = w.odpady; else op.odpady.push(...w.odpady);
    zmiana(); rysuj();
    informuj('Wykaz wklejony', `Dodano odpadów: ${w.odpady.length}.`, ...[uwagi('Pominięte wiersze bez kodu odpadu', w.pominiete), uwagi('Wartości, których nie odczytano (pola zostały puste)', w.nieodczytane)].filter(Boolean));
  };
  pole.addEventListener('input', pokaz);
  okno('Wklej wykaz z Excela', pole, wyn, h('div', {}, przycisk('Anuluj', zamknij)));
}

function uzupelnianie() {
  const kol = KOLUMNY.odpady.filter(k => ['postac', 'palny', 'miejsce', 'sposob', 'material', 'udzial', 'hc', 'samo'].includes(k.id));
  const w = {}, miejsce = h('div'), ile = h('p', { class: 'cichy' });
  const s = h('select', { id: 'uz-kol', onchange: () => ustaw() }, kol.map(k => h('option', { value: k.id }, k.nazwa)));
  let pole;
  const puste = () => op.odpady.filter(o => !String(o[s.value]).trim());
  const ustaw = () => { const k = kol.find(x => x.id === s.value); pole = kontrolka({ ...k }, w[k.id] ? w : Object.assign(w, { [k.id]: '' }), 'uz'); miejsce.replaceChildren(h('label', { class: 'lab' }, 'Wartość', pole)); ile.textContent = `Puste pola w tej kolumnie: ${puste().length}.`; };
  ustaw();
  okno('Uzupełnij puste pola', h('p', {}, 'Ta sama wartość trafi do wszystkich pustych pól wybranej kolumny. Wypełnionych pól to nie zmieni.'), h('label', { class: 'lab' }, 'Kolumna', s), miejsce, ile,
    h('div', { class: 'rzad' }, przycisk('Uzupełnij', () => { const v = pole.value.trim(); if (!v) return pole.focus(); puste().forEach(o => { o[s.value] = v; }); zmiana(); zamknij(); rysuj(); }, 'glowny'), przycisk('Anuluj', zamknij)));
}

// ---------- dokumenty klienta ----------
let pytaj = null; // funkcja pytająca Claude albo null, gdy w tym widoku jej nie ma
let obrazow = 0;
globalThis.claude?.use?.('sample').then(async f => {
  pytaj = f;
  if (f) obrazow = Math.min(4, (await f.limits().catch(() => null))?.images?.maxCount ?? 0);
  if (op && krok === 'dokumenty') rysuj();
}, () => {});

// Propozycje czekają tylko do zamknięcia strony; w operacie zapisują się dopiero przyjęte wartości.
let odczyt = null;
const nowyOdczyt = () => ({ op: op.id, dok: null, czesci: [], pominiete: [], nr: 0, prop: [], odrzucone: [], wybrane: new Set(), trwa: null, blad: '' });
const BLEDY = {
  not_granted: 'Claude nie ma zgody na działanie w tej aplikacji. Odśwież stronę i zezwól, żeby czytać dokumenty.', rate_limited: 'Limit zapytań do Claude został wyczerpany. Spróbuj później.',
  invalid_json: 'Odpowiedź była niepełna. Podzieliłem tę część na mniejsze, spróbuj ponownie.', refused: 'Claude nie odczytał tej części dokumentu.', session_expired: 'Zaloguj się ponownie do Claude.',
  image_rejected: 'Nie udało się odczytać obrazu strony.', images_unavailable: 'W tym widoku nie można czytać skanów.', sampling_disabled: 'Claude jest niedostępny na tym koncie.', prompt_too_large: 'Ta część dokumentu jest za długa.',
};

async function wybierzDokument(e) {
  const f = e.target.files[0], o = odczyt;
  e.target.value = '';
  if (!f) return;
  o.blad = ''; o.trwa = { opis: `Otwieram ${f.name}…` }; rysuj();
  try {
    const dok = await czytajDokument(f), p = podziel(dok.strony, { obrazow });
    o.dok = dok; o.czesci = p.czesci; o.pominiete = p.pominiete; o.nr = 0;
  } catch (x) { o.dok = null; o.czesci = []; o.blad = `${f.name}: ${x.message}`; }
  o.trwa = null;
  if (odczyt === o && op?.id === o.op && krok === 'dokumenty') rysuj();
}

async function czytajCzesc() {
  const o = odczyt, c = o.czesci[o.nr], ctl = new AbortController();
  o.blad = ''; o.trwa = { opis: `Claude czyta: ${o.dok.nazwa}, ${zakres(c)}…`, ctl }; rysuj();
  try {
    const images = c.rodzaj === 'obraz' ? await Promise.all(c.strony.map(s => s.obraz())) : undefined;
    const odp = await pytaj.json(polecenie(c), { signal: ctl.signal, modelTier: 'default', ...(images && { images }) });
    const w = sprawdz(odp, c, o.dok.nazwa);
    for (const p of w.propozycje) if (!o.prop.some(x => cel(x) === cel(p) && x.wartosc === p.wartosc)) o.prop.push(p);
    o.odrzucone.push(...w.odrzucone);
    o.nr++;
    o.puste = !w.propozycje.length && !w.odrzucone.length;
  } catch (x) {
    if (x?.code !== 'cancelled') o.blad = BLEDY[x?.code] ?? (x instanceof Error ? x.message : 'Połączenie z Claude zostało przerwane. Spróbuj ponownie.');
    if (x?.code === 'invalid_json') {
      const pol = c.rodzaj === 'obraz' ? null : podziel(c.strony.map(({ calosc, ...s }) => s), { limit: Math.ceil(c.ile / 2) + 1 }).czesci.map(k => ({ ...k, strony: k.strony.map(s => ({ ...s, calosc: c.strony.find(z => z.nr === s.nr).calosc })) }));
      if (pol?.length > 1) o.czesci.splice(o.nr, 1, ...pol); else o.blad = 'Odpowiedź była niepełna. Spróbuj ponownie.';
    }
  }
  o.trwa = null;
  if (odczyt === o && op?.id === o.op && krok === 'dokumenty') rysuj();
}

function propozycjeWidok(o) {
  const oceny = o.prop.map(p => ({ p, ...stan(op, p), spor: sprzeczne(p, o.prop) })), widoczne = oceny.filter(x => x.stan === 'nowe' || x.stan === 'rozne'), zgodne = oceny.filter(x => x.stan === 'zgodne').length;
  const wiele = oceny.filter(x => x.stan === 'wiele');
  const pewne = x => x.stan === 'nowe' && !x.spor && !x.p.uwagi.length;
  const zaznacz1 = (p, tak) => { if (!tak) return o.wybrane.delete(p.id); for (const x of o.prop) if (x !== p && cel(x) === cel(p)) o.wybrane.delete(x.id); o.wybrane.add(p.id); };
  const grupy = new Map();
  for (const x of widoczne) { const k = `${x.p.tabela ?? 'met'}|${x.p.grupa}`; grupy.set(k, [...(grupy.get(k) ?? []), x]); }
  const ile = widoczne.filter(x => o.wybrane.has(x.p.id)).length;
  const przyjecie = () => {
    const d = new Date().toLocaleDateString('pl-PL'), n = przyjmij(op, widoczne.filter(x => o.wybrane.has(x.p.id)).map(x => x.p), d);
    o.wybrane.clear(); zmiana(); rysuj(); stanZapisu(`Przyjęto wartości: ${n}. Zapisuję…`);
  };
  return h('section', {}, h('h3', {}, 'Propozycje do zatwierdzenia'),
    h('p', { class: 'cichy waski' }, 'Cytaty z tekstu program odszukał w dokumencie, a cytaty ze skanów trzeba porównać samemu. Do operatu trafi tylko to, co zaznaczysz.', zgodne > 0 && ` Zgodnych z operatem i pominiętych: ${zgodne}.`),
    widoczne.length > 0 && h('div', { class: 'rzad' }, przycisk(`Przyjmij zaznaczone (${ile})`, przyjecie, 'glowny', { id: 'przyjmij', disabled: !ile }),
      widoczne.some(pewne) && przycisk('Zaznacz nowe bez uwag', () => { widoczne.filter(pewne).forEach(x => zaznacz1(x.p, true)); rysuj(); }, '', { id: 'zaznacz-nowe' }), ile > 0 && przycisk('Odznacz', () => { o.wybrane.clear(); rysuj(); }, '', { id: 'odznacz' })),
    !widoczne.length && h('p', {}, 'Nie ma nowych propozycji.'),
    h('ul', { class: 'lista' }, [...grupy.values()].map(xs => {
      const { p, nowyWiersz: nowy } = xs[0], cytaty = [...new Map(xs.map(x => [`${x.p.dok}|${x.p.cytat}`, x.p])).values()];
      return h('li', {}, h('div', { class: 'opis prop' }, h('strong', {}, p.tabela ? `${TABELE[p.tabela]}: ${p.nazwaGrupy}${nowy ? ' (nowy wiersz)' : ''}` : 'Dane zakładu i opracowania'),
        h('div', { class: 'wartosci' }, xs.map(x => h('label', { class: x.stan === 'rozne' || x.spor ? 'inna' : '' }, h('input', { type: 'checkbox', id: x.p.id, checked: o.wybrane.has(x.p.id), onchange: e => { zaznacz1(x.p, e.target.checked); rysuj(); } }),
          h('span', {}, `${x.p.etykieta}: `, h('b', {}, x.p.tekst), h('small', {}, [x.stan === 'rozne' && `w operacie jest: ${x.obecna}`, x.spor && 'dokumenty podają różne wartości', ...x.p.uwagi].filter(Boolean).join('; ')))))),
        cytaty.map(c => h('p', { class: 'cichy cytat' }, `„${c.cytat}” – ${c.dok}, ${c.strona}`))));
    })),
    uwagi('Ten kod jest w kilku miejscach, a dokument nie podaje miejsca. Wpisz te wartości ręcznie:', wiele.map(x => `${x.p.nazwaGrupy}, ${x.p.etykieta}: ${x.p.tekst} („${x.p.cytat}”)`)),
    o.odrzucone.length > 0 && h('details', {}, h('summary', {}, `Odrzucone odczyty: ${o.odrzucone.length}`), h('ul', {}, o.odrzucone.map(x => h('li', {}, `${x.co}. Powód: ${x.powod}. `, x.cytat && h('span', { class: 'cichy' }, `„${x.cytat}” – ${x.dok}`))))));
}

function ekranDokumentow() {
  if (odczyt?.op !== op.id) { odczyt?.trwa?.ctl?.abort(); odczyt = nowyOdczyt(); }
  const o = odczyt, c = o.czesci[o.nr], skad = zrodla(op);
  return [
    naglowek('Dokumenty klienta', 'Claude odczytuje dane z wniosku, wykazu odpadów albo poprzedniego operatu. Każda wartość ma cytat i czeka na Twoje zatwierdzenie.'),
    h('section', {}, h('h3', {}, 'Odczyt danych'),
      pytaj ? h('p', { class: 'cichy waski' }, 'PDF, DOCX, XLSX, TXT albo zdjęcie. Treść dokumentu trafia do Claude na Twoim koncie. Aplikacja nie zapisuje pliku, a odczyt zużywa Twój limit.') : h('p', { class: 'waski' }, 'Odczyt dokumentów działa tylko po otwarciu aplikacji w Claude. Wykaz odpadów można wkleić z Excela w kroku „Odpady”.'),
      pytaj && !o.trwa && h('div', { class: 'rzad' }, h('label', { class: 'plik' }, o.dok ? 'Wybierz inny dokument' : 'Wybierz dokument', h('input', { type: 'file', id: 'dokument', accept: '.pdf,.docx,.xlsx,.xlsm,.txt,.csv,.jpg,.jpeg,.png,.webp', onchange: wybierzDokument })),
        c && przycisk(o.czesci.length > 1 ? `Czytaj część ${o.nr + 1} z ${o.czesci.length}` : 'Odczytaj dane', czytajCzesc, 'glowny', { id: 'czytaj' })),
      o.trwa && h('div', { class: 'rzad', role: 'status' }, h('p', {}, o.trwa.opis), o.trwa.ctl && przycisk('Zatrzymaj', () => o.trwa?.ctl.abort(), '', { id: 'zatrzymaj' })),
      o.dok && !o.trwa && h('p', {}, `${o.dok.nazwa}: `, c ? `do odczytania ${zakres(c)}.` : o.czesci.length ? `odczytano ${o.czesci.length > 1 ? 'wszystkie części' : 'cały dokument'}.` : 'nie ma stron, które można odczytać.', o.puste && ' W ostatniej części nie znaleziono danych do operatu.'),
      o.blad && h('p', { class: 'przekroczenie', role: 'alert' }, o.blad),
      !o.trwa && uwagi('Strony bez tekstu, których nie odczytam:', o.pominiete)),
    (o.prop.length > 0 || o.odrzucone.length > 0) && propozycjeWidok(o),
    skad.length > 0 && h('details', {}, h('summary', {}, `Skąd pochodzą przyjęte dane: ${skad.length}`), h('ul', {}, skad.map(z => h('li', {}, `${z.co}. `, h('span', { class: 'cichy' }, `„${z.cytat}” – ${z.dok}, ${z.strona}, przyjęto ${z.kiedy}`))))),
    h('section', {}, h('h3', {}, 'Wiadomość do klienta o brakach'), h('p', { class: 'cichy waski' }, 'Szkic powstaje z pustych pól. Aplikacja go nie wysyła. O palność i samonagrzewanie klient nie jest pytany, bo ustala je autor.'), h('div', {}, przycisk('Przygotuj wiadomość', oknoWiadomosci))),
  ];
}

function oknoWiadomosci() {
  const w = szkicWiadomosci(op), info = h('p', { role: 'status', class: 'cichy' });
  if (!w.ile) return informuj('Wiadomość do klienta', 'Nie ma pustych pól, o które trzeba zapytać klienta.');
  const temat = h('input', { id: 'w-temat', value: w.temat }), tresc = h('textarea', { id: 'w-tresc', rows: 16 }, w.tresc);
  const kopiuj = async (pole, co) => { try { await navigator.clipboard.writeText(pole.value); info.textContent = `Skopiowano ${co}.`; } catch { pole.focus(); pole.select(); info.textContent = 'Tekst jest zaznaczony. Skopiuj go skrótem Ctrl+C.'; } };
  okno('Wiadomość do klienta', h('p', {}, 'Popraw treść, skopiuj ją i wyślij ze swojej poczty. Szkic nie jest zapisywany w operacie.'), h('label', { class: 'lab' }, 'Temat', temat), h('label', { class: 'lab' }, 'Treść', tresc), info,
    h('div', { class: 'rzad' }, przycisk('Kopiuj treść', () => kopiuj(tresc, 'treść'), 'glowny'), przycisk('Kopiuj temat', () => kopiuj(temat, 'temat')), przycisk('Zamknij', zamknij)));
}

// ---------- pliki ----------
async function pobierz(nazwa, dane, typ) {
  try {
    if (globalThis.claude?.use) {
      const d = await globalThis.claude.use('downloads');
      if (!d) return void informuj('Nie można pobrać pliku', 'Ta aplikacja Claude nie pozwala teraz na pobieranie. Otwórz kreator w przeglądarce.');
      await d.save({ filename: nazwa, data: new Blob([dane], { type: typ }) });
    } else {
      const u = URL.createObjectURL(new Blob([dane], { type: typ })), a = h('a', { href: u, download: nazwa });
      document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 10000);
    }
  } catch (e) { informuj('Plik nie został pobrany', e?.message || 'Pobieranie przerwano.'); }
}
const kopia = () => pobierz(nazwaPliku(op).replace(/\.docx$/, '.json'), JSON.stringify(op, null, 1), 'application/json');

async function wczytaj(e) {
  const f = e.target.files[0];
  e.target.value = '';
  if (!f) return;
  try {
    const d = await odczytajPlik(await f.text());
    if (d.metryka) { const k = zKarty(d); await otworz(k.op, true); if (k.uwagi.length) informuj('Karta zlecenia wczytana', uwagi('Do sprawdzenia', k.uwagi)); }
    else {
      const n = dopasuj(d);
      if (operaty.some(o => o.id === n.id)) n.id = nowyOperat().id; // kopia nie nadpisuje istniejącego operatu
      await otworz(n, true);
    }
  } catch (x) { informuj('Nie udało się wczytać pliku', x instanceof SyntaxError || x?.name === 'InvalidCharacterError' ? 'Plik nie jest kartą zlecenia ani kopią danych operatu.' : x.message); }
}

// ---------- lista operatów ----------
let uszkodzone = [];
function lista() {
  op = null; edytowany = null; zywe = [];
  $('kroki').hidden = true; $('do-listy').hidden = true; $('tytul').textContent = 'Kreator operatów';
  stanZapisu(magazyn?.rodzaj === 'przegladarka' ? 'Dane tylko w tej przeglądarce' : '');
  const p = operaty.slice().sort((a, b) => String(b.zmieniono).localeCompare(String(a.zmieniono)));
  $('tresc').replaceChildren(naglowek('Operaty przeciwpożarowe', 'Od wykazu odpadów, przez obliczenia i kontrole, do dokumentu Word.'),
    h('div', { class: 'rzad' }, przycisk('Nowy operat', () => otworz(nowyOperat(), true), 'glowny'), h('label', { class: 'plik' }, 'Wczytaj kartę zlecenia lub kopię', h('input', { type: 'file', id: 'plik', accept: '.json,.b64,.txt', onchange: wczytaj }))),
    ...[uszkodzone.length > 0 && uwagi('Nie udało się odczytać zapisanych operatów', uszkodzone)].filter(Boolean),
    p.length ? h('ul', { class: 'lista' }, p.map(o => h('li', {}, h('div', { class: 'opis' }, h('strong', {}, nazwaOperatu(o)), h('span', { class: 'cichy' }, [o.met.numer, o.met.data, o.tryb === 'aktualizacja' && 'aktualizacja', o.zmieniono && `zmieniono ${new Date(o.zmieniono).toLocaleString('pl-PL', { dateStyle: 'medium', timeStyle: 'short' })}`].filter(Boolean).join(', '))),
      przycisk('Otwórz', () => otworz(o), 'glowny'), przycisk('Utwórz aktualizację', () => { const d = new Date(); otworz(utworzAktualizacje(o, `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`), true); }),
      przycisk('Usuń', () => potwierdz(`Usunąć operat ${nazwaOperatu(o)}?`, 'Usuniętego operatu nie da się przywrócić.', 'Usuń operat', async () => { try { await magazyn.usun(o.id); operaty = operaty.filter(x => x !== o); lista(); } catch (e) { informuj('Nie usunięto operatu', e.message); } })))))
      : h('p', { class: 'cichy' }, 'Nie ma jeszcze żadnego operatu.'));
}
async function otworz(o, nowy = false) {
  if (nowy) operaty.push(o);
  op = o; krok = 'zlecenie'; edytowany = null; brudny = false; stanZapisu('');
  if (nowy) zmiana();
  rysuj(); scrollTo(0, 0);
}
function idz(k) { krok = k; edytowany = null; rysuj(); scrollTo(0, 0); }

function rysuj() {
  const fok = document.activeElement?.id;
  zywe = [];
  $('do-listy').hidden = false; $('tytul').textContent = nazwaOperatu(op);
  const nav = $('kroki'); nav.hidden = false;
  nav.replaceChildren(h('ol', {}, KROKI.map(([k, n]) => h('li', {}, przycisk(n, () => idz(k), '', { id: `krok-${k}`, 'aria-current': k === krok ? 'step' : null })))));
  const i = KROKI.findIndex(k => k[0] === krok);
  $('tresc').replaceChildren(...EKRANY[krok]().flat(Infinity).filter(Boolean), h('div', { class: 'rzad' }, i > 0 && przycisk(`Wstecz: ${KROKI[i - 1][1]}`, () => idz(KROKI[i - 1][0])), i < KROKI.length - 1 && przycisk(`Dalej: ${KROKI[i + 1][1]}`, () => idz(KROKI[i + 1][0]), 'glowny')));
  if (fok) $(fok)?.focus({ preventScroll: true });
  const akt = $(`krok-${krok}`); nav.scrollLeft = akt.offsetLeft - nav.clientWidth / 2 + akt.offsetWidth / 2;
}
$('do-listy').addEventListener('click', async () => { if (await zapisz()) lista(); else potwierdz('Wyjść bez zapisania?', 'Ostatnich zmian nie udało się zapisać. Pobierz kopię danych albo spróbuj ponownie za chwilę.', 'Wyjdź', lista); });
addEventListener('visibilitychange', () => { if (document.hidden) zapisz(); });

async function start(stan) {
  try {
    magazyn = await otworzMagazyn();
    ({ operaty, uszkodzone } = await magazyn.lista());
  } catch (e) {
    $('tresc').replaceChildren(naglowek('Nie wczytano operatów', e.message), h('div', {}, przycisk('Spróbuj ponownie', () => start(stan), 'glowny')));
    return;
  }
  // Po nowej wersji strony wraca otwarty operat razem ze zmianami, których nie zdążył zapisać.
  const byl = stan?.id && operaty.find(o => o.id === stan.id);
  if (stan?.op) {
    const o = dopasuj(stan.op);
    operaty = [...operaty.filter(x => x.id !== o.id), o];
    op = o; krok = stan.krok; rysuj(); zmiana();
  } else if (byl) { op = byl; krok = stan.krok; rysuj(); } else return lista();
  if (stan.edytowany) { edytowany = stan.edytowany; rysuj(); $('edytor').value = stan.tekst; }
}
const hot = globalThis.claude?.hot;
hot?.snapshot?.(() => (op ? { id: op.id, krok, op: brudny ? JSON.parse(JSON.stringify(op)) : null, edytowany, tekst: $('edytor')?.value } : {}));
hot?.ready ? hot.ready(start) : start(hot?.data ?? {});
