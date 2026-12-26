// Przejście przez całą aplikację w przeglądarce: npm run ekran [katalog na zrzuty]
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { extname, join, normalize } from 'node:path';
import { przyklad } from './dane.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');
const katalog = new URL('..', import.meta.url).pathname, zrzuty = process.argv[2];
const typy = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
const serwer = createServer(async (q, r) => {
  try { const p = join(katalog, normalize(q.url === '/' ? '/index.html' : q.url)); r.setHeader('content-type', typy[extname(p)] ?? 'text/plain'); r.end(await readFile(p)); } catch { r.statusCode = 404; r.end(); }
}).listen(0);
await new Promise(r => serwer.once('listening', r));
const b = await chromium.launch({ env: { ...process.env, LC_ALL: 'C.UTF-8' } }), k = await b.newContext({ viewport: { width: 1280, height: 860 }, acceptDownloads: true });
const s = await k.newPage(), bledy = [];
s.on('pageerror', e => bledy.push(e.message));
await s.route(/googleapis/, r => r.abort());
const url = `http://localhost:${serwer.address().port}/`;
const krok = n => s.locator('#kroki').getByRole('button', { name: n, exact: true }).click();
const zrzut = async n => { if (zrzuty) await s.screenshot({ path: join(zrzuty, `${n}.png`), fullPage: true }); };

// Nowy operat, wklejony wykaz, zapis i odczyt po odświeżeniu.
await s.goto(url);
await s.getByRole('button', { name: 'Nowy operat' }).click();
await s.locator('#met-zaklad').fill('Zakład <b>testowy</b>');
await krok('Miejsca i strefy');
await s.getByRole('button', { name: 'Dodaj miejsce' }).click();
await s.getByRole('button', { name: 'Utwórz strefę dla każdego miejsca bez strefy' }).click();
await krok('Odpady');
await s.getByRole('button', { name: 'Wklej z Excela' }).click();
await s.locator('#wklejka').fill('Kod odpadu\tRodzaj odpadu\tMasa w jednym czasie\tMasa roczna\tMiejsce\tPalność\n15 01 02\tTworzywa\t10\t100\tM1\tpalny\nRazem\t\t10\t100');
await zrzut('wklejka');
await s.getByRole('button', { name: 'Dodaj do wykazu' }).click();
assert.match(await s.locator('#okno').innerText(), /Dodano odpadów: 1[\s\S]*Razem/);
await s.getByRole('button', { name: 'Zamknij' }).click();
await s.getByRole('button', { name: 'Uzupełnij puste pola' }).click();
await s.locator('#uz-kol').selectOption('hc');
await s.locator('#uz-hc').fill('43');
await s.getByRole('button', { name: 'Uzupełnij', exact: true }).click();
await krok('Miejsca i strefy');
await s.locator('.karta').nth(1).getByLabel('Powierzchnia strefy F').fill('200');
await krok('Obciążenie ogniowe');
assert.match(await s.locator('main').innerText(), /2\s150\s*MJ\/m²/);
await s.waitForFunction(() => /^Zapisano/.test(document.getElementById('zapis').textContent));
await s.reload();
assert.match(await s.locator('main').innerText(), /Zakład <b>testowy<\/b>/);

// Kopia danych, wszystkie kroki, tekst własny, Word.
const plik = { name: 'kopia.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(przyklad())) };
await s.locator('#plik').setInputFiles(plik);
for (const [n, i] of [['Zlecenie', '1'], ['Odpady', '2'], ['Miejsca i strefy', '3'], ['Obciążenie ogniowe', '4'], ['Kontrole', '5'], ['Warunki ochrony', '6'], ['Operat', '7']]) { await krok(n); await zrzut(`krok${i}`); }
await krok('Kontrole');
await s.getByLabel('Ustalenie autora do wniosków').first().fill('Przesunąć strefę.');
await krok('Operat');
assert.match(await s.locator('#r-wnioski').innerText(), /Przesunąć strefę\./);
await s.getByRole('button', { name: 'Popraw tekst: Opis procesu technologicznego' }).click();
await s.locator('#edytor').fill('Własny opis procesu.');
await s.getByRole('button', { name: 'Zapisz tekst' }).click();
assert.match(await s.locator('#r-proces').innerText(), /Własny opis procesu\./);
const [pob] = await Promise.all([s.waitForEvent('download'), s.getByRole('button', { name: 'Pobierz Word' }).click()]);
assert.match(pob.suggestedFilename(), /^Operat ppoż Przykładowy Recykling.*\.docx$/);
if (zrzuty) await writeFile(join(zrzuty, 'operat.docx'), await readFile(await pob.path()));

// Aktualizacja i lista; żaden krok nie poszerza telefonu.
await s.locator('#do-listy').click();
await s.getByRole('listitem').filter({ hasText: 'Przykładowy' }).getByRole('button', { name: 'Utwórz aktualizację' }).click();
assert.match(await s.locator('main').innerText(), /Dane przeniesiono z operatu TEST\/1/);
await s.setViewportSize({ width: 360, height: 760 });
for (const n of ['Zlecenie', 'Odpady', 'Miejsca i strefy', 'Obciążenie ogniowe', 'Kontrole', 'Warunki ochrony', 'Operat']) {
  await krok(n);
  assert.ok(await s.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${n}: strona szersza niż telefon`);
  if (n === 'Odpady') await zrzut('telefon');
}
await s.locator('#do-listy').click();
await s.setViewportSize({ width: 1280, height: 860 }); await s.emulateMedia({ colorScheme: 'dark' }); await zrzut('lista-ciemna');
assert.deepEqual(bledy, []);
await b.close(); serwer.close();
console.log('Przejście przez aplikację: bez błędów.');
