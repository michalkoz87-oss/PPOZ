// Szkic wiadomości do klienta o brakujących danych. Aplikacja niczego nie wysyła.
// Palności, samonagrzewania i danych do Qd nie dotyczy: ustala je autor.
const jest = v => String(v ?? '').trim() !== '';
const skrot = xs => { const u = [...new Set(xs)]; return u.length > 12 ? `${u.slice(0, 12).join(', ')} i ${u.length - 12} innych` : u.join(', '); };

export function pytania(op) {
  const m = op.met, g = [];
  const grupa = (tytul, punkty) => { const p = punkty.filter(Boolean); if (p.length) g.push({ tytul, punkty: p }); };
  const brak = (xs, pole, nazwa) => xs.filter(x => !jest(x[pole])).map(nazwa);
  const bez = (xs, pole, nazwa, co) => { const b = brak(xs, pole, nazwa); return b.length ? `${co}: ${skrot(b)}` : null; };

  const firma = [['wl_nazwa', 'pełna nazwa'], ['wl_adres', 'adres siedziby'], ['nip', 'NIP'], ['regon', 'REGON']].filter(([k]) => !jest(m[k])).map(x => x[1]);
  grupa('Zakład', [
    !jest(m.adres) && 'adres zakładu, w którym są magazynowane odpady',
    !jest(m.dzialki) && 'numery działek i obręb',
    firma.length > 0 && `dane podmiotu, który prowadzi zakład: ${firma.join(', ')}`,
    !jest(m.tytul) && 'tytuł prawny do terenu (własność, dzierżawa, najem)',
    !jest(m.zezwolenie) && 'informacja, jakiego zezwolenia dotyczy wniosek: na zbieranie odpadów, na przetwarzanie odpadów czy na wytwarzanie odpadów z uwzględnieniem ich zbierania lub przetwarzania',
  ]);

  const kod = o => o.kod || o.nazwa || 'odpad bez kodu', gdzie = o => (o.miejsce ? `${kod(o)} (${o.miejsce})` : kod(o));
  grupa('Odpady', [
    ...(op.odpady.length ? [
      bez(op.odpady, 'chw', gdzie, 'największa masa magazynowana w tym samym czasie, w Mg'),
      bez(op.odpady, 'rok', gdzie, 'masa magazynowana w ciągu roku, w Mg'),
      bez(op.odpady, 'miejsce', kod, 'miejsce magazynowania'),
      bez(op.odpady, 'sposob', gdzie, 'sposób magazynowania (luzem, w kontenerach, big-bagach, beczkach itp.)'),
    ] : ['wykaz wszystkich odpadów objętych wnioskiem: kod i nazwa, postać (stałe czy ciekłe), największa masa magazynowana w tym samym czasie i masa w ciągu roku (w Mg) oraz miejsce i sposób magazynowania. Jeżeli ten sam odpad leży w kilku miejscach, proszę o osobny wiersz dla każdego miejsca']),
    !jest(m.laczna) && 'łączna masa wszystkich odpadów magazynowanych w tym samym czasie, podana we wniosku',
    !jest(m.roczna) && 'łączna masa wszystkich odpadów magazynowanych w ciągu roku, podana we wniosku',
    !jest(m.wymiary) && 'największa masa odpadów, jaka zmieści się w tym samym czasie w miejscach magazynowania (wynikająca z ich wymiarów), podana we wniosku',
    !jest(m.pojemnosc) && 'całkowita pojemność miejsc magazynowania w Mg, podana we wniosku',
    bez(op.ciecze, 'objetosc', c => c.nazwa || 'odpad ciekły', 'objętość odpadów ciekłych w m³'),
    bez(op.ciecze, 'zaplon', c => c.nazwa || 'odpad ciekły', 'karty charakterystyki albo wyniki badań z temperaturą zapłonu'),
  ]);

  const mi = op.miejsca, ozn = x => x.ozn || x.nazwa || 'miejsce bez oznaczenia', poza = mi.filter(x => x.polozenie === 'poza');
  grupa('Miejsca magazynowania', [
    ...(mi.length ? [
      bez(mi, 'nazwa', ozn, 'krótki opis miejsca'),
      bez(mi, 'polozenie', ozn, 'informacja, czy miejsce jest w budynku, czy poza budynkiem (plac, wiata)'),
      bez(mi, 'pow', ozn, 'powierzchnia w m²'),
      bez(mi, 'sposob', ozn, 'sposób składowania (stosy, pryzmy, kontenery, big-bagi)'),
      bez(mi, 'wys', ozn, 'największa wysokość składowania w m'),
      bez(mi, 'objetosc', ozn, 'największa objętość odpadów w m³'),
      bez(mi.filter(x => x.polozenie === 'budynek'), 'przekrycie', ozn, 'odległość od górnej krawędzi składowanych odpadów do dachu lub stropu w m'),
      bez(poza, 'sekcja', ozn, 'powierzchnia największej wydzielonej części składowiska (sektora) w m²'),
    ] : ['wykaz miejsc magazynowania odpadów: oznaczenie takie samo jak w wykazie odpadów i na planie, informacja, czy miejsce jest w budynku, czy poza budynkiem, powierzchnia w m², sposób magazynowania i największa wysokość składowania w m']),
    'mapa lub plan zagospodarowania terenu z zaznaczonymi budynkami, miejscami magazynowania odpadów, drogami i granicami działki, najlepiej w pliku DWG albo PDF z programu CAD (jeżeli nie został jeszcze przesłany)',
  ]);

  const bud = b => b.nazwa || 'budynek bez nazwy';
  grupa('Budynki i zabezpieczenia', [
    ...(op.budynki.length ? [
      bez(op.budynki, 'pow', bud, 'powierzchnia budynku w m²'), bez(op.budynki, 'grupa', bud, 'wysokość i liczba kondygnacji budynku'),
      bez(op.budynki, 'opis', bud, 'konstrukcja budynku (np. stalowa, żelbetowa, murowana)'),
    ] : ['wykaz budynków na terenie zakładu: nazwa, powierzchnia, wysokość, liczba kondygnacji, konstrukcja i przeznaczenie, albo informacja, że na terenie nie ma budynków']),
    !op.urzadzenia.length && 'informacja o urządzeniach przeciwpożarowych (sygnalizacja pożarowa, urządzenia gaśnicze, oddymianie, hydranty wewnętrzne, przeciwpożarowy wyłącznik prądu) i protokoły z ostatnich przeglądów',
    bez(op.urzadzenia, 'przeglad', u => u.nazwa || 'urządzenie', 'data i protokół ostatniego przeglądu'),
    !op.gasnice.length && 'rodzaje, liczba i rozmieszczenie gaśnic oraz innego sprzętu gaśniczego',
  ]);

  grupa('Woda i dojazd', [
    !jest(m.zrodlo) && 'źródła wody do gaszenia pożaru: hydranty zewnętrzne, zbiorniki przeciwpożarowe, stawy, oraz ich odległość od miejsc magazynowania odpadów',
    !jest(m.wydajnosc) && 'wydajność hydrantów zewnętrznych z ostatniego pomiaru (protokół)',
    !jest(m.droga) && 'opis dojazdu do zakładu i dróg na jego terenie: szerokość, nawierzchnia, miejsce do zawracania',
  ]);
  if (op.teksty.proces == null) grupa('Opis działalności', ['krótki opis przyjmowania, magazynowania i przetwarzania odpadów, używane maszyny i urządzenia oraz organizacja pracy']);
  return g;
}

export function wiadomosc(op) {
  const zaklad = String(op.met.zaklad ?? '').trim(), g = pytania(op);
  const temat = `Operat przeciwpożarowy${zaklad ? ` – ${zaklad}` : ''}: brakujące dane`;
  const tresc = ['Szanowni Państwo,', '', `przygotowuję operat przeciwpożarowy${zaklad ? ` dla zakładu ${zaklad}` : ''}. Do jego dokończenia potrzebuję jeszcze następujących danych i dokumentów.`,
    ...g.flatMap((x, i) => ['', `${i + 1}. ${x.tytul}`, ...x.punkty.map(p => `- ${p}`)]),
    '', 'Jeżeli któraś z informacji jest w dokumencie, który Państwo mają, wystarczy przesłać ten dokument. Jeżeli coś Państwa nie dotyczy, proszę o krótką informację.', '', 'Z poważaniem', String(op.met.autor ?? '').trim()].join('\n').trim();
  return { temat, tresc, ile: g.reduce((a, x) => a + x.punkty.length, 0) };
}
