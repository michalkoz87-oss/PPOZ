// Wczytanie karty zlecenia (zlecenie.json albo .json.gz.b64) z programu `opracowania`.
// Wartości sprzecznych między dokumentami nie przenosi: zostają puste i trafiają do uwag.
import { nowyOperat, nowyWiersz } from './model.js';
import { fmt, liczba } from './liczby.js';
import { klucz } from './obliczenia.js';

export async function odczytajPlik(tekst) {
  const t = String(tekst).trim();
  if (t.startsWith('{')) return JSON.parse(t);
  const b = Uint8Array.from(atob(t.replace(/\s/g, '')), c => c.charCodeAt(0));
  const s = new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'));
  return JSON.parse(await new Response(s).text());
}

const tn = v => (v === true ? 'tak' : v === false ? 'nie' : /^(tak|nie)$/i.test(v ?? '') ? v.toLowerCase() : '');
const txt = v => (v == null ? '' : typeof v === 'number' ? fmt(v).replace(/\u00a0/g, '') : String(v));
const wyb = (v, mapa) => mapa[String(v ?? '').toLowerCase().replace(/\s+/g, '_')] ?? '';

export function zKarty(karta) {
  if (karta?.metryka?.rodzaj !== 'operat') throw new Error('To nie jest karta zlecenia operatu.');
  const op = nowyOperat(), uwagi = [], P = karta.pozycje ?? {}, M = karta.metryka;
  const poz = id => { const r = P[id]; if (!r || r.stan === 'brak' || r.stan === 'nie_dotyczy') return ''; if (r.stan === 'sprzeczne') { uwagi.push(`${id}: wartości sprzeczne w karcie, pole zostało puste`); return ''; } return r.wartosc ?? ''; };
  const wiersze = id => {
    const r = P[id];
    if (!r || r.stan === 'nie_dotyczy') return [];
    return (r.wiersze ?? []).filter(w => {
      if (w.niejednoznaczny) uwagi.push(`${id}: pominięto wiersz bez rozstrzygniętego miejsca (${(w.klucz ?? []).join(' ')})`);
      return w.stan !== 'nie_dotyczy' && !w.niejednoznaczny;
    }).map(w => {
      const d = { ...w.dane };
      if (w.stan === 'sprzeczne') {
        const sprz = Object.keys(d).filter(k => { const v = new Set((w.warianty ?? []).map(x => x.dane?.[k]).filter(x => x != null).map(String)); return v.size > 1; });
        for (const k of sprz) d[k] = null;
        uwagi.push(`${id}, wiersz ${(w.klucz ?? []).join(' ')}: sprzeczne dane (${sprz.join(', ') || 'do sprawdzenia'})`);
      }
      return d;
    });
  };
  const masa = id => { const v = poz(id), j = P[id]?.jednostka; if (v === '') return ''; const l = liczba(v); if (l != null && j === 'kg') return txt(l / 1000); if (j && j !== 'Mg' && j !== 't') { uwagi.push(`${id}: jednostka ${j}, pole zostało puste`); return ''; } return txt(v); };
  Object.assign(op.met, { zaklad: M.zaklad ?? '', adres: M.adres ?? '', wl_nazwa: M.kontrahent ?? '', autor: txt(poz('uzytkownik.autor')), laczna: masa('odpady.masa_laczna_chwilowa'), roczna: masa('odpady.masa_laczna_roczna'), wymiary: masa('odpady.masa_max_z_wymiarow'), pojemnosc: masa('odpady.pojemnosc_calkowita') });
  op.tryb = M.tryb === 'aktualizacja' ? 'aktualizacja' : 'nowy';
  for (const o of wiersze('odpady.wykaz')) op.odpady.push(nowyWiersz('odpady', { kod: txt(o.kod), nazwa: txt(o.nazwa), postac: wyb(o.postac, { stałe: 'stałe', stale: 'stałe', ciekłe: 'ciekłe', ciekle: 'ciekłe' }), palny: wyb(o.palne, { p: 'P', palne: 'P', n: 'N', niepalne: 'N' }), chw: txt(o.masa_chwilowa), rok: txt(o.masa_roczna), miejsce: txt(o.miejsce), sposob: txt(o.sposob), samo: tn(o.samonagrzewanie) }));
  const strefaM = new Map();
  for (const m of wiersze('miejsca.wykaz')) {
    // Karta nie zna stref: każde miejsce dostaje własną, autor może je połączyć.
    const s = nowyWiersz('strefy', { ozn: `SP${op.strefy.length + 1}`, nazwa: txt(m.oznaczenie), pow: txt(m.powierzchnia), ochrona: wyb(m.ochrona, { brak: 'brak', polstale: 'polstale', półstałe: 'polstale', stale_samoczynne: 'stale', stałe_samoczynne: 'stale' }), tworzywa: tn(m.grupa_tworzywa), droga2: tn(m.droga_pozarowa_dwustronna), szer: txt(m.szerokosc_strefy), woda41: tn(m.woda_par41), granica: txt(m.odleglosc_granica), sciana: tn(m.sciana_od_granicy), las: txt(m.odleglosc_las) });
    op.strefy.push(s);
    strefaM.set(klucz(m.oznaczenie), s.id);
    op.miejsca.push(nowyWiersz('miejsca', { ozn: txt(m.oznaczenie), nazwa: txt(m.nazwa ?? m.opis), polozenie: wyb(m.polozenie, { budynek: 'budynek', poza_budynkiem: 'poza' }), pow: txt(m.powierzchnia), sposob: wyb(m.sposob, { stosy: 'stosy', pryzmy: 'pryzmy', kontenery: 'kontenery', big_bag: 'big_bag', inne: 'inne' }), wys: txt(m.wysokosc_skladowania), objetosc: txt(m.objetosc_odpadow), przekrycie: txt(m.odleglosc_od_przekrycia), kondygnacja: txt(m.kondygnacja), sekcja: txt(m.sekcja_max_powierzchnia), rozpietosc: txt(m.rozpietosc_sekcji), dwaboki: tn(m.dostep_z_dwoch_bokow), drogazal: tn(m.droga_wzdluz_zaladunku), drogaprz: tn(m.droga_przeciwlegly_bok), oddzielenie: wyb(m.oddzielenie, { sciana: 'sciana', ściana: 'sciana', pas: 'pas' }), pas: txt(m.szerokosc_pasa), kontenery: tn(m.kontenery_stalowe), stabilne: tn(m.stabilne_skupisko), strefa: s.id }));
  }
  for (const x of wiersze('miejsca.sasiedztwo')) op.sasiedzi.push(nowyWiersz('sasiedzi', { strefa: strefaM.get(klucz(x.miejsce)) ?? '', obiekt: txt(x.obiekt), typ: wyb(x.typ, { zl: 'ZL', in: 'IN', pm: 'PM', strefa_odpadow: 'odpady' }), q: txt(x.q), odl: txt(x.odleglosc) }));
  if (op.strefy.length) uwagi.push('Każde miejsce dostało własną strefę pożarową. Połącz je, jeżeli tworzą jedną strefę.');
  return { op, uwagi };
}
