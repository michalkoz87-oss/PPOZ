// Kontrole danych. Aplikacja pokazuje wynik; rozstrzyga autor.
// Gdy wynik zależy od nieznanej danej, liczone są dwa limity: ostrożny (nieznane warunki niespełnione)
// i korzystny (spełnione). Wartość pomiędzy nimi daje „brak danych” z nazwą brakującego pola.
import { fmt, liczba, takNie } from './liczby.js';
import { klucz, miejscaStrefy, niebezpieczny, odpadyMiejsca, polozenieStrefy, przedzial, qdMiejsca, qdStrefy, sumyMas, wodaStrefy, zapasWody } from './obliczenia.js';

const R2020 = 'rozp. z 19.02.2020';
const TOL = 0.001;
const TABELA_19 = [[8, 8, 8, 15, 20], [15, 15, 15, 15, 20], [20, 20, 20, 20, 20]];

export function odleglosc19(q, typ, qs) {
  const kol = typ === 'ZL' ? 0 : typ === 'IN' ? 1 : 2 + przedzial(qs, [1000, 4000]);
  return TABELA_19[przedzial(q, [1000, 4000])][kol];
}

const w = (grupa, przepis, obiekt, stan, opis) => ({ grupa, przepis, obiekt, stan, opis, klucz: `${przepis}|${obiekt}` });
const brak = (g, p, o, pola) => w(g, p, o, 'brak', `Brak danych: ${pola.join(', ')}.`);

function maksimum(g, p, o, nazwa, v, ostr, korz, pola, j) {
  if (v <= ostr) return w(g, p, o, 'zgodne', `${nazwa} ${fmt(v)} ${j}, dopuszczalne ${fmt(ostr)} ${j}.`);
  if (v <= korz && pola.length) return w(g, p, o, 'brak', `${nazwa} ${fmt(v)} ${j}. Wynik zależy od danych: ${pola.join(', ')}.`);
  return w(g, p, o, 'przekroczenie', `${nazwa} ${fmt(v)} ${j}, dopuszczalne ${fmt(korz)} ${j}.`);
}
function minimum(g, p, o, nazwa, v, ostr, korz, pola, ostra = false) {
  const ok = x => (ostra ? v > x : v >= x), slowo = ostra ? 'wymagane ponad' : 'wymagane co najmniej';
  if (ok(ostr)) return w(g, p, o, 'zgodne', `${nazwa} ${fmt(v)} m, ${slowo} ${fmt(ostr)} m.`);
  if (ok(korz) && pola.length) return w(g, p, o, 'brak', `${nazwa} ${fmt(v)} m. Wynik zależy od danych: ${pola.join(', ')}.`);
  return w(g, p, o, 'przekroczenie', `${nazwa} ${fmt(v)} m, ${slowo} ${fmt(korz)} m.`);
}

