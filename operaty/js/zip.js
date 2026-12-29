// Minimalny zapis ZIP bez kompresji; plik Word jest archiwum ZIP.
const TAB = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
export const crc32 = b => { let c = ~0; for (const x of b) c = TAB[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };

export function zip(pliki) {
  const enc = new TextEncoder(), czesci = [], spis = [];
  let poz = 0;
  const liczby = (...ps) => { const d = new DataView(new ArrayBuffer(ps.reduce((a, p) => a + p[0], 0))); let i = 0; for (const [n, v] of ps) { n === 2 ? d.setUint16(i, v, true) : d.setUint32(i, v, true); i += n; } return new Uint8Array(d.buffer); };
  for (const [nazwa, tresc] of Object.entries(pliki)) {
    const n = enc.encode(nazwa), b = typeof tresc === 'string' ? enc.encode(tresc) : tresc;
    // Flaga 0x800: nazwy w UTF-8. Data stała (1.01.2026), żeby ten sam operat dawał ten sam plik.
    const wsp = [[2, 0x800], [2, 0], [2, 0], [2, 0x5c21], [4, crc32(b)], [4, b.length], [4, b.length], [2, n.length], [2, 0]];
    czesci.push(liczby([4, 0x04034b50], [2, 20], ...wsp), n, b);
    spis.push(liczby([4, 0x02014b50], [2, 20], [2, 20], ...wsp, [2, 0], [2, 0], [2, 0], [4, 0], [4, poz]), n);
    poz += 30 + n.length + b.length;
  }
  const dl = spis.reduce((a, x) => a + x.length, 0), ile = Object.keys(pliki).length;
  const wszystko = [...czesci, ...spis, liczby([4, 0x06054b50], [2, 0], [2, 0], [2, ile], [2, ile], [4, dl], [4, poz], [2, 0])];
  const out = new Uint8Array(wszystko.reduce((a, x) => a + x.length, 0));
  let i = 0;
  for (const x of wszystko) { out.set(x, i); i += x.length; }
  return out;
}
