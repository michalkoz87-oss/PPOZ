import test from 'node:test';
import assert from 'node:assert/strict';
import { czytajDokument, podziel, tekstWord } from '../js/dokumenty.js';
import { polecenie, przyjmij, sprawdz, sprzeczne, stan, zrodla } from '../js/odczyt.js';
import { pytania, wiadomosc } from '../js/wiadomosc.js';
import { docx } from '../js/docx.js';
import { dopasuj, nowyOperat, nowyWiersz, utworzAktualizacje } from '../js/model.js';
import { przyklad } from './dane.mjs';
import { xlsx } from './pliki.mjs';

const TEKST = 'Zakład: Przykładowy Recykling\nNIP: 000-000-00-00\n15 01 02 | Opakowania z tworzyw | 12 500 | 100\n15 01 01 | Papier | 8\nMiejsce M1 ma powierzchnię 1 200 m2.\nDziałka 5/2.';
const czesc = (t = TEKST) => ({ rodzaj: 'tekst', strony: [{ nr: 3, etykieta: 'strona 3', tekst: t }] });
const jedna = (p, t) => sprawdz({ pola: [p] }, czesc(t), 'a.pdf');
const odpad = (dane, cytat, jednostki) => sprawdz({ wiersze: [{ tabela: 'odpady', dane, jednostki, strona: 3, cytat }] }, czesc(), 'a.pdf');

test('Excel: kolumny z odstępem, liczby, daty, tekst łączony', async () => {
  const d = await czytajDokument(new File([xlsx()], 'Wykaz.XLSX'));
  assert.equal(d.strony[0].etykieta, 'arkusz „Wykaz”');
  assert.equal(d.strony[0].tekst, 'Kod |  | Masa [kg]\n15 01 01 | Papier & tektura | 12500,1 | 2025-12-31');
});
test('Word: własny dokument daje się odczytać, usunięty tekst znika', async () => {
  const d = await czytajDokument(new File([docx(przyklad())], 'operat.docx'));
  assert.match(d.strony[0].tekst, /15 01 02 \| Opakowania z tworzyw sztucznych \|/);
  assert.equal(tekstWord('<w:p><w:r><w:t>A</w:t></w:r><w:del><w:delText>B</w:delText></w:del><w:tbl><w:tr><w:tc><w:p><w:r><w:t>1</w:t></w:r></w:p></w:tc><w:tc><w:p><w:t>2</w:t></w:p></w:tc></w:tr></w:tbl></w:p>'), 'A1 | 2 |');
});
test('nieobsługiwany albo uszkodzony plik ma czytelny błąd', async () => {
  await assert.rejects(czytajDokument(new File(['x'], 'a.doc')), /\.docx/);
  await assert.rejects(czytajDokument(new File(['x'], 'a.docx')), /uszkodzony/);
  await assert.rejects(czytajDokument(new File(['x'], 'a.dwg')), /Obsługiwane/);
});
test('podział nie gubi tekstu, skany idą osobno albo są zgłoszone', () => {
  const t = Array.from({ length: 50 }, (_, i) => `wiersz ${i}`).join('\n'), s = [{ nr: 1, etykieta: 's1', tekst: t }, { nr: 2, etykieta: 's2', tekst: '', obraz: 1 }, { nr: 3, etykieta: 's3', tekst: '', obraz: 1 }, { nr: 4, etykieta: 's4', tekst: 'k' }];
  const a = podziel(s, { limit: 100, obrazow: 1 });
  assert.equal(a.czesci.filter(c => c.rodzaj === 'tekst').flatMap(c => c.strony).filter(x => x.nr === 1).map(x => x.tekst).join('\n'), t);
  assert.ok(a.czesci.every(c => c.rodzaj === 'obraz' || c.ile <= 100));
  assert.equal(a.czesci.filter(c => c.rodzaj === 'obraz').length, 2);
  assert.deepEqual(podziel(s).pominiete, ['s2', 's3']);
});
test('polecenie zawiera dokument i strony, nie pyta o numer operatu', () => {
  const p = polecenie(czesc());
  assert.match(p, /strona nr 3/); assert.ok(p.includes(TEKST)); assert.ok(!/^numer:/m.test(p)); assert.ok(!p.includes('undefined'));
});

test('cytat musi być w dokumencie, a wartość w cytacie', () => {
  assert.equal(jedna({ id: 'nip', wartosc: '000-000-00-00', strona: 3, cytat: 'NIP:  000–000-00-00' }).propozycje.length, 1);
  assert.match(jedna({ id: 'nip', wartosc: '000-000-00-00', cytat: 'NIP zakładu 000-000-00-00' }).odrzucone[0].powod, /cytatu nie ma/);
  assert.match(jedna({ id: 'nip', wartosc: '111-111-11-11', cytat: 'NIP: 000-000-00-00' }).odrzucone[0].powod, /wartości nie ma/);
  assert.match(odpad({ kod: '15 01 01', chw: '80' }, '15 01 01 | Papier | 8').odrzucone[0].powod, /wartości nie ma/);
  assert.match(odpad({ kod: '15 01 01', chw: '2 500' }, '15 01 02 | Opakowania z tworzyw | 12 500 | 100').odrzucone[0].powod, /„15 01 01”/);
  const u = chw => odpad({ kod: '15 01 02', chw }, '15 01 02 | Opakowania z tworzyw | 12 500 | 100', { chw: 'Mg' }).propozycje.find(p => p.pole === 'chw').uwagi.join();
  assert.match(u('500'), /większej liczby/); assert.equal(u('100'), ''); assert.equal(u('12 500'), '');
});
test('jednostki: kg na Mg, nieznana odrzucona, brak jednostki z uwagą', () => {
  const c = '15 01 02 | Opakowania z tworzyw | 12 500 | 100', chw = (j, w = '12 500') => odpad({ kod: '150102', chw: w }, c, { chw: j });
  assert.equal(chw('kg').propozycje.find(p => p.pole === 'chw').wartosc, '12,5');
  assert.match(chw('kg').propozycje.find(p => p.pole === 'chw').uwagi[0], /przeliczono/);
  assert.match(chw('m³').odrzucone[0].powod, /m³ zamiast Mg/);
  assert.match(chw('').propozycje.find(p => p.pole === 'chw').uwagi[0], /nie podaje jednostki/);
});
test('odpowiedź o złym kształcie nie psuje odczytu', () => {
  assert.throws(() => sprawdz(null, czesc(), 'a'));
  assert.equal(sprawdz({ pola: 'x', wiersze: [null, { tabela: 'constructor' }, { tabela: 'odpady', dane: null }] }, czesc(), 'a').odrzucone.length, 3);
  assert.equal(jedna({ id: 'qrecz', wartosc: '1' }).odrzucone.length, 1);
  assert.match(sprawdz({ wiersze: [{ tabela: 'miejsca', dane: { ozn: 'M1', polozenie: 'plac' }, cytat: 'Miejsce M1' }] }, czesc(), 'a').odrzucone[0].powod, /spoza listy/);
});