// --- masy ---
function masy(op) {
  const g = 'Masy odpadów', wynik = [], s = sumyMas(op), P = 'spójność danych';
  if (!op.odpady.length) return [brak(g, P, 'Wykaz odpadów', ['wykaz odpadów'])];
  for (const [pole, nazwa, x] of [['laczna', 'Masa w jednym czasie', s.chw], ['roczna', 'Masa roczna', s.rok]]) {
    const v = liczba(op.met[pole]);
    if (x.brak) wynik.push(brak(g, P, nazwa, [`masa w ${x.brak} wierszach wykazu`]));
    else if (v == null) wynik.push(brak(g, P, nazwa, ['masa łączna z wniosku']));
    else if (Math.abs(x.suma - v) <= TOL) wynik.push(w(g, P, nazwa, 'zgodne', `Suma wykazu ${fmt(x.suma)} Mg jest równa masie łącznej.`));
    else wynik.push(w(g, P, nazwa, 'uwaga', `Suma wykazu ${fmt(x.suma)} Mg, masa łączna we wniosku ${fmt(v)} Mg.`));
  }
  const laczna = liczba(op.met.laczna), wym = liczba(op.met.wymiary);
  if (laczna == null || wym == null) wynik.push(brak(g, P, 'Masa a wymiary miejsc', [laczna == null && 'masa łączna', wym == null && 'masa wynikająca z wymiarów'].filter(Boolean)));
  else wynik.push(laczna > wym + TOL
    ? w(g, P, 'Masa a wymiary miejsc', 'przekroczenie', `Masa łączna ${fmt(laczna)} Mg jest większa niż masa wynikająca z wymiarów ${fmt(wym)} Mg.`)
    : w(g, P, 'Masa a wymiary miejsc', 'zgodne', `Masa łączna ${fmt(laczna)} Mg, masa wynikająca z wymiarów ${fmt(wym)} Mg.`));
  const zle = op.odpady.filter(o => liczba(o.chw) != null && liczba(o.rok) != null && liczba(o.chw) > liczba(o.rok) + TOL);
  if (zle.length) wynik.push(w(g, P, 'Masa chwilowa i roczna', 'uwaga', `Masa w jednym czasie większa niż roczna: ${zle.map(o => o.kod).join(', ')}.`));
  const niebezp = [...new Set(op.odpady.filter(o => niebezpieczny(o.kod)).map(o => o.kod))];
  if (niebezp.length) wynik.push(w(g, P, 'Odpady niebezpieczne', 'uwaga', `W wykazie są odpady niebezpieczne: ${niebezp.join(', ')}.`));
  const znane = new Set(op.miejsca.map(m => klucz(m.ozn)).filter(Boolean));
  const obce = [...new Set(op.odpady.filter(o => o.miejsce && !znane.has(klucz(o.miejsce))).map(o => o.miejsce))];
  const bez = op.odpady.filter(o => !String(o.miejsce).trim()).length;
  if (obce.length) wynik.push(w(g, P, 'Miejsca z wykazu odpadów', 'przekroczenie', `Miejsc nie ma w wykazie miejsc: ${obce.join(', ')}.`));
  if (bez) wynik.push(brak(g, P, 'Przypisanie odpadów', [`miejsce magazynowania w ${bez} wierszach`]));
  const widziane = new Set(), powt = new Set();
  for (const m of op.miejsca) { const i = klucz(m.ozn); if (!i) continue; widziane.has(i) ? powt.add(m.ozn) : widziane.add(i); }
  if (powt.size) wynik.push(w(g, P, 'Oznaczenia miejsc', 'przekroczenie', `Oznaczenie użyte więcej niż raz, więc masy liczą się podwójnie: ${[...powt].join(', ')}.`));
  const samo = op.odpady.filter(o => takNie(o.samo));
  if (samo.length) wynik.push(w(g, `§ 40 ${R2020}`, 'Samonagrzewanie', 'uwaga', `Odpady skłonne do samonagrzewania: ${[...new Set(samo.map(o => o.kod))].join(', ')}. Operat musi opisać zabezpieczenia.`));
  return wynik;
}

// --- § 5 ust. 3 ---
function par5(op) {
  const g = 'Strefy pożarowe z odpadami', p = `§ 5 ust. 1 i 3 ${R2020}`, o = 'Cały zakład';
  if (!op.odpady.length) return brak(g, p, o, ['wykaz odpadów']);
  const s = sumyMas(op), v = s.palneStale.suma;
  if (v > 50) {
    const obj = op.miejsca.map(m => liczba(m.objetosc));
    const razem = obj.length && !obj.includes(null) ? obj.reduce((a, b) => a + b, 0) : null;
    if (razem != null && razem <= 200) return w(g, p, o, 'uwaga', `Stałe odpady palne ${fmt(v)} Mg (ponad 50 Mg), ale objętość ${fmt(razem)} m³ nie przekracza 200 m³. Odrębna strefa nie jest wymagana z § 5 ust. 1.`);
    return w(g, p, o, 'zgodne', `Stałe odpady palne ${fmt(v)} Mg, ponad 50 Mg. Miejsca magazynowania muszą być odrębnymi strefami pożarowymi PM.`);
  }
  if (s.nieustalone || s.palneStale.brak) return brak(g, p, o, [s.nieustalone && `palność lub postać w ${s.nieustalone} wierszach`, s.palneStale.brak && `masa w ${s.palneStale.brak} wierszach`].filter(Boolean));
  return w(g, p, o, 'uwaga', `Stałe odpady palne ${fmt(v)} Mg, nie więcej niż 50 Mg. Odrębna strefa nie jest wymagana z § 5 ust. 1, a wyniki dla stref i sekcji poniżej służą do porównania.`);
}

