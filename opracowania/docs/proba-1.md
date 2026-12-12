# Próba 1 – zakończone zlecenie operatu przeciwpożarowego (grudzień 2026)

Cel (spec, pkt 8): e-mail do wysłania bez zmian merytorycznych, bez pytań o dane już otrzymane, z wychwyconymi
niespójnościami. Próba na zakończonym zleceniu: dokumenty startowe kontrahenta z Dropboxa (tylko odczyt), karta w
folderze testowym, szkic e-maila zaadresowany do użytkownika. Dane klienta są tylko w karcie (Dropbox, `.work/`) –
ten plik opisuje wyłącznie działanie programu.

## Przebieg

- Dokumenty startowe: arkusz Excel kontrahenta (dwie zakładki: wykaz z miejscami i sposobem magazynowania oraz
  wykaz z masami), opis przedsięwzięcia (DOCX), plan zagospodarowania terenu z projektu muru (PDF z CAD), wydruk
  wątku e-mail z wcześniejszej konsultacji (PDF, część stron jako zdjęcia), operat kolaudacyjny muru (skan, 11 stron).
- `nowe` → `dokument` ×5 → `przygotuj` → odczyt ×5 → `kontrole` → `excel` → `email` → szkic Gmail → `email-szkic`.
- Wszystkie polecenia przeszły bez błędu; e-mail: 28 punktów, tabela Excel: 6 arkuszy.

## Wynik względem kryteriów

| Kryterium | Wynik | Dlaczego |
|---|---|---|
| E-mail do wysłania bez zmian merytorycznych | nie | punkty 4, 24 i 25 trzeba usunąć albo przepisać (niżej: O1, O3, O4, O7) |
| Bez pytań o dane już otrzymane | nie | zdublowane wiersze wykazu odpadów pytają o postać, nazwę, miejsce i sposób, które już są (O1, O3) |
| Niespójności wychwycone | częściowo | rozbieżność miejsc między zakładkami wychwycił odczyt (uwaga do kontrahenta), nie kontrola programu; różny kod pocztowy w dokumentach – tylko uwaga odczytu; W1 zgłosił różnicę bez znaczenia |

## Obserwacje z przebiegu (Claude)

- **O1. Ten sam kod odpadu w dwóch miejscach w jednym dokumencie.** Druga zakładka arkusza przypisuje te same
  odpady do innych oznaczeń miejsc niż pierwsza. Odczyt wpisał miejsca dosłownie, więc powstało 12 dodatkowych
  wierszy (kod / inne miejsce), a e-mail pyta o brakujące kolumny każdego z nich. Program nie odróżnia „ten sam
  odpad w dwóch miejscach” od „niespójne oznaczenia”. Użytkownik w tym zleceniu potraktował drugą zakładkę jako
  błędne oznaczenia i przeniósł masy do miejsc z pierwszej. Do decyzji: reguła odczytu albo kontrola, która
  oznacza takie wiersze jako „do potwierdzenia” zamiast tworzyć nowe.
- **O2. Brak kontroli „miejsce z wykazu odpadów nie ma wiersza w wykazie miejsc”** (oznaczenie „Budynek” z drugiej
  zakładki nie jest miejscem w `miejsca.wykaz`).
- **O3. Wiersze z niepełnym kluczem z drugiego dokumentu.** Masy z wcześniejszej korespondencji (bez oznaczenia
  miejsca, kody pasujące do dwóch wierszy) dały osobne wiersze „kod / –”. E-mail prosi o ich potwierdzenie
  („16 02 13* / –”) – kontrahent nie zrozumie zapisu „–”, a liczby pochodzą z korespondencji autora. Takie wiersze
  powinny trafiać tylko do użytkownika (stan prac), nie do e-maila.
- **O4. Punkt „brakujące dane” wykazu odpadów jest bardzo długi** – wylicza każdy wiersz. Gdy kolumna jest pusta we
  wszystkich wierszach, wystarczy „dla wszystkich odpadów”.
