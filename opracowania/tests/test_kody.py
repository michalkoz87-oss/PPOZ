import pytest

from zlecenia.kody import czy_niebezpieczny, normalizuj_kod


@pytest.mark.parametrize("w", ["150110*", "15.01.10*", "15 01 10 *", "15 01 10*", " 15-01-10* "])
def test_normalizuj_kod(w):
    assert normalizuj_kod(w) == "15 01 10*"


@pytest.mark.parametrize("w", ["150101", "15 01 01", "15.01.01"])
def test_normalizuj_kod_bez_gwiazdki(w):
    assert normalizuj_kod(w) == "15 01 01"


@pytest.mark.parametrize("w", ["1501", "15 01 10 1", "abc", "", "15 01 1O", "ex 15 01 01", "15 01* 10"])
def test_normalizuj_kod_zly(w):
    with pytest.raises(ValueError):
        normalizuj_kod(w)


def test_kod_niebezpieczny():
    assert czy_niebezpieczny("15 01 10*") and not czy_niebezpieczny("15 01 01")


def test_kod_niebezpieczny_dowolny_zapis():
    assert czy_niebezpieczny("150110 *")