// --- strefy ---
function strefa(op, s) {
  const o = s.ozn || 'strefa bez oznaczenia', wynik = [], pow = liczba(s.pow), Q = qdStrefy(op, s), q = Q.q;
  const pol = polozenieStrefy(op, s), miejsca = miejscaStrefy(op, s);
  const G = 'Strefy pożarowe z odpadami', U = 'Urządzenia, woda i drogi';
  if (!miejsca.length) return [brak(G, 'dane strefy', o, ['miejsca magazynowania należące do strefy'])];
  if (pol.nieznane) wynik.push(brak(G, 'dane strefy', o, ['położenie miejsc (w budynku czy poza budynkiem)']));
  if (q == null) wynik.push(brak(G, 'PN-B-02852:2001', o, Q.braki));

  const razem = miejsca.reduce((x, m) => x + (liczba(m.pow) ?? 0), 0);
  if (pow != null && razem > pow + TOL) wynik.push(w(G, 'dane strefy', o, 'przekroczenie', `Miejsca w strefie mają razem ${fmt(razem)} m², a strefa ${fmt(pow)} m².`));
  if (pol.poza) {
    const p8 = `§ 8 ${R2020}`;
    if (pow == null) wynik.push(brak(G, p8, o, ['powierzchnia strefy']));
    else {
      const pola = [], tw = takNie(s.tworzywa), dr = takNie(s.droga2), szer = liczba(s.szer), wo = takNie(s.woda41);
      if (tw == null) pola.push('czy tworzywa, guma lub opony');
      const bo = tw === false ? 4000 : 2000, bk = tw === true ? 2000 : 4000, ostr = [bo], korz = [bk];
      if (dr !== false) {
        if (dr == null) pola.push('droga pożarowa z dwóch stron');
        if (szer == null) pola.push('szerokość strefy');
        if (dr === true && szer != null && szer <= 45) ostr.push(bo + 1000);
        if (szer == null || szer <= 45) korz.push(bk + 1000);
      }
      if (!s.ochrona) { pola.push('urządzenia gaśnicze'); korz.push(bk * 2); }
      else if (s.ochrona === 'stale') { ostr.push(bo * 2); korz.push(bk * 2); }
      else if (s.ochrona === 'polstale') {
        if (wo == null) pola.push('woda według § 41');
        if (wo === true) ostr.push(bo * 1.5);
        if (wo !== false) korz.push(bk * 1.5);
      }
      wynik.push(maksimum(G, p8, o, 'Powierzchnia strefy', pow, Math.max(...ostr), Math.max(...korz), pola, 'm²'));
    }
    const O = 'Odległości', p4 = `§ 19 ust. 4 i 5 ${R2020}`, sc = takNie(s.sciana), gr = liczba(s.granica), las = liczba(s.las);
    if (sc === true) wynik.push(w(O, p4, o, 'zgodne', 'Od strony granicy działki jest ściana oddzielenia przeciwpożarowego.'));
    else if (gr == null) wynik.push(brak(O, p4, o, ['odległość od granicy działki']));
    else wynik.push(minimum(O, p4, o, 'Odległość od granicy działki', gr, 4, sc == null ? 0 : 4, sc == null ? ['ściana oddzielenia od strony granicy'] : []));
    const p6 = `§ 19 ust. 6 ${R2020}`;
    wynik.push(las == null ? brak(O, p6, o, ['odległość od lasu']) : minimum(O, p6, o, 'Odległość od lasu', las, 20, 20, []));
  }

  if (pol.budynek) {
    const wB = miejsca.filter(m => m.polozenie === 'budynek');
    const p7 = `§ 7 ${R2020}`, pal = wB.flatMap(m => odpadyMiejsca(op, m)).filter(x => x.palny !== 'N');
    const masa = pal.reduce((a, x) => a + (liczba(x.chw) ?? 0), 0), obj = wB.map(m => liczba(m.objetosc));
    const objS = obj.reduce((a, x) => a + (x ?? 0), 0);
    if (masa > 50 || objS > 200) {
      const kon = wB.map(m => liczba(m.kondygnacja));
      if (kon.includes(null)) wynik.push(brak(G, p7, o, ['kondygnacja']));
      else wynik.push(w(G, p7, o, kon.every(x => x === 1) ? 'zgodne' : 'przekroczenie', `Ponad 50 Mg lub 200 m³ odpadów. Strefa musi być na pierwszej kondygnacji nadziemnej, podano: ${kon.join(', ')}.`));
    } else if (pal.some(x => liczba(x.chw) == null || !x.palny) || obj.includes(null)) wynik.push(brak(G, p7, o, ['masa, palność lub objętość odpadów']));
    else wynik.push(w(G, p7, o, 'zgodne', `${fmt(masa)} Mg i ${fmt(objS)} m³ odpadów, w granicach 50 Mg i 200 m³.`));

    if (pow != null && q != null) {
      const gesto = (prog, f) => wB.some(m => (liczba(m.pow) ?? 0) >= f && (qdMiejsca(op, m).q ?? 0) > prog) || (q > prog && pow >= f && !pol.poza);
      const urz = (paragraf, wymagane, jest, nazwa, prog) => {
        const p = `${paragraf} ${R2020}`;
        if (!wymagane) return w(U, p, o, 'zgodne', `${nazwa}: nie jest wymagane przy ${fmt(pow)} m² i ${fmt(q, 0)} MJ/m² (${prog}).`);
        if (jest === true) return w(U, p, o, 'zgodne', `${nazwa}: wymagane i zapewnione.`);
        if (jest === false) return w(U, p, o, 'przekroczenie', `${nazwa}: wymagane przy ${fmt(pow)} m² i ${fmt(q, 0)} MJ/m², a nie jest zapewnione.`);
        return brak(U, p, o, [`${nazwa.toLowerCase()} (wymagane)`]);
      };
      wynik.push(urz('§ 34', (q > 1000 && pow > 2000) || gesto(2000, 1000), takNie(s.ssp), 'Wykrywanie i sygnalizacja pożaru', 'progi: ponad 2 000 m² i 1 000 MJ/m² albo ponad 2 000 MJ/m² na 1 000 m²'));
      wynik.push(urz('§ 35', (q > 2000 && pow > 2000) || gesto(4000, 500), !s.ochrona ? null : s.ochrona === 'stale' ? true : false, 'Stałe urządzenia gaśnicze', 'progi: ponad 2 000 m² i 2 000 MJ/m² albo ponad 4 000 MJ/m² na 500 m²'));
      wynik.push(urz('§ 37', q > 1000 && pow > 1000, takNie(s.oddym), 'Samoczynne oddymianie', 'progi: ponad 1 000 m² i 1 000 MJ/m²'));
    }
  }

  if (q != null && pow != null) {
    const p = `§ 43 ust. 1 ${R2020}`, dr = takNie(s.droga);
    const lokalnie = miejsca.some(m => (liczba(m.pow) ?? 0) >= 500 && (qdMiejsca(op, m).q ?? 0) > 2000) || (q > 2000 && pow >= 500);
    const trzeba = (q > 500 && pow > 1000) || lokalnie;
    if (!trzeba) wynik.push(w(U, p, o, 'zgodne', `Droga pożarowa nie jest wymagana przy ${fmt(pow)} m² i ${fmt(q, 0)} MJ/m².`));
    else if (dr == null) wynik.push(brak(U, p, o, ['droga pożarowa (wymagana)']));
    else wynik.push(w(U, p, o, dr ? 'zgodne' : 'przekroczenie', dr ? 'Droga pożarowa wymagana i doprowadzona.' : `Droga pożarowa wymagana przy ${fmt(pow)} m² i ${fmt(q, 0)} MJ/m², a nie jest doprowadzona.`));
  }
  return wynik;
}

