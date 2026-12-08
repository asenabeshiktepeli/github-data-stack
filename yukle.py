"""BRONZE katmanı: GitHub CSV dosyalarını hiç değiştirmeden DuckDB'ye yükler.
Her satıra yüklenme zamanı ve kaynak dosya adı eklenir (soy kütüğü / lineage).
Kullanım:  python yukle.py [csv_klasoru]   (varsayılan: Masaüstü\\github-veri\\data)"""
import datetime as dt
import os
import sys

import duckdb

VARSAYILAN_KLASOR = os.path.join(os.path.expanduser("~"), "Desktop", "github-veri", "data")
DOSYALAR = {
    "repolar": "repolar_gunluk.csv",
    "goruntulenme": "goruntulenme_gunluk.csv",
    "klon": "klon_gunluk.csv",
    "yonlendiren": "yonlendiren_siteler.csv",
    "trend": "trend_gunluk.csv",
    "pypi": "pypi_gunluk.csv",
    "npm": "npm_gunluk.csv",
    "arac_github": "arac_github_gunluk.csv",
}


def yukle(klasor, db_yolu="veri.duckdb", simdi=None):
    """CSV'leri bronze şemasına yükler; {tablo: satır_sayısı} döndürür. Eksik dosya atlanır."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    sonuc = {}
    con = duckdb.connect(db_yolu)
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        for tablo, dosya in DOSYALAR.items():
            yol = os.path.join(klasor, dosya)
            if not os.path.exists(yol):
                print(f"  ⚠️ {dosya} yok, atlandı")
                continue
            # Ham veri: tüm sütunlar metin olarak alınır; tip dönüşümü SILVER katmanının işi.
            con.execute(f"""
                CREATE OR REPLACE TABLE bronze.{tablo} AS
                SELECT *, ?::TIMESTAMP AS _yuklenme_zamani, ? AS _kaynak_dosya
                FROM read_csv(?, all_varchar = true, header = true, delim = ',', quote = '"', escape = '"')
            """, [simdi, dosya, yol])
            n = con.execute(f"SELECT count(*) FROM bronze.{tablo}").fetchone()[0]
            sonuc[tablo] = n
            print(f"  ✅ bronze.{tablo:13} {n:>6} satır  ← {dosya}")
    finally:
        con.close()
    return sonuc


if __name__ == "__main__":
    klasor = sys.argv[1] if len(sys.argv) > 1 else VARSAYILAN_KLASOR
    print(f"Kaynak klasör: {klasor}")
    yukle(klasor)
