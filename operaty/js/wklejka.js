// Wykaz wklejony z Excela (kolumny rozdzielone tabulatorami) → wiersze tabeli odpadów.
import { KOLUMNY, nowyWiersz } from './model.js';

// Excel ujmuje komórki z podziałem wiersza w cudzysłowy.
export function tsv(tekst) {
  const w = [[]]; let kom = '', cyt = false;
  const t = String(tekst).replace(/\r\n?/g, '\n');
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (cyt) { if (c === '"') { if (t[i + 1] === '"') { kom += '"'; i++; } else cyt = false; } else kom += c; }
    else if (c === '"' && kom === '') cyt = true;
    else if (c === '\t') { w.at(-1).push(kom); kom = ''; }
    else if (c === '\n') { w.at(-1).push(kom); kom = ''; w.push([]); }
    else kom += c;
  }
  w.at(-1).push(kom);
  return w.map(r => r.map(k => k.replace(/\s+/g, ' ').trim())).filter(r => r.some(Boolean));
}

const KOD = /^\s*(ex\s*)?\d{2}\s?\d{2}\s?\d{2}\s*\*?\s*$/i;
export const formatKodu = v => { const c = String(v).replace(/\s/g, ''); const m = c.match(/^(\d{2})(\d{2})(\d{2})(\*?)$/); return m ? `${m[1]} ${m[2]} ${m[3]}${m[4]}` : String(v).trim(); };

// Dopasowuje kolumny po nagłówkach; bez nagłówków rozpoznaje tylko kod i nazwę obok niego.
export function rozpoznaj(tekst) {
  const w = tsv(tekst);
  if (!w.length) return { kolumny: [], wiersze: [], naglowek: false };
  const ile = Math.max(...w.map(r => r.length)), pierwszy = w.findIndex(r => r.some(k => KOD.test(k)));
  const kolumny = Array(ile).fill('');
  const nag = pierwszy > 0 ? w.slice(0, pierwszy) : [];
  for (const kol of KOLUMNY.odpady) {
    for (let i = 0; i < ile; i++) {
      const n = nag.map(r => (r[i] ?? '').toLowerCase()).join(' ');
      if (!kolumny[i] && n && kol.wzor.test(n) && !(kol.id === 'nazwa' && /kod/.test(n) && !/nazwa/.test(n)) && !(kol.id === 'palny' && /cz[eę][sś][cć]/.test(n))) { kolumny[i] = kol.id; break; }
    }
  }
  if (!kolumny.includes('kod') && pierwszy >= 0) {
    const i = w[pierwszy].findIndex(k => KOD.test(k));
    kolumny[i] = 'kod';
    if (!nag.length && ile > i + 1) kolumny[i + 1] = 'nazwa';
  }
  return { kolumny, wiersze: pierwszy > 0 ? w.slice(pierwszy) : w, naglowek: pierwszy > 0 };
}

const norm = v => String(v).toLowerCase().trim();
function wartosc(id, v) {
  const t = norm(v);
  if (id === 'kod') return formatKodu(v);
  if (id === 'postac') return /^sta/.test(t) ? 'stałe' : /^ciek/.test(t) ? 'ciekłe' : '';
  if (id === 'palny') return /^(p|palny|palne|tak|t)$/.test(t) ? 'P' : /^(n|niepaln.*|nie)$/.test(t) ? 'N' : /cz[eę][sś]ciow/.test(t) || t === 'c' ? 'C' : '';
  if (id === 'samo') return /^(tak|t)$/.test(t) ? 'tak' : /^(nie|n)$/.test(t) ? 'nie' : '';
  return v;
}

// Zwraca też wartości, których nie udało się odczytać, żeby nie znikały po cichu.
export function naOdpady({ kolumny, wiersze }) {
  const odpady = [], nieodczytane = [], pominiete = [];
  const iKod = kolumny.indexOf('kod');
  for (const r of wiersze) {
    if (iKod >= 0 && !KOD.test(r[iKod] ?? '')) { pominiete.push(r.filter(Boolean).join(' ')); continue; }
    const d = {};
    kolumny.forEach((id, i) => {
      if (!id || !r[i]) return;
      d[id] = wartosc(id, r[i]);
      if (!d[id]) nieodczytane.push(`${r[iKod] ?? ''}: „${r[i]}”`);
    });
    odpady.push(nowyWiersz('odpady', d));
  }
  return { odpady, nieodczytane, pominiete };
}
