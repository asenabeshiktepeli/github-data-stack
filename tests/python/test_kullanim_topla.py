"""Hype vs. Usage toplayicisinin birim testleri (ag yok: sahte getter)."""
import csv
import datetime as dt
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KOK, "toplayicilar"))
import kullanim_topla as kt  # noqa: E402

kt.BEKLE = 0  # testte bekleme yok
BUGUN = dt.date(2026, 12, 8)


def sahte_getter(url, headers=None):
    if "pypistats.org" in url:
        if "/great-expectations/" in url:
            raise OSError("404")  # bir aracin hatasi digerlerini durdurmamali
        return {"data": [
            {"category": "with_mirrors", "date": "2026-12-06", "downloads": 999},
            {"category": "without_mirrors", "date": "2026-12-06", "downloads": 100},
            {"category": "without_mirrors", "date": "2026-12-07", "downloads": 120},
        ]}
    if "api.npmjs.org" in url:
        return {"downloads": [{"day": "2026-12-06", "downloads": 50}, {"day": "2026-12-07", "downloads": 60}]}
    if "api.github.com" in url:
        return {"stargazers_count": 1000, "forks_count": 10, "open_issues_count": 3}
    raise AssertionError(url)


def oku(yol):
    with open(yol, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_aynalar_haric_tutulur():
    satirlar = kt.parse_pypi(sahte_getter("https://pypistats.org/api/packages/x/overall"), "x")
    assert [r[2] for r in satirlar] == [100, 120]


def test_seed_eslestirmesi_tutarli():
    liste = kt.araclar()
    assert len({a["arac"] for a in liste}) == len(liste)
    assert {a["ekosistem"] for a in liste} <= {"pypi", "npm"}
    assert all(a["github_repo"].count("/") == 1 for a in liste)


def test_topla_dosyalari_yazar_ve_hatayi_raporlar(tmp_path):
    hatalar = kt.topla(str(tmp_path), bugun=BUGUN, getter=sahte_getter)
    assert len(hatalar) == 1 and "great-expectations" in hatalar[0]
    pypi = oku(tmp_path / "pypi_gunluk.csv")
    npm = oku(tmp_path / "npm_gunluk.csv")
    gh = oku(tmp_path / "arac_github_gunluk.csv")
    n_pypi = sum(a["ekosistem"] == "pypi" for a in kt.araclar())
    n_npm = sum(a["ekosistem"] == "npm" for a in kt.araclar())
    assert len(pypi) == (n_pypi - 1) * 2
    assert len(npm) == n_npm * 2
    assert len(gh) == len({a["github_repo"] for a in kt.araclar()})
    assert {r["date"] for r in gh} == {"2026-12-08"}


def test_tekrar_calistirma_cift_kayit_uretmez(tmp_path):
    kt.topla(str(tmp_path), bugun=BUGUN, getter=sahte_getter)
    ilk = len(oku(tmp_path / "pypi_gunluk.csv"))
    kt.topla(str(tmp_path), bugun=BUGUN, getter=sahte_getter)
    assert len(oku(tmp_path / "pypi_gunluk.csv")) == ilk


def test_upsert_yeni_degeri_yazar(tmp_path):
    yol = str(tmp_path / "x.csv")
    kt.upsert(yol, ["date", "package", "downloads"], [("2026-12-07", "a", 1)], 2)
    kt.upsert(yol, ["date", "package", "downloads"], [("2026-12-07", "a", 5)], 2)
    assert oku(yol) == [{"date": "2026-12-07", "package": "a", "downloads": "5"}]