// --- miejsca ---
function miejsce(op, m) {
  const o = m.ozn || 'miejsce bez oznaczenia', g = 'Sekcje i składowanie', wynik = [], pow = liczba(m.pow), h = liczba(m.wys);
  const s = op.strefy.find(x => x.id === m.strefa), odp = odpadyMiejsca(op, m);
  if (!s) wynik.push(brak(g, 'dane miejsca', o, ['strefa pożarowa, do której należy miejsce']));
  if (odp.length && odp.every(x => x.palny === 'N')) return [...wynik, w(g, 'dane miejsca', o, 'uwaga', 'Tylko odpady niepalne. Wymagań dla odpadów palnych nie sprawdzano.')];
  if (!m.polozenie) wynik.push(brak(g, 'dane miejsca', o, ['położenie']));
  const p38 = `§ 38 ${R2020}`;
  if (pow == null) wynik.push(brak(g, p38, o, ['powierzchnia miejsca']));
  else if (pow > 500) {
    const j = takNie(m.punkt);
    wynik.push(j == null ? brak(g, p38, o, ['punkt ze sprzętem gaśniczym (wymagany ponad 500 m²)']) : w(g, p38, o, j ? 'zgodne' : 'przekroczenie', `Powierzchnia ${fmt(pow)} m², ponad 500 m². Punkt ze sprzętem gaśniczym ${j ? 'zapewniony' : 'wymagany, a nie jest zapewniony'}.`));
  }
  if (m.polozenie === 'budynek') {
    const d = liczba(m.przekrycie), p = `§ 18 ${R2020}`;
    if (h == null || d == null) wynik.push(brak(g, p, o, [h == null && 'wysokość składowania', d == null && 'odległość od przekrycia'].filter(Boolean)));
    else { const x = h <= 3 ? 1 : h <= 6 ? 1.5 : 2; wynik.push(minimum(g, p, o, `Przy składowaniu do ${fmt(h)} m odległość od przekrycia`, d, x, x, [], true)); }
  }
  if (m.polozenie !== 'poza') return wynik;

  const q = qdMiejsca(op, m).q, och = s?.ochrona || '', wo = takNie(s?.woda41);
  // § 11
  const sek = liczba(m.sekcja), p11 = `§ 11 ${R2020}`;
  if (sek == null) wynik.push(brak(g, p11, o, ['powierzchnia największej sekcji']));
  else {
    const pola = [], z = takNie(m.drogazal), r = liczba(m.rozpietosc);
    let droga = z;
    if (z == null) pola.push('droga pożarowa wzdłuż załadunku');
    if (z === true) {
      if (r == null) { droga = null; pola.push('rozpiętość sekcji'); }
      else if (r > 10) { droga = takNie(m.drogaprz); if (droga == null) pola.push('droga wzdłuż boku przeciwległego'); }
    }
    if (q == null) pola.push('gęstość obciążenia ogniowego w miejscu');
    if (!och) pola.push('urządzenia gaśnicze');
    const pol = och === 'polstale' ? wo : och ? false : null;
    if (och === 'polstale' && wo == null) pola.push('woda według § 41');
    const ostr = och === 'stale' ? 800 : droga === true || (q != null && q <= 500) || pol === true ? 600 : 400;
    const korz = !och || och === 'stale' ? 800 : droga !== false || q == null || q <= 500 || pol !== false ? 600 : 400;
    wynik.push(maksimum(g, p11, o, 'Powierzchnia sekcji', sek, ostr, korz, pola, 'm²'));
  }
  // § 12
  const r = liczba(m.rozpietosc), p12 = `§ 12 ${R2020}`, dwa = takNie(m.dwaboki);
  wynik.push(r == null ? brak(g, p12, o, ['rozpiętość sekcji']) : maksimum(g, p12, o, 'Rozpiętość sekcji', r, dwa === true ? 20 : 10, dwa === false ? 10 : 20, dwa == null ? ['dostęp z dwóch boków'] : [], 'm'));
  // § 13
  const p13 = `§ 13 ${R2020}`, pas = liczba(m.pas), kon = takNie(m.kontenery);
  if (pow != null && sek != null && sek >= pow) wynik.push(w(g, p13, o, 'zgodne', 'Miejsce jest jedną sekcją, więc oddzielenie sekcji nie jest potrzebne.'));
  else if (!m.oddzielenie) wynik.push(brak(g, p13, o, ['sposób oddzielenia sekcji']));
  else if (m.oddzielenie === 'sciana') wynik.push(w(g, p13, o, 'uwaga', 'Sekcje oddzielone ścianami. Trzeba potwierdzić klasę i wymiary ścian według § 16.'));
  else if (pas == null) wynik.push(brak(g, p13, o, ['szerokość pasa']));
  else wynik.push(minimum(g, p13, o, 'Pas między sekcjami', pas, kon === true ? 2 : 5, kon === false ? 5 : 2, kon == null ? ['czy kontenery stalowe'] : []));
  // § 17
  const p17 = `§ 17 ${R2020}`;
  if (och === 'stale') wynik.push(w(g, p17, o, 'uwaga', 'Strefa ma stałe samoczynne urządzenia gaśnicze. Wysokość ustala się indywidualnie (ust. 3).'));
  else if (h == null) wynik.push(brak(g, p17, o, ['wysokość składowania']));
  else {
    const pola = [], tw = takNie(s?.tworzywa), st = takNie(m.stabilne);
    if (!m.sposob) pola.push('sposób składowania');
    if (tw == null) pola.push('czy tworzywa, guma lub opony');
    if (st == null) pola.push('stabilne skupisko');
    // Limit 4 m dla stosów i tworzyw, 6 m dla pozostałych; stabilne skupisko o 50% wyżej.
    const bo = !m.sposob || m.sposob === 'stosy' || tw !== false ? 4 : 6, bk = m.sposob === 'stosy' || tw === true ? 4 : 6;
    if (!och) pola.push('urządzenia gaśnicze');
    const ostr = bo === 4 && st === true ? 6 : bo, korz = !och ? Infinity : bk === 4 && st !== false ? 6 : bk;
    if (h > ostr && korz === Infinity) wynik.push(w(g, p17, o, 'brak', `Wysokość składowania ${fmt(h)} m, ponad ${fmt(ostr)} m. Wynik zależy od danych: ${pola.join(', ')}.`));
    else wynik.push(maksimum(g, p17, o, 'Wysokość składowania', h, ostr, korz, pola, 'm'));
  }
  return wynik;
}

