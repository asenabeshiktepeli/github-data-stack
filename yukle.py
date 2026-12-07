"""BRONZE katmanı: GitHub CSV dosyalarını hiç değiştirmeden DuckDB'ye yükler.
Her satıra yüklenme zamanı ve kaynak dosya adı eklenir (soy kütüğü / lineage).
Kullanım:  python yukle.py [csv_klasoru]   (varsayılan: Masaüstü\\github-veri\\data)"""
import datetime as dt
import os
import sys

import duckdb

KLASOR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Desktop", "github-veri", "data")
DOSYALAR = {
    "repolar": "repolar_gunluk.csv",
    "goruntulenme": "goruntulenme_gunluk.csv",
    "klon": "klon_gunluk.csv",
    "yonlendiren": "yonlendiren_siteler.csv",
    "trend": "trend_gunluk.csv",
}

con = duckdb.connect("veri.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
simdi = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
print(f"Kaynak klasör: {KLASOR}")
for tablo, dosya in DOSYALAR.items():
    yol = os.path.join(KLASOR, dosya)
    if not os.path.exists(yol):
        print(f"  ⚠️ {dosya} yok, atlandı")
        continue
    # Ham veri: tüm sütunlar metin olarak alınır; tip dönüşümü SILVER katmanının işi.
    con.execute(f"""
        CREATE OR REPLACE TABLE bronze.{tablo} AS
        SELECT *, ?::TIMESTAMP AS _yuklenme_zamani, ? AS _kaynak_dosya
        FROM read_csv(?, all_varchar = true, header = true)
    """, [simdi, dosya, yol])
    n = con.execute(f"SELECT count(*) FROM bronze.{tablo}").fetchone()[0]
    print(f"  ✅ bronze.{tablo:13} {n:>6} satır  ← {dosya}")
con.close()