- **O5. Palność i samonagrzewanie pytane u kontrahenta.** W gotowym operacie palność (z przelicznikiem części palnej
  i ciepłem spalania) określa autor. Do decyzji: kolumny autora albo pytanie do kontrahenta.
- **O6. Pytanie zdublowane:** kolumna „Urządzenia gaśnicze” w tabeli miejsc i osobne pytanie o stałe urządzenia
  gaśnicze.
- **O7. W1 – nazwa zakładu.** Różnica tylko w cudzysłowach (`''` zamiast `„”`) i literówce w tabliczce rysunku
  trafia do kontrahenta jako niespójność i wymienia wewnętrzne nazwy plików. Proponuję normalizację cudzysłowów i
  interpunkcji przed porównaniem.
- **O8. Brzmienie:** „dla Zakład Usług …” (mianownik nazwy, znane rozstrzygnięcie); punkty o oddymianiu i hydrantach
  powtarzają „w budynku” („Jeżeli odpady są magazynowane w budynku – czy w budynku, w którym są magazynowane
  odpady …”).
- **O9. Źródło danych według rodzaju dokumentu.** Wydruk korespondencji łączy ustalenia autora i odpowiedzi
  kontrahenta, a rodzaj `odpowiedz_email` daje wszystkim wartościom [K]. Przydałoby się źródło przy wartości w pliku
  odczytu.
- **O10. `przygotuj` dla XLSX nie oznacza scalonych komórek** – sposób magazynowania wpisany raz dla całej grupy
  wierszy w tekście widać tylko w pierwszym wierszu; odczyt mógł go pominąć.
- **O11. Plan częściowy zalicza pozycję.** Plan zagospodarowania obejmujący tylko jedno miejsce zaliczył pozycję
  „plan zagospodarowania”; o plan całego terenu poprosiła dopiero uwaga odczytu.
- **O12. Zapis karty do Dropboxa.** Karta po jednym przebiegu ma 114 KB (68 KB bez wcięć); `create_file` przyjmuje
  tylko tekst wpisany wprost. Zapis jako gzip + base64 (8,5 KB, `zlecenie-<czas>.json.gz.b64`) zadziałał i został
  sprawdzony sumą kontrolną po pobraniu. `stan-prac.md` (25 KB) nie zapisany – powstaje z karty. Do wprowadzenia:
  polecenie eksportu i importu karty w tej postaci i zmiana umiejętności.
- **O13. Korespondencja z kontrahentem nie w podłączonej skrzynce Gmail** – krok „przyszły dokumenty” nie znalazł
  żadnego wątku; dokumenty były tylko w Dropboxie.
- **O14. Pobieranie z Dropboxa** działa tylko w ciągu 30 minut od wiadomości użytkownika – przebieg trzeba
  zaczynać od pobrania plików.
- Działało: rejestr i odczyt pięciu różnych rodzajów plików (XLSX, DOCX, PDF z tekstem, PDF ze zdjęciami, skan),
  przeliczenie mas, zaliczenie dokumentów startowych, warunkowe pytania („jeżeli w zakładzie są…”), uwagi do
  dokumentów w e-mailu, tabela Excel z wypełnionymi danymi, szkic z załącznikiem.

## Uwagi użytkownika

- 2026-12-12: palność i samonagrzewanie odpadów ustala autor – nie są pytaniem do kontrahenta (O5).
- 2026-12-12: szkice i korespondencja – skrzynka firmowa. Po przełączeniu konta Gmail w ustawieniach łączników
  skrzynka firmowa była widoczna w tej samej sesji (bez nowej sesji); wątki z kontrahentem są w niej (O13).
- 2026-12-12: reguła odczytu dwóch zakładek z różnymi oznaczeniami miejsc (O1) – zatwierdzona na stałe;
  różnica sumy mas i masy łącznej (M1/M2) – uwaga dla autora, nie pytanie do kontrahenta.

Wyniki próby 2 (ten sam materiał po poprawkach, poczta firmowa): `docs/proba-2.md`.