function sasiedztwo(op) {
  const g = 'Odległości', p = `§ 19 ust. 1 ${R2020}`;
  return op.sasiedzi.map(x => {
    const s = op.strefy.find(y => y.id === x.strefa), o = `${s?.ozn || 'strefa?'} – ${x.obiekt || 'obiekt?'}`;
    if (s && !polozenieStrefy(op, s).poza && !polozenieStrefy(op, s).nieznane) return w(g, p, o, 'uwaga', 'Strefa jest w budynku. Odległość ustala się według warunków technicznych, nie według tej tabeli.');
    const q = s ? qdStrefy(op, s).q : null, d = liczba(x.odl), qs = liczba(x.q), wymagaQ = x.typ === 'PM' || x.typ === 'odpady';
    const pola = [!s && 'strefa', s && q == null && 'gęstość obciążenia ogniowego strefy', !x.typ && 'rodzaj obiektu', wymagaQ && qs == null && 'gęstość obciążenia ogniowego sąsiada', d == null && 'odległość'].filter(Boolean);
    if (pola.length) return brak(g, p, o, pola);
    const wym = odleglosc19(q, x.typ, qs);
    if (d < wym && d >= wym / 2 && miejscaStrefy(op, s).every(m => takNie(m.kontenery)))
      return w(g, p, o, 'uwaga', `Odległość ${fmt(d)} m, z tabeli ${wym} m. Dla kontenerów stalowych § 19 ust. 3 pozwala zmniejszyć odległość o połowę. Do potwierdzenia przez autora.`);
    return minimum(g, p, o, 'Odległość', d, wym, wym, []);
  });
}

