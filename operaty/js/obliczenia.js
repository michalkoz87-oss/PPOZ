import { liczba, suma } from './liczby.js';

const INF = Infinity;
export const klucz = v => String(v ?? '').replace(/\s/g, '').toLowerCase();
export const niebezpieczny = kod => /\*\s*$/.test(String(kod ?? ''));
export const miejscaStrefy = (op, s) => op.miejsca.filter(m => m.strefa === s.id);
export const odpadyMiejsca = (op, m) => op.odpady.filter(o => o.miejsce && klucz(o.miejsce) === klucz(m.ozn));

// Udział części palnej: palny bez wpisu = 1 (zachowawczo), częściowo palny wymaga wpisu.
export function udzial(o) {
  const u = liczba(o.udzial);
  if (u != null) return u >= 0 && u <= 1 ? u : null;
  return String(o.udzial ?? '').trim() ? null : o.palny === 'C' ? null : 1;
}

// Składnik obciążenia ogniowego jednego odpadu.
function skladnik(o) {
  if (o.palny === 'N') return { pominiety: true };
  const braki = [];
  if (!o.palny) braki.push('palność');
  const masa = liczba(o.chw), u = udzial(o), hc = liczba(o.hc);
  if (masa == null) braki.push('masa');
  if (u == null) braki.push('część palna');
  if (hc == null) braki.push('ciepło spalania');
  const kg = masa == null ? null : suma([masa * 1000]);
  return { nazwa: o.kod || o.nazwa || 'odpad bez kodu', material: o.material, kg, udzial: u, hc, braki, mj: braki.length ? null : kg * u * hc };
}

const zloz = (skladniki, pow) => {
  const licz = skladniki.filter(s => !s.pominiety);
  const braki = licz.filter(s => s.braki.length).map(s => `${s.nazwa}: ${s.braki.join(', ')}`);
  const mj = suma(licz.filter(s => s.mj != null).map(s => s.mj));
  return { skladniki: licz, braki, mj, pow };
};

export function qdMiejsca(op, m) {
  const pow = liczba(m.pow), odpady = odpadyMiejsca(op, m);
  const w = zloz(odpady.map(skladnik), pow);
  if (!odpady.length) w.braki.push('brak odpadów przypisanych do miejsca');
  if (!(pow > 0)) w.braki.push('powierzchnia miejsca');
  w.q = w.braki.length ? null : w.mj / pow;
  return w;
}

// Qd = Σ(Qci · Gi) / F według PN-B-02852:2001.
export function qdStrefy(op, s) {
  const pow = liczba(s.pow), miejsca = miejscaStrefy(op, s);
  const grupy = miejsca.map(m => ({ miejsce: m, ...zloz(odpadyMiejsca(op, m).map(skladnik), liczba(m.pow)) }));
  const inne = zloz(op.inne.filter(i => i.strefa === s.id).map(i => {
    const kg = liczba(i.masa), hc = liczba(i.hc), u = udzial({ ...i, palny: 'P' }), braki = [];
    if (kg == null) braki.push('masa');
    if (hc == null) braki.push('ciepło spalania');
    if (u == null) braki.push('część palna');
    return { nazwa: i.nazwa || 'materiał', material: '', kg, udzial: u, hc, braki, mj: braki.length ? null : kg * u * hc };
  }), null);
  const braki = [...grupy.flatMap(g => g.braki.map(b => `${g.miejsce.ozn || 'miejsce'}, ${b}`)), ...inne.braki];
  if (!miejsca.length) braki.push('brak miejsc przypisanych do strefy');
  for (const g of grupy) if (!odpadyMiejsca(op, g.miejsce).length) braki.push(`${g.miejsce.ozn || 'miejsce'}: brak przypisanych odpadów`);
  if (!(pow > 0)) braki.push('powierzchnia strefy');
  const mj = suma([...grupy.map(g => g.mj), inne.mj]);
  const obliczone = braki.length ? null : mj / pow;
  const recz = liczba(s.qrecz);
  return { grupy, inne, braki, mj, pow, obliczone, q: recz ?? obliczone, reczne: recz != null };
}

export const przedzial = (q, progi) => { const i = progi.findIndex(p => q <= p); return i < 0 ? progi.length : i; };

// § 41 ust. 1 rozp. z 19.02.2020: strefy z odpadami stałymi poza budynkiem.
const WODA_41 = [[10, 10, 10, 20, 20], [10, 20, 20, 30, 30], [20, 20, 30, 30, 40], [20, 30, 30, 40, 40]];
export function woda41(q, pow) {
  if (!(pow > 0) || q == null) return null;
  if (pow <= 200) return 0;
  return WODA_41[przedzial(q, [500, 2000, 4000])][przedzial(pow, [500, 1000, 2000, 3000])];
}

