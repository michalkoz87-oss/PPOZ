// Tekst z dokumentów klienta (PDF, Word, Excel, tekst) z podziałem na strony albo arkusze.
// Plik jest czytany w przeglądarce; strony bez tekstu (skany) dają obraz zamiast tekstu.
export async function rozpakuj(bufor) {
  const b = new Uint8Array(bufor), d = new DataView(b.buffer, b.byteOffset, b.byteLength);
  let k = b.length - 22;
  while (k >= 0 && d.getUint32(k, true) !== 0x06054b50) k--;
  if (k < 0) throw new Error('Plik jest uszkodzony albo zabezpieczony hasłem.');
  const wpisy = new Map();
  let p = d.getUint32(k + 16, true);
  for (let i = d.getUint16(k + 10, true); i > 0; i--) {
    if (d.getUint32(p, true) !== 0x02014b50) throw new Error('Plik jest uszkodzony.');
    const n = d.getUint16(p + 28, true);
    wpisy.set(new TextDecoder().decode(b.subarray(p + 46, p + 46 + n)), { metoda: d.getUint16(p + 10, true), rozmiar: d.getUint32(p + 20, true), gdzie: d.getUint32(p + 42, true) });
    p += 46 + n + d.getUint16(p + 30, true) + d.getUint16(p + 32, true);
  }
  return {
    nazwy: [...wpisy.keys()],
    async tekst(nazwa) {
      const w = wpisy.get(nazwa);
      if (!w) return null;
      const od = w.gdzie + 30 + d.getUint16(w.gdzie + 26, true) + d.getUint16(w.gdzie + 28, true), dane = b.subarray(od, od + w.rozmiar);
      if (w.metoda === 0) return new TextDecoder().decode(dane);
      if (w.metoda !== 8) throw new Error('Nieobsługiwany sposób kompresji pliku.');
      return new Response(new Blob([dane]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
    },
  };
}

const ENC = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
const odkoduj = t => t.replace(/&(#x[\da-f]+|#\d+|\w+);/gi, (c, e) => (e[0] === '#' ? String.fromCodePoint(/^#x/i.test(e) ? parseInt(e.slice(2), 16) : Number(e.slice(1))) : ENC[e] ?? c));
const atr = (t, n) => { const m = t.match(new RegExp(`(?:^|\\s)${n}="([^"]*)"`)); return m ? odkoduj(m[1]) : null; };

// Tekst usunięty w trybie śledzenia zmian (w:delText) jest pomijany.
export function tekstWord(xml) {
  let t = '', kom = 0;
  for (const m of xml.matchAll(/<w:t(?:\s[^>]*)?>([^<]*)<\/w:t>|<w:tab\/>|<w:br(?:\s[^>]*)?\/>|<w:tc[ >]|<\/w:tc>|<\/w:tr>|<\/w:p>/g)) {
    if (m[1] != null) t += odkoduj(m[1]);
    else if (m[0].startsWith('<w:tc')) kom++;
    else if (m[0] === '</w:tc>') { kom--; t = `${t.trimEnd()} | `; }
    else if (m[0] === '</w:tr>') t += '\n';
    else if (m[0] === '</w:p>') t += kom ? ' ' : '\n';
    else t += ' ';
  }
  return t.replace(/[ \t]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
}

const dzien = n => new Date(Math.round((n - 25569) * 864e5)).toISOString().slice(0, 10);
async function arkusze(zip) {
  const teksty = [...((await zip.tekst('xl/sharedStrings.xml')) ?? '').matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m => [...m[1].replace(/<rPh[\s\S]*?<\/rPh>/g, '').matchAll(/<t(?:\s[^>]*)?>([^<]*)<\/t>/g)].map(x => odkoduj(x[1])).join(''));
  const style = (await zip.tekst('xl/styles.xml')) ?? '';
  const formaty = new Map([...style.matchAll(/<numFmt\s([^>]*)\/>/g)].map(m => [atr(m[1], 'numFmtId'), atr(m[1], 'formatCode') ?? '']));
  const daty = [...(style.match(/<cellXfs[\s\S]*?<\/cellXfs>/)?.[0] ?? '').matchAll(/<xf\s([^>]*)>/g)].map(m => { const f = atr(m[1], 'numFmtId'), n = Number(f); return (n >= 14 && n <= 17) || n === 22 || /[dy]/i.test((formaty.get(f) ?? '').replace(/"[^"]*"|\[[^\]]*\]|\\./g, '')); });
  const cele = new Map([...((await zip.tekst('xl/_rels/workbook.xml.rels')) ?? '').matchAll(/<Relationship\s([^>]*)\/?>/g)].map(m => [atr(m[1], 'Id'), atr(m[1], 'Target')]));
  const strony = [];
  for (const m of ((await zip.tekst('xl/workbook.xml')) ?? '').matchAll(/<sheet\s([^>]*)\/?>/g)) {
    const cel = cele.get(atr(m[1], 'r:id')) ?? '', xml = await zip.tekst(cel.startsWith('/') ? cel.slice(1) : `xl/${cel}`);
    if (!xml) continue;
    const wiersze = [];
    for (const r of xml.matchAll(/<row[\s>][\s\S]*?<\/row>/g)) {
      const kom = [];
      for (const c of r[0].matchAll(/<c(\s[^>]*?)?(?:\/>|>([\s\S]*?)<\/c>)/g)) {
        const a = c[1] ?? '', w = c[2] ?? '', typ = atr(a, 't'), v = w.match(/<v(?:\s[^>]*)?>([^<]*)<\/v>/)?.[1];
        const kol = (atr(a, 'r') ?? '').replace(/\d/g, ''), i = kol ? [...kol].reduce((s, z) => s * 26 + z.charCodeAt(0) - 64, 0) - 1 : kom.length;
        let x = '';
        if (typ === 's') x = teksty[Number(v)] ?? '';
        else if (typ === 'inlineStr') x = [...w.matchAll(/<t(?:\s[^>]*)?>([^<]*)<\/t>/g)].map(z => odkoduj(z[1])).join('');
        else if (typ === 'b') x = v === '1' ? 'tak' : 'nie';
        else if (typ === 'str' || typ === 'e') x = odkoduj(v ?? '');
        else if (v != null) x = daty[Number(atr(a, 's') ?? 0)] ? dzien(Number(v)) : String(Number(Number(v).toPrecision(12))).replace('.', ',');
        while (kom.length < i) kom.push('');
        kom[i] = x.replace(/\s+/g, ' ').trim();
      }
      if (kom.some(Boolean)) wiersze.push(kom.join(' | '));
    }
    strony.push({ nr: strony.length + 1, etykieta: `arkusz „${atr(m[1], 'name')}”`, tekst: wiersze.join('\n') });
  }
  return strony;
}

async function pdf(bufor) {
  // Moduł roboczy wczytany wprost: strona nie musi uruchamiać osobnego wątku z innego adresu.
  const [lib, praca] = await Promise.all([import('../biblioteki/pdfjs/pdf.js'), import('../biblioteki/pdfjs/pdf.worker.js')]);
  globalThis.pdfjsWorker = praca;
  let d;
  try { d = await lib.getDocument({ data: new Uint8Array(bufor), isEvalSupported: false }).promise; } catch (e) { throw new Error(e?.name === 'PasswordException' ? 'Plik PDF jest zabezpieczony hasłem.' : 'Nie udało się otworzyć pliku PDF.'); }
  const strony = [];
  for (let nr = 1; nr <= d.numPages; nr++) {
    const s = await d.getPage(nr), t = (await s.getTextContent()).items.map(x => x.str + (x.hasEOL ? '\n' : '')).join('').replace(/[ \t]+/g, ' ').trim();
    const skan = t.replace(/\s/g, '').length < 25;
    strony.push({ nr, etykieta: `strona ${nr}`, tekst: skan ? '' : t, obraz: skan ? async () => {
      const w = s.getViewport({ scale: 1 }), v = s.getViewport({ scale: 1600 / Math.max(w.width, w.height) }), c = document.createElement('canvas');
      c.width = Math.round(v.width); c.height = Math.round(v.height);
      await s.render({ canvasContext: c.getContext('2d'), viewport: v }).promise;
      return new Promise((ok, zle) => c.toBlob(o => (o ? ok(o) : zle(new Error(`Nie udało się odczytać strony ${nr}.`))), 'image/jpeg', 0.88));
    } : null });
  }
  return strony;
}

export async function czytajDokument(plik) {
  const roz = plik.name.toLowerCase().match(/\.([a-z]+)$/)?.[1] ?? '';
  let strony;
  if (roz === 'pdf') strony = await pdf(await plik.arrayBuffer());
  else if (roz === 'docx') { const x = await (await rozpakuj(await plik.arrayBuffer())).tekst('word/document.xml'); if (!x) throw new Error('To nie jest dokument Word.'); strony = [{ nr: 1, etykieta: 'dokument', tekst: tekstWord(x) }]; }
  else if (roz === 'xlsx' || roz === 'xlsm') strony = await arkusze(await rozpakuj(await plik.arrayBuffer()));
  else if (['txt', 'csv', 'md'].includes(roz)) {
    const b = await plik.arrayBuffer();
    let t; try { t = new TextDecoder('utf-8', { fatal: true }).decode(b); } catch { t = new TextDecoder('windows-1250').decode(b); }
    strony = [{ nr: 1, etykieta: 'dokument', tekst: t.trim() }];
  } else if (['jpg', 'jpeg', 'png', 'webp'].includes(roz)) strony = [{ nr: 1, etykieta: 'obraz', tekst: '', obraz: async () => plik }];
  else throw new Error(roz === 'doc' || roz === 'xls' ? `Plik .${roz} trzeba najpierw zapisać jako .${roz}x.` : 'Obsługiwane pliki: PDF, DOCX, XLSX, TXT, JPG i PNG.');
  strony = strony.filter(s => s.tekst || s.obraz);
  if (!strony.length) throw new Error('W pliku nie ma tekstu.');
  return { nazwa: plik.name, strony };
}

// Jedna część to jedno pytanie do Claude: tekst do `limit` znaków albo kilka obrazów stron.
export function podziel(strony, { limit = 40000, obrazow = 0 } = {}) {
  const czesci = [], pominiete = [];
  let ost = null;
  const nowa = r => { ost = { rodzaj: r, strony: [], ile: 0 }; czesci.push(ost); };
  for (const s of strony) {
    if (!s.tekst) {
      if (!obrazow) { pominiete.push(s.etykieta); continue; }
      if (ost?.rodzaj !== 'obraz' || ost.strony.length >= obrazow) nowa('obraz');
      ost.strony.push(s);
      continue;
    }
    let kawalek = '';
    const dodaj = () => {
      if (!kawalek) return;
      if (ost?.rodzaj !== 'tekst' || ost.ile + kawalek.length > limit) nowa('tekst');
      ost.strony.push({ ...s, tekst: kawalek, calosc: s.tekst }); ost.ile += kawalek.length; kawalek = '';
    };
    for (const w of s.tekst.split('\n').flatMap(x => (x.length > limit ? x.match(new RegExp(`[\\s\\S]{1,${limit}}`, 'g')) : [x]))) {
      if (kawalek.length + w.length + 1 > limit) dodaj();
      kawalek += (kawalek ? '\n' : '') + w;
    }
    dodaj();
  }
  return { czesci, pominiete };
}
export const zakres = c => (c.strony.length === 1 ? c.strony[0].etykieta : `${c.strony[0].etykieta} – ${c.strony.at(-1).etykieta}`);