function woda(op) {
  const g = 'Urządzenia, woda i drogi', p = `§ 41 ${R2020}; § 6 rozp. z 24.07.2009`, o = 'Woda do zewnętrznego gaszenia';
  if (!op.strefy.length) return [];
  const w1 = op.strefy.map(s => ({ s, ...wodaStrefy(op, s) }));
  const bez = w1.filter(x => x.ile == null).map(x => x.s.ozn || 'strefa bez oznaczenia');
  if (bez.length) return [brak(g, p, o, [`wymagana ilość wody dla: ${bez.join(', ')}`])];
  const max = w1.reduce((a, b) => (b.ile > a.ile ? b : a)), d = liczba(op.met.wydajnosc), zap = liczba(op.met.zapas) ?? 0;
  if (!max.ile) return [w(g, p, o, 'uwaga', 'Strefy mają do 200 m². Tabela w § 41 nie określa dla nich wymaganej ilości wody.')];
  if (d == null) return [brak(g, p, o, [`dostępna wydajność wodociągu (wymagane ${max.ile} dm³/s)`])];
  if (d >= max.ile) return [w(g, p, o, 'zgodne', `Dostępne ${fmt(d)} dm³/s, wymagane ${max.ile} dm³/s (strefa ${max.s.ozn}).`)];
  const v = zapasWody(max.ile, d);
  return [w(g, p, o, zap >= v ? 'zgodne' : 'przekroczenie', `Dostępne ${fmt(d)} dm³/s, wymagane ${max.ile} dm³/s (strefa ${max.s.ozn}). Zapas na 4 godziny: ${fmt(v, 1)} m³, podano ${fmt(zap)} m³.`)];
}