// Tabela 2 rozp. z 24.07.2009: strefy pożarowe PM w budynkach.
const WODA_2009 = [
  [10, 10, 10, 10, 15, 15, 20], [10, 10, 10, 20, 20, 30, 30], [10, 10, 20, 20, 30, 30, 40],
  [10, 20, 20, 30, 30, 40, 40], [20, 20, 30, 30, 40, 40, 50], [20, 30, 30, 40, 40, 50, 60]];
export function woda2009(q, pow) {
  if (!(pow > 0) || q == null) return null;
  return WODA_2009[przedzial(q, [200, 500, 1000, 2000, 4000])][przedzial(pow, [500, 1000, 2000, 3000, 4000, 5000])];
}

export function polozenieStrefy(op, s) {
  const p = miejscaStrefy(op, s).map(m => m.polozenie);
  return { poza: p.includes('poza'), budynek: p.includes('budynek'), nieznane: !p.length || p.includes('') };
}

export function wodaStrefy(op, s) {
  const { q } = qdStrefy(op, s), pow = liczba(s.pow), pol = polozenieStrefy(op, s);
  if (pol.nieznane) return { ile: null, zrodlo: '' };
  const a = pol.poza ? woda41(q, pow) : -INF, b = pol.budynek ? woda2009(q, pow) : -INF;
  if (a == null || b == null) return { ile: null, zrodlo: '' };
  return a > b ? { ile: a, zrodlo: '§ 41 ust. 1 rozporządzenia [2]' } : { ile: b, zrodlo: 'tabela 2 rozporządzenia [4]' };
}

// Zapas uzupełniający: brakująca wydajność × 4 h (§ 41 ust. 3).
export const zapasWody = (wymagana, dostepna) => suma([Math.max(0, wymagana - dostepna) * 4 * 3600 / 1000]);

// Klasa odporności pożarowej budynku PM: § 223 ust. 4 WT 2026 = § 212 ust. 4 WT 2002 (wartości identyczne).
const KLASY = [['E', 'D', 'C', 'B', 'B'], ['D', 'D', 'C', 'B', 'B'], ['C', 'C', 'C', 'B', 'B'], ['B', 'B', 'B', null, null], ['A', 'A', 'A', null, null]];
export function klasaPM(q, grupa) {
  const kol = ['1', 'N', 'SW', 'W', 'WW'].indexOf(grupa);
  if (q == null || kol < 0) return null;
  return KLASY[przedzial(q, [500, 1000, 2000, 4000])][kol] ?? 'niedopuszczalny';
}

export function sumyMas(op) {
  const zbierz = (pole, filtr) => {
    const w = op.odpady.filter(filtr);
    return { suma: suma(w.map(o => liczba(o[pole]) ?? 0)), brak: w.filter(o => liczba(o[pole]) == null).length };
  };
  const palne = o => o.palny === 'P' || o.palny === 'C';
  return {
    chw: zbierz('chw', () => true), rok: zbierz('rok', () => true),
    palneChw: zbierz('chw', palne), palneStale: zbierz('chw', o => palne(o) && o.postac === 'stałe'),
    nieustalone: op.odpady.filter(o => !o.palny || (palne(o) && !o.postac)).length,
  };
}

// Zmiany wykazu względem poprzedniego operatu.
export function roznice(op) {
  if (!op.poprzedni) return [];
  const id = o => `${klucz(o.kod)}|${klucz(o.miejsce)}`;
  const grupuj = lista => {
    const m = new Map();
    for (const o of lista) {
      const g = m.get(id(o)) || { kod: o.kod, nazwa: o.nazwa, miejsce: o.miejsce, chw: [], rok: [] };
      g.chw.push(liczba(o.chw)); g.rok.push(liczba(o.rok));
      m.set(id(o), g);
    }
    for (const g of m.values()) for (const p of ['chw', 'rok']) g[p] = g[p].includes(null) ? null : suma(g[p]);
    return m;
  };
  const stare = grupuj(op.poprzedni.odpady), nowe = grupuj(op.odpady), wynik = [];
  for (const [i, n] of nowe) {
    const s = stare.get(i);
    if (!s) wynik.push({ rodzaj: 'dodany', ...n, bylo: null });
    else if (s.chw !== n.chw || s.rok !== n.rok) wynik.push({ rodzaj: 'zmieniona masa', ...n, bylo: s });
  }
  for (const [i, s] of stare) if (!nowe.has(i)) wynik.push({ rodzaj: 'usunięty', ...s, chw: null, rok: null, bylo: s });
  return wynik;
}
