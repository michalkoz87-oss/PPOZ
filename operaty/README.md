# Kreator operatów

Aplikacja do opracowywania operatów przeciwpożarowych dla miejsc magazynowania odpadów. Prowadzi od wykazu
odpadów, przez gęstość obciążenia ogniowego i kontrole przepisów, do dokumentu Word. Działa jako prywatny
artefakt Claude; operaty zapisują się w jego bazie na koncie autora.

Bez bundlera: moduły JS w `js/`, styl w `css/`. Jedyna biblioteka to pdf.js 4.10.38 (Apache 2.0) w `biblioteki/pdfjs/`,
wczytywana dopiero przy otwarciu pliku PDF; pliki `.mjs` z paczki `pdfjs-dist/legacy/build` mają zmienioną nazwę na `.js`.

| Plik | Rola |
|---|---|
| `js/model.js` | dane operatu, kolumny tabel, aktualizacja z poprzedniego operatu |
| `js/obliczenia.js` | Qd (PN-B-02852:2001), woda, klasa odporności pożarowej, sumy mas, zmiany wykazu |
| `js/kontrole.js` | reguły rozporządzenia z 19.02.2020 i spójności danych; `NIE_SPRAWDZA` wymienia pominięte wymagania |
| `js/tresc.js` | teksty rozdziałów, tabele, lista braków, lista aktów prawnych |
| `js/docx.js`, `js/zip.js` | dokument Word |
| `js/wklejka.js`, `js/karta.js` | wykaz z Excela, karta zlecenia z programu `opracowania` |
| `js/dokumenty.js` | tekst z PDF, DOCX, XLSX i TXT, obrazy stron bez tekstu, podział na części |
| `js/odczyt.js` | polecenie dla Claude, sprawdzenie cytatów i jednostek, propozycje, źródła przyjętych wartości |
| `js/wiadomosc.js` | szkic wiadomości do klienta o brakach (tylko do skopiowania) |
| `js/magazyn.js`, `js/app.js` | zapis i ekrany |

```bash
npm test                                      # obliczenia, kontrole, treść, wczytywanie
NODE_PATH=$(npm root -g) npm run ekran        # przejście przez aplikację w przeglądarce (Playwright)
```

Odczyt dokumentów: wartość bez cytatu odnalezionego w dokumencie jest odrzucana, a do operatu trafia tylko to, co zaznaczy
autor. Artefakt wymaga zdolności `db`, `downloads` i `sample` z obrazami.

Zasady: aplikacja nie rozstrzyga przekroczeń ani sprzeczności, brak danych pokazuje jako
`[DO UZUPEŁNIENIA: …]`, a dane klientów nie trafiają do repozytorium ani do testów.
Reguły odpadowe są takie same jak w `opracowania/zlecenia/kontrole/odpady2020.py`; zmianę przepisu trzeba
wprowadzić w obu miejscach.