test('przyjęcie: nowy wiersz, uzupełnienie, źródło, drugi raz zgodne', () => {
  const op = nowyOperat(), { propozycje: p } = odpad({ kod: '15 01 02', chw: '12 500' }, '15 01 02 | Opakowania z tworzyw | 12 500 | 100', { chw: 'kg' });
  assert.equal(stan(op, p[0]).nowyWiersz, true);
  assert.equal(przyjmij(op, p.filter(x => x.pole === 'chw'), 'dziś'), 1);
  assert.deepEqual([op.odpady.length, op.odpady[0].kod, op.odpady[0].chw, op.odpady[0].nazwa], [1, '15 01 02', '12,5', '']);
  assert.ok(p.every(x => stan(op, x).stan === 'zgodne'));
  assert.match(zrodla(op)[0].co, /15 01 02: masa w jednym czasie/);
  assert.deepEqual(dopasuj(JSON.parse(JSON.stringify(op))).zrodla, op.zrodla);
  assert.deepEqual(utworzAktualizacje(op, 'x').zrodla, {});
});
test('inna wartość w operacie i sprzeczne dokumenty są pokazane', () => {
  const op = nowyOperat(); op.met.nip = '1';
  const a = jedna({ id: 'nip', wartosc: '000-000-00-00', cytat: 'NIP: 000-000-00-00' }).propozycje[0], b = jedna({ id: 'nip', wartosc: '222', cytat: 'NIP 222' }, 'NIP 222').propozycje[0];
  assert.deepEqual([stan(op, a).stan, stan(op, a).obecna], ['rozne', '1']);
  assert.ok(sprzeczne(a, [a, b])); assert.equal(op.met.nip, '1');
});
test('ten sam kod w dwóch miejscach: wiersze się nie mieszają', () => {
  const t = '15 01 02 | M1 | 10\n15 01 02 | M2 | 20\n15 01 02 razem 30', w = (d, cytat) => ({ tabela: 'odpady', dane: { kod: '15 01 02', ...d }, jednostki: { chw: 'Mg' }, cytat });
  const { propozycje: p } = sprawdz({ wiersze: [w({ miejsce: 'M1', chw: '10' }, '15 01 02 | M1 | 10'), w({ miejsce: 'M2', chw: '20' }, '15 01 02 | M2 | 20'), w({ chw: '30' }, '15 01 02 razem 30')] }, czesc(t), 'a');
  const op = nowyOperat(); op.odpady.push(nowyWiersz('odpady', { kod: '150102' }));
  przyjmij(op, p.filter(x => x.pole === 'chw' && x.kl.miejsce), 'dziś');
  assert.deepEqual(op.odpady.map(o => [o.miejsce, o.chw]), [['M1', '10'], ['M2', '20']]);
  const r = p.find(x => x.wartosc === '30');
  assert.equal(stan(op, r).stan, 'wiele'); assert.equal(przyjmij(op, [r], 'dziś'), 0);
});
test('ocena autora i skan są oznaczone', () => {
  assert.ok(odpad({ kod: '15 01 01', palny: 'P' }, '15 01 01 | Papier | 8').propozycje.find(p => p.pole === 'palny').uwagi.includes('ustala autor'));
  const s = sprawdz({ pola: [{ id: 'nip', wartosc: '1', strona: 9, cytat: 'NIP 1' }] }, { rodzaj: 'obraz', strony: [{ nr: 9, etykieta: 'strona 9' }] }, 'a').propozycje[0];
  assert.match(s.uwagi.join(), /ze skanu/); assert.equal(s.strona, 'strona 9');
});

test('wiadomość: tylko braki, bez pytań o palność i bez żargonu', () => {
  const op = przyklad(); op.odpady[0].chw = ''; op.odpady[1].palny = ''; op.odpady[2].samo = '';
  const w = wiadomosc(op);
  assert.match(w.tresc, /masa magazynowana w tym samym czasie, w Mg: 15 01 02 \(M1\)\n/);
  assert.ok(!/paln|samonagrz|Qd|ciepł/i.test(w.tresc)); assert.ok(!w.tresc.includes('undefined'));
  assert.ok(!/działek i obręb/.test(w.tresc)); assert.match(w.temat, /Przykładowy Recykling/);
  assert.ok(pytania(nowyOperat()).some(g => /wykaz wszystkich odpadów/.test(g.punkty.join())));
});
