"""Kody odpadów wg katalogu odpadów: zapis kanoniczny „15 01 10*”."""
import re

_SEPARATORY = re.compile(r"[\s.\-]")


def normalizuj_kod(kod: str) -> str:
    """Zwraca kod w zapisie „XX XX XX” z gwiazdką dla odpadów niebezpiecznych.

    Kod z literami (np. „ex 15 01 01”) jest odrzucany: dopisek „ex” zawęża rodzaj odpadu
    i nie może zniknąć po cichu – trafia do nazwy odpadu, a kod podaje się bez niego.
    """
    tekst = (kod or "").strip()
    gwiazdka = tekst.endswith("*")
    cyfry = _SEPARATORY.sub("", tekst.rstrip("*").strip())
    if not re.fullmatch(r"\d{6}", cyfry):
        raise ValueError(f"Kod odpadu musi mieć 6 cyfr (opcjonalnie z „*”): {kod!r}")
    return f"{cyfry[:2]} {cyfry[2:4]} {cyfry[4:]}" + ("*" if gwiazdka else "")


def czy_niebezpieczny(kod: str) -> bool:
    return normalizuj_kod(kod).endswith("*")
