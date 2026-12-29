import test from 'node:test';
import assert from 'node:assert/strict';
import { gzipSync } from 'node:zlib';
import { formatKodu, naOdpady, rozpoznaj, tsv } from '../js/wklejka.js';
import { odczytajPlik, zKarty } from '../js/karta.js';
import { magazynLokalny, otworzMagazyn } from '../js/magazyn.js';
import { przeniesUstalenia } from '../js/model.js';
import { przyklad } from './dane.mjs';

test('wklejka: nagłówki, polskie liczby, komórki z podziałem wiersza', () => {
  const r = rozpoznaj('Lp.\tKod odpadu\tRodzaj odpadu\t"Maks. masa\nw jednym czasie"\tMasa roczna\tMiejsce\tPalność\n1\t150102\t"Opakowania\nz tworzyw"\t1,5\t20\tM1\tpalny\n2\t16 01 07*\tFiltry\t2 000\t\tM2\tczęściowo palny\n\tRazem\t\t3\t\t\t');
  assert.deepEqual(r.kolumny, ['', 'kod', 'nazwa', 'chw', 'rok', 'miejsce', 'palny']);
  const { odpady, pominiete, nieodczytane } = naOdpady(r);
  assert.deepEqual(odpady.map(o => [o.kod, o.nazwa, o.chw, o.palny]), [['15 01 02', 'Opakowania z tworzyw', '1,5', 'P'], ['16 01 07*', 'Filtry', '2 000', 'C']]);
  assert.deepEqual(pominiete, ['Razem 3']);
  assert.deepEqual(nieodczytane, []);
});
test('wklejka: bez nagłówków rozpoznany tylko kod i nazwa; nieczytelna palność zgłoszona', () => {
  assert.deepEqual(rozpoznaj('15 01 01\tPapier\t5').kolumny, ['kod', 'nazwa', '']);
  const x = naOdpady({ kolumny: ['kod', 'palny'], wiersze: [['15 01 01', 'może']] });
  assert.equal(x.odpady[0].palny, '');
  assert.deepEqual(x.nieodczytane, ['15 01 01: „może”']);
  assert.equal(formatKodu('170411*'), '17 04 11*');
  assert.deepEqual(tsv(''), []);
});

const w = (klucz, dane, inne = {}) => ({ klucz, dane, zrodlo: 'P', dokument: 'D01', stan: 'otrzymano', warianty: [], ...inne });
const karta = {
  metryka: { rodzaj: 'operat', tryb: 'nowe', zaklad: 'Test', adres: 'Testowa 1', kontrahent: 'Test sp. z o.o.' },
  pozycje: {
    'odpady.masa_laczna_chwilowa': { stan: 'otrzymano', wartosc: 12000, jednostka: 'kg' },
    'odpady.masa_laczna_roczna': { stan: 'sprzeczne', wartosc: 5, jednostka: 'Mg' },
    'odpady.wykaz': { stan: 'otrzymano', wiersze: [w(['15 01 01', 'M1'], { kod: '15 01 01', postac: 'stałe', palne: 'P', masa_chwilowa: 1.5, miejsce: 'M1' }), w(['15 01 02', 'M1'], { kod: '15 01 02', masa_chwilowa: 1, miejsce: 'M1' }, { stan: 'sprzeczne', warianty: [{ dane: { masa_chwilowa: 1 } }, { dane: { masa_chwilowa: 2 } }] }), w(['x'], {}, { stan: 'nie_dotyczy' })] },
    'miejsca.wykaz': { stan: 'otrzymano', wiersze: [w(['M1'], { oznaczenie: 'M1', polozenie: 'poza_budynkiem', powierzchnia: 100, grupa_tworzywa: false })] },
  },
};
test('karta zlecenia: jednostki, sprzeczności zostają puste i opisane', () => {
  const { op, uwagi } = zKarty(karta);
  assert.equal(op.met.laczna, '12');
  assert.equal(op.met.roczna, '');
  assert.equal(op.odpady.length, 2);
  assert.equal(op.odpady[0].chw, '1,5');
  assert.equal(op.odpady[1].chw, '');
  assert.equal(op.miejsca[0].polozenie, 'poza');
  assert.equal(op.strefy[0].tworzywa, 'nie');
  assert.equal(op.miejsca[0].strefa, op.strefy[0].id);
  assert.ok(uwagi.some(u => u.includes('masa_laczna_roczna')) && uwagi.some(u => u.includes('masa_chwilowa')));
  assert.throws(() => zKarty({ metryka: { rodzaj: 'ozw' } }));
});
test('karta spakowana z Dropboxa', async () => {
  assert.deepEqual(await odczytajPlik(gzipSync(JSON.stringify(karta)).toString('base64')), karta);
});
test('magazyn w przeglądarce', async () => {
  const d = {}, m = magazynLokalny({ getItem: k => d[k] ?? null, setItem: (k, v) => { d[k] = v; } }), op = przyklad();
  await m.zapisz(op);
  assert.equal((await m.lista()).operaty[0].id, op.id);
  await m.usun(op.id);
  assert.equal((await m.lista()).operaty.length, 0);
});

test('ustalenia z wcześniejszych operatów: tylko puste pola i tylko zgodne wartości', () => {
  const a = przyklad(), b = przyklad(), op = przyklad();
  b.odpady[1].hc = '17';
  for (const o of op.odpady) o.hc = '';
  op.odpady[0].material = 'inny';
  assert.equal(przeniesUstalenia(op, [a, b, op]), 2);
  assert.deepEqual(op.odpady.map(o => o.hc), ['43', '', '20', '']);
  assert.equal(op.odpady[0].material, 'inny');
});
test('magazyn w bazie: nowsza wersja z innego okna nie jest nadpisywana', async () => {
  const dane = new Map();
  const db = { collection: () => ({ get: async () => ({ docs: [...dane].map(([id, d]) => ({ id, data: () => d })) }) }), doc: s => { const id = s.split('/')[1]; return { get: async () => ({ exists: dane.has(id), data: () => dane.get(id) }), set: async d => { dane.set(id, d); }, delete: async () => { dane.delete(id); } }; } };
  globalThis.claude = { use: async () => db };
  try {
    const op = przyklad(); op.zmieniono = '1';
    const m1 = await otworzMagazyn(); await m1.zapisz(op);
    const m2 = await otworzMagazyn(); const drugi = (await m2.lista()).operaty[0];
    op.zmieniono = '2'; await m1.zapisz(op);
    drugi.zmieniono = '3'; await assert.rejects(m2.zapisz(drugi), /innym oknie/);
    assert.equal(dane.get(op.id).zmieniono, '2');
  } finally { delete globalThis.claude; }
});
