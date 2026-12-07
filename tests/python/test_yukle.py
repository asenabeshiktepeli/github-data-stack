"""Bronze yükleyicisinin (yukle.py) birim testleri."""
import datetime as dt
import os
import shutil
import sys

import duckdb
import pytest

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KOK)
from yukle import DOSYALAR, yukle  # noqa: E402

ORNEK = os.path.join(KOK, "ci", "sample_data")
SABIT_ZAMAN = dt.datetime(2026, 12, 7, 9, 0, 0)


@pytest.fixture
def db(tmp_path):
    return str(tmp_path / "test.duckdb")


def test_tum_tablolar_yuklenir(db):
    sonuc = yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    assert set(sonuc) == set(DOSYALAR)
    assert all(n > 0 for n in sonuc.values())


def test_satir_sayisi_csv_ile_ayni(db):
    sonuc = yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    for tablo, dosya in DOSYALAR.items():
        with open(os.path.join(ORNEK, dosya), encoding="utf-8") as f:
            csv_satir = sum(1 for _ in f) - 1  # başlık hariç
        assert sonuc[tablo] == csv_satir, tablo


def test_ham_sutunlar_metin_olarak_kalir(db):
    yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    con = duckdb.connect(db)
    tipler = con.execute("""
        SELECT DISTINCT data_type FROM information_schema.columns
        WHERE table_schema = 'bronze' AND column_name NOT LIKE '\\_%' ESCAPE '\\'
    """).fetchall()
    con.close()
    assert tipler == [("VARCHAR",)]


def test_soy_kutugu_sutunlari_eklenir(db):
    yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    con = duckdb.connect(db)
    zaman, kaynak = con.execute(
        "SELECT DISTINCT _yuklenme_zamani, _kaynak_dosya FROM bronze.repolar").fetchone()
    con.close()
    assert zaman == SABIT_ZAMAN
    assert kaynak == "repolar_gunluk.csv"


def test_eksik_dosya_atlanir_digerleri_yuklenir(db, tmp_path):
    klasor = tmp_path / "eksik"
    shutil.copytree(ORNEK, klasor)
    os.remove(klasor / "trend_gunluk.csv")
    sonuc = yukle(str(klasor), db, simdi=SABIT_ZAMAN)
    assert "trend" not in sonuc
    assert len(sonuc) == len(DOSYALAR) - 1


def test_tekrar_yukleme_cift_kayit_uretmez(db):
    ilk = yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    ikinci = yukle(ORNEK, db, simdi=SABIT_ZAMAN)
    assert ilk == ikinci
