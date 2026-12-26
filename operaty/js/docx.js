// Dokument Word: strona tytułowa, spis treści, nota, karta aktualizacji, rozdziały.
import { zip } from './zip.js';
import { dokument, uzup } from './tresc.js';

// Znaki niedozwolone w XML 1.0 psują cały plik Word, dlatego są usuwane.
export const esc = s => String(s ?? '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const SZER = 9356; // szerokość tekstu na A4 w twipach

// Fragmenty [DO UZUPEŁNIENIA…] są wyróżnione na żółto.
function runy(tekst, wl = '') {
  return String(tekst ?? '').split(/(\[DO [A-ZĄĆĘŁŃÓŚŹŻ]+(?:: [^\]]*)?\])/).filter(Boolean).map(c => {
    const zolty = /^\[DO /.test(c) ? '<w:highlight w:val="yellow"/>' : '';
    return `<w:r>${wl || zolty ? `<w:rPr>${wl}${zolty}</w:rPr>` : ''}<w:t xml:space="preserve">${esc(c)}</w:t></w:r>`;
  }).join('');
}
const p = (tekst, styl = '', wl = '', dod = '') => `<w:p><w:pPr>${styl ? `<w:pStyle w:val="${styl}"/>` : ''}${dod}</w:pPr>${runy(tekst, wl)}</w:p>`;
const strona = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>';

function komorka(x, szer, scal, styl, tlo) {
  return `<w:tc><w:tcPr><w:tcW w:w="${szer}" w:type="dxa"/>${scal > 1 ? `<w:gridSpan w:val="${scal}"/>` : ''}${tlo ? `<w:shd w:val="clear" w:color="auto" w:fill="${tlo}"/>` : ''}<w:vAlign w:val="center"/></w:tcPr>${String(x ?? '').split('\n').map(l => p(l, styl)).join('')}</w:tc>`;
}
function tabela({ podpis, naglowki, wiersze, szer, pogrub = [] }) {
  const s = szer.reduce((a, b) => a + b, 0), sz = szer.map(x => Math.floor(x / s * SZER));
  const wiersz = (kom, nag, gruby) => {
    let k = 0;
    const tc = kom.map(c => {
      const o = c && typeof c === 'object' ? c : { x: c }, n = o.scal || 1, w = sz.slice(k, k + n).reduce((a, b) => a + b, 0);
      k += n;
      return komorka(o.x, w, n, nag || gruby ? 'TabelaNaglowek' : 'Tabela', nag ? 'D9D9D9' : gruby ? 'F2F2F2' : '');
    }).join('');
    return `<w:tr><w:trPr><w:cantSplit/>${nag ? '<w:tblHeader/>' : ''}</w:trPr>${tc}</w:tr>`;
  };
  const kr = ['top', 'left', 'bottom', 'right', 'insideH', 'insideV'].map(x => `<w:${x} w:val="single" w:sz="4" w:space="0" w:color="7F7F7F"/>`).join('');
  return (podpis ? p(podpis, 'Podpis') : '')
    + `<w:tbl><w:tblPr><w:tblW w:w="${sz.reduce((a, b) => a + b, 0)}" w:type="dxa"/><w:tblBorders>${kr}</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>${sz.map(x => `<w:gridCol w:w="${x}"/>`).join('')}</w:tblGrid>`
    + (naglowki ? wiersz(naglowki, true) : '') + wiersze.map((w, i) => wiersz(w, false, pogrub.includes(i))).join('') + '</w:tbl>' + p('', 'Odstep');
}

const mr = t => `<m:r><w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t>${t}</m:t></m:r>`;
const sub = (a, b) => `<m:sSub><m:e>${mr(a)}</m:e><m:sub>${mr(b)}</m:sub></m:sSub>`;
const WZOR = `<w:p><m:oMathPara><m:oMath>${sub('Q', 'd')}${mr('=')}<m:f><m:num><m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/></m:naryPr><m:sub>${mr('i=1')}</m:sub><m:sup>${mr('n')}</m:sup><m:e>${mr('(')}${sub('Q', 'ci')}${mr('∙')}${sub('G', 'i')}${mr(')')}</m:e></m:nary></m:num><m:den>${mr('F')}</m:den></m:f></m:oMath></m:oMathPara></w:p>`;

const STYLE_BLOKOW = { h1: 'Heading1', h2: 'Heading2', h3: 'Heading3', p: '' };

function tresc(bloki) {
  let xml = '', lista = 1, poprzedni = '', spis = [], nr = 0;
  const listy = [];
  for (const b of bloki) {
    if (b.t === 'tab') xml += tabela(b);
    else if (b.t === 'wzor') xml += WZOR;
    else if (b.t === 'li') xml += p(b.x, 'Lista', '', '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>');
    else if (b.t === 'nr') {
      if (poprzedni !== 'nr') listy.push(++lista);
      xml += p(b.x, 'Lista', '', `<w:numPr><w:ilvl w:val="0"/><w:numId w:val="${lista}"/></w:numPr>`);
    } else if (b.t === 'h1' || b.t === 'h2') {
      const z = `_Toc${1000 + ++nr}`;
      spis.push({ z, x: b.x, poz: b.t === 'h1' ? 1 : 2 });
      xml += `<w:p><w:pPr><w:pStyle w:val="${STYLE_BLOKOW[b.t]}"/></w:pPr><w:bookmarkStart w:id="${nr}" w:name="${z}"/>${runy(b.x)}<w:bookmarkEnd w:id="${nr}"/></w:p>`;
    } else xml += p(b.x, STYLE_BLOKOW[b.t]);
    poprzedni = b.t;
  }
  return { xml, spis, listy };
}

const pol = t => `<w:r><w:fldChar w:fldCharType="${t}"/></w:r>`;
function spisTresci(spis) {
  const w = spis.map((s, i) => `<w:p><w:pPr><w:pStyle w:val="TOC${s.poz}"/></w:pPr>${i ? '' : `${pol('begin')}<w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>${pol('separate')}`}<w:hyperlink w:anchor="${s.z}">${runy(s.x)}<w:r><w:tab/></w:r>${pol('begin')}<w:r><w:instrText xml:space="preserve"> PAGEREF ${s.z} \\h </w:instrText></w:r>${pol('separate')}<w:r><w:t>–</w:t></w:r>${pol('end')}</w:hyperlink>${i === spis.length - 1 ? pol('end') : ''}</w:p>`);
  return p('Spis treści', 'Tytulik') + w.join('');
}

const NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"';
const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';

function style() {
  const s = (id, nazwa, ppr, rpr, baza = 'Normal', dod = '') => `<w:style w:type="paragraph" w:styleId="${id}"><w:name w:val="${nazwa}"/><w:basedOn w:val="${baza}"/>${dod}<w:pPr>${ppr}</w:pPr><w:rPr>${rpr}</w:rPr></w:style>`;
  const nag = (n, r) => s(`Heading${n}`, `heading ${n}`, `<w:keepNext/><w:keepLines/>${n === 1 ? '<w:pageBreakBefore w:val="0"/>' : ''}<w:spacing w:before="${n === 1 ? 360 : 240}" w:after="120"/><w:jc w:val="left"/><w:outlineLvl w:val="${n - 1}"/>`, `<w:b/>${n === 1 ? '<w:caps/>' : ''}<w:sz w:val="${r}"/>`, 'Normal', '<w:next w:val="Normal"/><w:qFormat/>');
  return `${XML}<w:styles ${NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="22"/><w:lang w:val="pl-PL"/></w:rPr></w:rPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr></w:style>
${nag(1, 26)}${nag(2, 24)}${nag(3, 22)}
${s('Tytulik', 'Tytulik', '<w:spacing w:before="240" w:after="160"/><w:jc w:val="left"/>', '<w:b/><w:caps/><w:sz w:val="26"/>')}
${s('Okladka', 'Okladka', '<w:spacing w:before="160" w:after="160"/><w:jc w:val="center"/>', '<w:sz w:val="24"/>')}
${s('OkladkaTytul', 'OkladkaTytul', '<w:spacing w:before="200" w:after="200"/><w:jc w:val="center"/>', '<w:b/><w:sz w:val="36"/>')}
${s('OkladkaNaglowek', 'OkladkaNaglowek', '<w:spacing w:before="80" w:after="80"/><w:jc w:val="left"/>', '<w:b/><w:caps/><w:sz w:val="20"/>')}
${s('Lista', 'Lista', '<w:spacing w:after="60"/>', '')}
${s('Podpis', 'caption', '<w:keepNext/><w:spacing w:before="200" w:after="80"/><w:jc w:val="left"/>', '<w:b/><w:sz w:val="20"/>')}
${s('Tabela', 'Tabela', '<w:spacing w:before="30" w:after="30" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/>', '<w:sz w:val="18"/>')}
${s('TabelaNaglowek', 'TabelaNaglowek', '', '<w:b/>', 'Tabela')}
${s('Odstep', 'Odstep', '<w:spacing w:after="60" w:line="240" w:lineRule="auto"/>', '<w:sz w:val="12"/>')}
${s('TOC1', 'toc 1', `<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="${SZER}"/></w:tabs><w:spacing w:after="60"/><w:ind w:right="560"/><w:jc w:val="left"/>`, '')}
${s('TOC2', 'toc 2', `<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="${SZER}"/></w:tabs><w:spacing w:after="60"/><w:ind w:left="280" w:right="560"/><w:jc w:val="left"/>`, '')}
</w:styles>`;
}

function numeracja(listy) {
  const lvl = (fmt, txt, font = '') => `<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="${fmt}"/><w:lvlText w:val="${txt}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="454" w:hanging="340"/></w:pPr>${font}</w:lvl>`;
  return `${XML}<w:numbering ${NS}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>${lvl('bullet', '–')}</w:abstractNum><w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="singleLevel"/>${lvl('decimal', '%1.')}</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>${listy.map(n => `<w:num w:numId="${n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>`).join('')}</w:numbering>`;
}

export function plikiDocx(op) {
  const m = op.met, w = (id, co) => String(m[id] ?? '').trim() || uzup(co);
  const { xml, spis, listy } = tresc(dokument(op));
  const blok = (n, t) => [[{ x: n }], [{ x: t }]];
  const okl = p('OPERAT PRZECIWPOŻAROWY', 'OkladkaTytul') + p('opracowany w trybie art. 42 ust. 4b pkt 1 ustawy z dnia 14 grudnia 2012 r. o odpadach oraz rozporządzenia Ministra Spraw Wewnętrznych i Administracji z dnia 19 lutego 2020 r. (Dz. U. 2020 poz. 296)', 'Okladka')
    + tabela({ wiersze: [
      ...blok('Temat', `Warunki ochrony przeciwpożarowej dla zakładu ${w('zaklad', 'zakład')}, ${w('adres', 'adres zakładu')} (${w('dzialki', 'działki i obręb')})`),
      ...blok('Inwestor', `${w('wl_nazwa', 'inwestor')}\n${w('wl_adres', 'siedziba')}`),
      ...blok('Autor opracowania', `${w('autor', 'autor')}\n${w('upr', 'uprawnienia')}`),
      ...blok('Data opracowania', w('data', 'data')),
    ], szer: [1], pogrub: [0, 2, 4, 6] });
  const karta = op.karta.length ? op.karta : Array.from({ length: 5 }, () => ({}));
  const poczatek = okl + strona + spisTresci(spis) + strona
    + p('Nota prawna', 'Tytulik') + p('Opracowanie jest chronione ustawą z dnia 4 lutego 1994 r. o prawie autorskim i prawach pokrewnych. Kopiowanie, rozpowszechnianie lub zmienianie całości albo części wymaga zgody autora.')
    + p('Karta aktualizacji', 'Tytulik') + tabela({ naglowki: ['Lp.', 'Data aktualizacji', 'Podpis autora', 'Zakres'], wiersze: karta.map((k, i) => [String(i + 1), k.data ?? '', '', k.opis ?? '']), szer: [1, 2.5, 2.5, 5] })
    + p('Operat wymaga aktualizacji po wprowadzeniu nowych kodów odpadów, zmianie ich ilości lub sposobu magazynowania oraz po zmianach obiektów, terenu albo procesu, które wpływają na warunki ochrony przeciwpożarowej.') + strona;
  const podpis = p('Opracowanie:', '', '', '<w:keepNext/><w:spacing w:before="480"/>') + p(w('autor', 'autor'), '', '<w:b/>', '<w:keepNext/>') + p(w('upr', 'uprawnienia'));
  const sekt = '<w:sectPr><w:headerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1700" w:right="1275" w:bottom="1134" w:left="1275" w:header="600" w:footer="500" w:gutter="0"/></w:sectPr>';
  const nagl = `<w:p><w:pPr><w:pStyle w:val="Tabela"/><w:pBdr><w:bottom w:val="single" w:sz="4" w:space="4" w:color="7F7F7F"/></w:pBdr><w:tabs><w:tab w:val="center" w:pos="${SZER / 2}"/><w:tab w:val="right" w:pos="${SZER}"/></w:tabs></w:pPr>${runy(`Operat przeciwpożarowy – ${w('zaklad', 'zakład')}`)}<w:r><w:br/></w:r>${runy(`Nr opracowania: ${w('numer', 'numer')}`)}<w:r><w:tab/></w:r><w:r><w:tab/></w:r>${runy('Strona ')}${pol('begin')}<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>${pol('separate')}<w:r><w:t>1</w:t></w:r>${pol('end')}</w:p>`;
  const rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', ct = 'application/vnd.openxmlformats-officedocument.wordprocessingml';
  return {
    '[Content_Types].xml': `${XML}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="${ct}.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="${ct}.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="${ct}.numbering+xml"/><Override PartName="/word/header1.xml" ContentType="${ct}.header+xml"/><Override PartName="/word/settings.xml" ContentType="${ct}.settings+xml"/></Types>`,
    '_rels/.rels': `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="word/document.xml"/></Relationships>`,
    'word/_rels/document.xml.rels': `${XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="${rel}/numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="${rel}/header" Target="header1.xml"/><Relationship Id="rId4" Type="${rel}/settings" Target="settings.xml"/></Relationships>`,
    // updateFields: Word przy otwarciu przelicza numery stron w spisie treści (pyta o zgodę).
    'word/settings.xml': `${XML}<w:settings ${NS}><w:updateFields w:val="true"/><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>`,
    'word/styles.xml': style(),
    'word/numbering.xml': numeracja(listy),
    'word/header1.xml': `${XML}<w:hdr ${NS}>${nagl}</w:hdr>`,
    'word/document.xml': `${XML}<w:document ${NS}><w:body>${poczatek}${xml}${podpis}${sekt}</w:body></w:document>`,
  };
}

export const docx = op => zip(plikiDocx(op));
export function nazwaPliku(op) {
  const n = `Operat ppoż ${op.met.zaklad || 'bez nazwy'} ${op.met.data || ''}`.replace(/[\\/:*?"<>|\u0000-\u001f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 100);
  return `${n.replace(/[. ]+$/, '')}.docx`;
}
