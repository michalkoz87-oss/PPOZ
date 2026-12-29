// Fikcyjne pliki do testów: ZIP z kompresją, taki jak zapisują Word i Excel.
import { deflateRawSync } from 'node:zlib';
export function zipSkompresowany(pliki) {
  const lok = [], kat = [];
  let gdzie = 0;
  for (const [nazwa, tekst] of Object.entries(pliki)) {
    const n = Buffer.from(nazwa), d = Buffer.from(tekst), z = deflateRawSync(d), l = Buffer.alloc(30), k = Buffer.alloc(46);
    l.writeUInt32LE(0x04034b50, 0); l.writeUInt16LE(8, 8); l.writeUInt32LE(z.length, 18); l.writeUInt32LE(d.length, 22); l.writeUInt16LE(n.length, 26);
    k.writeUInt32LE(0x02014b50, 0); k.writeUInt16LE(8, 10); k.writeUInt32LE(z.length, 20); k.writeUInt32LE(d.length, 24); k.writeUInt16LE(n.length, 28); k.writeUInt32LE(gdzie, 42);
    lok.push(l, n, z); kat.push(k, n); gdzie += 30 + n.length + z.length;
  }
  const c = Buffer.concat(kat), e = Buffer.alloc(22);
  e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(kat.length / 2, 8); e.writeUInt16LE(kat.length / 2, 10); e.writeUInt32LE(c.length, 12); e.writeUInt32LE(gdzie, 16);
  return Buffer.concat([...lok, c, e]);
}
export const xlsx = () => zipSkompresowany({
  'xl/workbook.xml': '<workbook><sheets><sheet name="Wykaz" sheetId="1" r:id="rId1"/></sheets></workbook>',
  'xl/_rels/workbook.xml.rels': '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>',
  'xl/styles.xml': '<styleSheet><numFmts count="1"><numFmt numFmtId="170" formatCode="yyyy\\-mm\\-dd"/></numFmts><cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="170"><alignment/></xf><xf numFmtId="4"/></cellXfs></styleSheet>',
  'xl/sharedStrings.xml': '<sst><si><t>Kod</t></si><si><r><t>Papier </t></r><r><t xml:space="preserve">&amp; tektura</t></r></si></sst>',
  'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1" t="inlineStr"><is><t>Masa [kg]</t></is></c></row><row r="2"><c r="A2" t="str"><f>x</f><v>15 01 01</v></c><c r="B2" t="s"><v>1</v></c><c r="C2" s="2"><v>12500.100000000001</v></c><c r="D2" s="1"><v>46022</v></c></row><row r="3"><c r="A3" s="1"/></row></sheetData></worksheet>',
});
