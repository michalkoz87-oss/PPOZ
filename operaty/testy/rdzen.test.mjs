import test from 'node:test';
import assert from 'node:assert/strict';
import { fmt, liczba } from '../js/liczby.js';
import { klasaPM, qdStrefy, roznice, woda2009, woda41, zapasWody } from '../js/obliczenia.js';
import { kontrole, odleglosc19 } from '../js/kontrole.js';
import { dopasuj, nowyOperat, nowyWiersz, utworzAktualizacje } from '../js/model.js';
import { braki, dokument, nieaktualny, szablon } from '../js/tresc.js';
import { esc, nazwaPliku, plikiDocx } from '../js/docx.js';
import { przyklad } from './dane.mjs';

const stan = (op, przepis, obiekt) => kontrole(op).filter(k => k.przepis.startsWith(przepis) && (!obiekt || k.obiekt === obiekt)).map(k => k.stan);

test('liczby w zapisie polskim', () => {
  assert.equal(liczba('2 000'), 2000);
  assert.equal(liczba('1.234,5'), 1234.5);
  assert.equal(liczba('1\u00a0200,25'), 1200.25);
  for (const x of ['', 'ok. 5', '1,2,3', null, true]) assert.equal(liczba(x), null);
  assert.equal(fmt(1234567.5), '1\u00a0234\u00a0567,5');
  assert.equal(fmt(-0.0001), '0');
});

test('gęstość obciążenia ogniowego: suma, udział części palnej, niepalne poza sumą', () => {
  const op = przyklad(), [a, b] = op.strefy.map(s => qdStrefy(op, s));
  assert.equal(a.mj, 40000 * 43 + 20000 * 16);
  assert.equal(a.q, 2040000 / 1200);
  assert.equal(b.q, 5000 * 0.3 * 20 / 400);
});

test('gęstość nie jest liczona z niepełnych danych', () => {
  for (const [pole, v] of [['hc', ''], ['chw', ''], ['palny', '']]) {
    const op = przyklad(); op.odpady[0][pole] = v;
    assert.equal(qdStrefy(op, op.strefy[0]).q, null, pole);
  }
  const op = przyklad(); op.odpady[2].udzial = '';
  assert.equal(qdStrefy(op, op.strefy[1]).q, null, 'częściowo palny bez udziału');
  op.odpady[2].udzial = '30';
  assert.equal(qdStrefy(op, op.strefy[1]).q, null, 'udział spoza 0–1');
});

test('inne materiały palne i wartość przyjęta przez autora', () => {
  const op = przyklad(), s = op.strefy[1];
  op.inne.push(nowyWiersz('inne', { nazwa: 'palety', strefa: s.id, masa: '1000', hc: '18' }));
  assert.equal(qdStrefy(op, s).q, (30000 + 18000) / 400);
  s.qrecz = '900';
  assert.equal(qdStrefy(op, s).q, 900);
  assert.equal(qdStrefy(op, s).obliczone, 120);
});

test('woda: progi tabel', () => {
  assert.equal(woda41(1542, 240), 10);
  assert.equal(woda41(1700, 1200), 20);
  assert.equal(woda41(500, 2000), 10);
  assert.equal(woda41(501, 2001), 30);
  assert.equal(woda41(9000, 200), 0);
  assert.equal(woda2009(200, 500), 10);
  assert.equal(woda2009(6000, 882), 30);
  assert.equal(woda2009(4001, 5001), 60);
  assert.equal(zapasWody(20, 10), 144);
});

test('§ 19 ust. 1 i klasa odporności pożarowej', () => {
  assert.equal(odleglosc19(1000, 'ZL'), 8);
  assert.equal(odleglosc19(1001, 'ZL'), 15);
  assert.equal(odleglosc19(900, 'PM', 4001), 20);
  assert.equal(klasaPM(500, '1'), 'E');
  assert.equal(klasaPM(501, 'N'), 'D');
  assert.equal(klasaPM(5000, 'W'), 'niedopuszczalny');
});

test('kontrole: przykład', () => {
  const op = przyklad();
  assert.deepEqual(stan(op, '§ 5'), ['zgodne']);
  assert.deepEqual(stan(op, '§ 8'), ['zgodne']);
  assert.deepEqual(stan(op, '§ 11'), ['zgodne']);
  assert.deepEqual(stan(op, '§ 17'), ['zgodne']);
  assert.deepEqual(stan(op, '§ 19 ust. 1 '), ['przekroczenie']); // 1700 MJ/m², ZL: 15 m, jest 12 m
  assert.deepEqual(stan(op, '§ 41'), ['zgodne']); // brak 10 dm³/s, zapas 200 ≥ 144 m³
  op.met.zapas = '100';
  assert.deepEqual(stan(op, '§ 41'), ['przekroczenie']);
});

