// Zapis operatów: prywatna baza aplikacji (kolekcja „operaty”), a poza Claude pamięć przeglądarki.
import { dopasuj } from './model.js';
const LS = 'kreator-operatow';

const zCzasem = (p, ms, opis) => new Promise((ok, zle) => { const t = setTimeout(() => zle(new Error(opis)), ms); p.then(v => { clearTimeout(t); ok(v); }, e => { clearTimeout(t); zle(e); }); });

export async function otworzMagazyn() {
  if (globalThis.claude?.use) {
    const db = await zCzasem(globalThis.claude.use('db'), 15000, 'Baza operatów nie odpowiada.');
    if (db) return magazynDb(db);
  }
  return magazynLokalny();
}

function magazynDb(db) {
  const wTrakcie = new Map(); // zapisy jednego operatu idą po kolei
  const znane = new Map(); // znacznik czasu wersji, którą zna to okno
  const kolejno = (id, f) => { const p = (wTrakcie.get(id) ?? Promise.resolve()).catch(() => {}).then(f); wTrakcie.set(id, p); return p; };
  return {
    rodzaj: 'baza',
    async lista() {
      const s = await zCzasem(db.collection('operaty').get(), 15000, 'Nie udało się wczytać operatów.');
      const ok = [], zle = [];
      for (const d of s.docs) { try { ok.push(dopasuj({ ...d.data(), id: d.id })); znane.set(d.id, d.data().zmieniono); } catch { zle.push(d.id); } }
      return { operaty: ok, uszkodzone: zle };
    },
    // Operat zmieniony w międzyczasie na innym urządzeniu nie zostaje nadpisany.
    zapisz: op => kolejno(op.id, async () => {
      const dok = db.doc(`operaty/${op.id}`), jest = await zCzasem(dok.get(), 15000, 'Baza operatów nie odpowiada.');
      const ostatni = znane.get(op.id);
      if (jest.exists && ostatni !== undefined && jest.data().zmieniono !== ostatni) throw new Error('Ten operat zmieniono w innym oknie. Odśwież stronę, żeby wczytać nowszą wersję.');
      const dane = JSON.parse(JSON.stringify(op));
      await zCzasem(dok.set(dane), 15000, 'Baza operatów nie odpowiada.');
      znane.set(op.id, dane.zmieniono);
    }),
    usun: id => kolejno(id, () => db.doc(`operaty/${id}`).delete()),
  };
}

export function magazynLokalny(ls = globalThis.localStorage) {
  const czytaj = () => { const t = ls.getItem(LS); return t ? JSON.parse(t) : {}; };
  return {
    rodzaj: 'przegladarka',
    async lista() {
      const ok = [], zle = [];
      for (const [id, o] of Object.entries(czytaj())) { try { ok.push(dopasuj(o)); } catch { zle.push(id); } }
      return { operaty: ok, uszkodzone: zle };
    },
    async zapisz(op) { const w = czytaj(); w[op.id] = op; ls.setItem(LS, JSON.stringify(w)); },
    async usun(id) { const w = czytaj(); delete w[id]; ls.setItem(LS, JSON.stringify(w)); },
  };
}
