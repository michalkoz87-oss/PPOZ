# Obieg plików: Dropbox / Gmail ↔ sesja programu

Sprawdzone 11.12.2026 w sesji Claude Code (chmura). Folder testowy: `/2026/_test programu zleceń`.

| Operacja | Jak | Wynik | Uwagi |
|---|---|---|---|
| Utworzenie folderu w Dropboxie | `mcp__Dropbox__create_folder` (`path`, rodzic musi istnieć) | działa | każdy poziom osobno |
| Pobranie pliku z Dropboxa | `mcp__Dropbox__get_files` (`file_ids: ["id:…"]`, do 10 naraz) | **działa** – kopia trafia do `/mnt/user-data/connector-downloads/<uuid>/download-<los>.<ext>`; nazwę oryginalną podaje wynik `get_files` | plik bajt w bajt (xlsx otwiera się w openpyxl); ścieżkę podaje komunikat systemowy po wywołaniu; kopia może dojść z opóźnieniem |
| Pobranie przez jednorazowy link | `mcp__Dropbox__download_link` + `curl` | **nie działa** – proxy odrzuca host `*.dl.dropboxusercontent.com` (subdomena losowa, poza listą dozwolonych) | nie używać; `get_files` wystarcza |
| Zapis pliku binarnego do Dropboxa (xlsx, docx, dxf, pdf) | `mcp__Dropbox__put_file` | **nie działa** – klient odmawia: „needs to send or receive a file in a way that this call did not offer. File transfers may be off here” | ograniczenie środowiska, nie sieci |
| Zapis pliku tekstowego do Dropboxa (json, md, csv) | `mcp__Dropbox__create_file` (`path`, `content` ≤ 5 MB) | działa (UTF-8, polskie znaki OK) | **tylko tworzenie** – istniejącego pliku nie nadpisze (`ALREADY_EXISTS`) |
| Wyszukanie / lista plików | `mcp__Dropbox__search`, `mcp__Dropbox__list_folder` | działa | |
| Załącznik z Gmaila | `mcp__Gmail__get_message` (lista) → `mcp__Gmail__download_gmail_attachment` (`messageId`, `filename` albo `attachmentIndex`) | działa – plik w `/root/.claude/projects/<projekt>/<sesja>/tool-results/mcp-Gmail-blob-<n>.<ext>` (ścieżka w wyniku) | limit 12 MB na plik; bez `filename` narzędzie zwraca listę z numerami |
| Szkic e-maila z załącznikiem | `mcp__Gmail__create_draft`, załącznik `{"content": "sha256:<hex>:<ścieżka>", "filename": …, "mimeType": …}` | szkic tworzony; API nie pokazuje załączników szkicu – obecność załącznika sprawdzić w Gmailu | limit 25 MB łącznie |

## Blokady i obejście

1. **Brak zapisu plików binarnych do Dropboxa.** Tabela Excel dla kontrahenta (a w kolejnych etapach Word, DXF, PDF) nie może trafić do Dropboxa z sesji.
   - Tabela Excel idzie jako załącznik szkicu e-maila (to wystarcza do wysłania kontrahentowi).
   - Kopia do `02 dla kontrahenta/` – ręcznie przez użytkownika albo przez folder komputera użytkownika podłączony do sesji (Remote Control) – obecnie foldery komputera MICHAL-ASUS nie są udostępnione sesjom w chmurze.
2. **Pliki tekstowe tylko tworzone, nie nadpisywane.** Karta zlecenia zapisywana jako kolejne wersje: `karta/zlecenie-<RRRRMMDD-HHMMSS>.json` oraz `stan-prac-<RRRRMMDD-HHMMSS>.md`; program przy starcie bierze najnowszą wersję (sortowanie po nazwie).