test('kontrole: granice i dane nieznane', () => {
  const op = przyklad(), m = op.miejsca[0], s = op.strefy[0];
  m.sekcja = '600';
  assert.deepEqual(stan(op, '§ 11'), ['przekroczenie']);
  m.drogazal = '';
  assert.deepEqual(stan(op, '§ 11'), ['brak']);
  m.drogazal = 'tak';
  assert.deepEqual(stan(op, '§ 11'), ['zgodne']);
  m.rozpietosc = '12';
  assert.deepEqual(stan(op, '§ 11'), ['brak']); // droga także wzdłuż boku przeciwległego?
  assert.deepEqual(stan(op, '§ 12'), ['przekroczenie']);
  m.wys = '5';
  assert.deepEqual(stan(op, '§ 17'), ['przekroczenie']);
  m.stabilne = 'tak';
  assert.deepEqual(stan(op, '§ 17'), ['zgodne']);
  m.wys = '6,5';
  assert.deepEqual(stan(op, '§ 17'), ['przekroczenie']);
  s.ochrona = '';
  assert.deepEqual(stan(op, '§ 17'), ['brak']);
  s.pow = '2001'; s.ochrona = 'brak';
  assert.deepEqual(stan(op, '§ 8'), ['przekroczenie']);
  s.droga2 = 'tak'; s.szer = '45';
  assert.deepEqual(stan(op, '§ 8'), ['zgodne']);
  s.szer = '46';
  assert.deepEqual(stan(op, '§ 8'), ['przekroczenie']);
});

test('§ 18: odległość musi być większa, nie równa', () => {
  const op = przyklad();
  op.miejsca[1].przekrycie = '1';
  assert.deepEqual(stan(op, '§ 18'), ['przekroczenie']);
  op.miejsca[1].przekrycie = '1,01';
  assert.deepEqual(stan(op, '§ 18'), ['zgodne']);
});

test('pusty operat: same braki, bez wyjątków i bez wyniku „zgodne”', () => {
  const op = nowyOperat();
  assert.ok(kontrole(op).every(k => k.stan === 'brak'));
  for (const t of ['miejsca', 'strefy', 'sasiedzi', 'odpady', 'ciecze', 'budynki', 'inne', 'gasnice', 'urzadzenia']) op[t].push(nowyWiersz(t));
  assert.ok(kontrole(op).every(k => k.stan !== 'zgodne' && k.stan !== 'przekroczenie'));
  assert.ok(dokument(op).length > 20);
  assert.ok(braki(op).length > 20);
});

test('powtórzone oznaczenie miejsca i miejsce spoza wykazu są zgłaszane', () => {
  const op = przyklad();
  op.miejsca[1].ozn = 'M1';
  const o = kontrole(op).filter(k => k.stan === 'przekroczenie').map(k => k.obiekt);
  assert.ok(o.includes('Oznaczenia miejsc'));
  assert.ok(o.includes('Miejsca z wykazu odpadów'));
});

test('przekroczenie trafia do wniosków, a decyzja autora zastępuje miejsce do uzupełnienia', () => {
  const op = przyklad();
  const k = kontrole(op).find(x => x.stan === 'przekroczenie');
  assert.match(szablon(op, 'wnioski'), /DO UZUPEŁNIENIA: ustalenie autora/);
  op.decyzje[k.klucz] = 'Przesunąć strefę na odległość 15 m.';
  assert.match(szablon(op, 'wnioski'), /Przesunąć strefę/);
  assert.doesNotMatch(szablon(op, 'wnioski'), /ustalenie autora/);
});

test('aktualizacja: dane przeniesione, zmiany wykazu widoczne, oryginał nietknięty', () => {
  const st = przyklad(), kopia = JSON.stringify(st), op = utworzAktualizacje(st, '2027-01-02');
  assert.equal(JSON.stringify(st), kopia);
  assert.notEqual(op.id, st.id);
  assert.deepEqual(roznice(op), []);
  op.odpady[0].chw = '30'; op.odpady.splice(1, 1);
  op.odpady.push(nowyWiersz('odpady', { kod: '19 12 04', miejsce: 'M1', chw: '1', rok: '2' }));
  assert.deepEqual(roznice(op).map(r => [r.kod, r.rodzaj]), [['15 01 02', 'zmieniona masa'], ['19 12 04', 'dodany'], ['15 01 01', 'usunięty']]);
});

test('własny tekst: ostrzeżenie po zmianie danych', () => {
  const op = przyklad();
  op.teksty.odpady = { tresc: 'Mój tekst', wzor: szablon(op, 'odpady') };
  assert.equal(nieaktualny(op, 'odpady'), false);
  op.met.laczna = '71';
  assert.equal(nieaktualny(op, 'odpady'), true);
});

test('Word: znaki specjalne i niedozwolone nie psują pliku', () => {
  assert.equal(esc('a<b & "c"\u0001'), 'a&lt;b &amp; &quot;c&quot;');
  const op = przyklad(); op.met.zaklad = 'A/B <&> "X"';
  assert.equal(nazwaPliku(op), 'Operat ppoż A B & X grudzień 2026 r.docx');
  assert.match(plikiDocx(op)['word/document.xml'], /A\/B &lt;&amp;&gt;/);
});

test('zapis: odrzucone śmieci, uzupełnione brakujące pola', () => {
  assert.throws(() => dopasuj([]));
  assert.throws(() => dopasuj({ wersja: 99 }));
  const op = dopasuj({ id: 'x', met: {}, odpady: [{ kod: '1' }] });
  assert.equal(op.odpady[0].samo, '');
  assert.deepEqual(op.strefy, []);
});

test('miejsca nie mogą mieć razem większej powierzchni niż strefa', () => {
  const op = przyklad();
  op.strefy[0].pow = '700';
  assert.ok(kontrole(op).some(k => k.przepis === 'dane strefy' && k.stan === 'przekroczenie'));
});