function ciecze(op) {
  const g = 'Odpady ciekłe palne', p = `§ 20 ${R2020}`;
  const pal = op.odpady.filter(o => o.postac === 'ciekłe' && o.palny !== 'N');
  if (!pal.length && !op.ciecze.length) return [];
  if (!op.ciecze.length) return [brak(g, p, 'Odpady ciekłe', ['objętość i temperatura zapłonu odpadów ciekłych'])];
  const braki = op.ciecze.filter(c => liczba(c.objetosc) == null || !c.zaplon).map(c => c.nazwa || 'odpad ciekły');
  if (braki.length) return [brak(g, p, 'Odpady ciekłe', [`objętość lub temperatura zapłonu: ${braki.join(', ')}`])];
  const v = z => op.ciecze.filter(c => c.zaplon === z).reduce((a, c) => a + liczba(c.objetosc), 0), a = v('do60'), b = v('pow60');
  const opis = `Do 60 °C: ${fmt(a)} m³ (próg 0,4 m³). Powyżej 60 °C: ${fmt(b)} m³ (próg 5 m³).`;
  const ponad = a > 0.4 || b > 5;
  const wynik = [w(g, p, 'Odpady ciekłe', ponad ? 'uwaga' : 'zgodne', opis + (ponad ? ' Mają zastosowanie § 20–33, 36 i 42. Tych wymagań aplikacja nie sprawdza.' : ''))];
  return wynik;
}

function organizacja(op) {
  const strefy = op.strefy.map(s => ({ s, pow: liczba(s.pow), poza: polozenieStrefy(op, s).poza }));
  if (!strefy.length || strefy.some(x => x.pow == null)) return [];
  const g = 'Urządzenia, woda i drogi', wynik = [];
  if (strefy.some(x => x.poza && x.pow > 1000)) wynik.push(w(g, `§ 39 ust. 1 pkt 1 ${R2020}`, 'Instrukcja bezpieczeństwa pożarowego', 'uwaga', 'Strefa poza budynkiem ma ponad 1 000 m². Instrukcja jest wymagana.'));
  if (strefy.some(x => x.pow > 1000) && strefy.reduce((a, x) => a + x.pow, 0) > 2000) wynik.push(w(g, `§ 39 ust. 1 pkt 2 ${R2020}`, 'Ćwiczenia', 'uwaga', 'Strefa ma ponad 1 000 m², a wszystkie strefy razem ponad 2 000 m². Ćwiczenia są wymagane co najmniej raz w roku.'));
  return wynik;
}

export function kontrole(op) {
  const wynik = [...masy(op), par5(op)];
  if (!op.miejsca.length) wynik.push(brak('Strefy pożarowe z odpadami', 'dane miejsc', 'Miejsca magazynowania', ['wykaz miejsc']));
  if (!op.strefy.length) wynik.push(brak('Strefy pożarowe z odpadami', 'dane stref', 'Strefy pożarowe', ['wykaz stref']));
  wynik.push(...op.strefy.flatMap(s => strefa(op, s)), ...op.miejsca.flatMap(m => miejsce(op, m)), ...sasiedztwo(op), ...woda(op), ...ciecze(op), ...organizacja(op));
  return wynik;
}

// Lista widoczna na ekranie kontroli: brak wyniku nie oznacza zgodności.
export const NIE_SPRAWDZA = [
  '§ 6: składowanie przy ścianie zewnętrznej budynku',
  '§ 15: opony',
  '§ 16: klasa i wymiary ścian oddzielenia przeciwpożarowego',
  '§ 19 ust. 4: odległość od budynków na sąsiednich działkach',
  '§ 21–33, 36 i 42: odpady ciekłe palne',
  '§ 41 ust. 1 przypis i ust. 2: złagodzenia dla pojazdów, sprzętu, baterii i małych stref poza miejscowościami',
  '§ 44–47: wyłączenia i okresy przejściowe',
  'warunki techniczne budynków poza podpowiedzią klasy odporności pożarowej',
];
