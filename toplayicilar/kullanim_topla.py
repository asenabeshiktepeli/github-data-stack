"""Hype vs. Usage toplayicisi: paket indirmeleri (pypistats, npm) ve GitHub yildizlari.

Kaynaklar (resmi, ucretsiz, scraping yok):
  - https://pypistats.org/api/packages/<paket>/overall?mirrors=false  (son ~180 gun, gunluk)
  - https://api.npmjs.org/downloads/range/<bas>:<bit>/<paket>         (gunluk)
  - https://api.github.com/repos/<sahip>/<repo>                        (bugunku yildiz sayisi)
Cikti: <klasor>/pypi_gunluk.csv, npm_gunluk.csv, arac_github_gunluk.csv (tarih+anahtar ile upsert).
Kullanim: python toplayicilar/kullanim_topla.py [csv_klasoru]
Hata olursa tek araci atlar, rapor eder; boru hattini durdurmaz."""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = os.path.join(KOK, "seeds", "araclar.csv")
VARSAYILAN_KLASOR = os.path.join(os.path.expanduser("~"), "Desktop", "github-veri", "data")
BEKLE = 1.5  # saniye; servisleri yormamak icin


def araclar(yol=SEED):
    with open(yol, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "github-data-stack (hype-vs-usage)", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def parse_pypi(j, paket):
    """pypistats 'overall' yanitindan yalnizca aynasiz (without_mirrors) gunluk satirlar."""
    return [(d["date"], paket, int(d["downloads"])) for d in j.get("data", []) if d.get("category") == "without_mirrors"]


def parse_npm(j, paket):
    return [(d["day"], paket, int(d["downloads"])) for d in j.get("downloads", [])]


def upsert(yol, baslik, satirlar, anahtar_sayisi):
    """Ayni anahtar (ilk anahtar_sayisi sutun) varsa yenisiyle degistirir; dosyayi tarihe gore sirali yazar."""
    mevcut = {}
    if os.path.exists(yol):
        with open(yol, encoding="utf-8", newline="") as f:
            for r in csv.reader(f):
                if r and r != baslik:
                    mevcut[tuple(r[:anahtar_sayisi])] = r
    for r in satirlar:
        r = [str(x) for x in r]
        mevcut[tuple(r[:anahtar_sayisi])] = r
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(baslik)
        w.writerows(sorted(mevcut.values()))
    return len(mevcut)


def topla(klasor, bugun=None, getter=_get):
    bugun = bugun or dt.date.today()
    liste = araclar()
    pypi, npm, gh, hatalar = [], [], [], []
    token = os.environ.get("GH_DATA_TOKEN")
    gh_baslik = {"Authorization": f"Bearer {token}"} if token else {}
    for a in liste:
        try:
            if a["ekosistem"] == "pypi":
                pypi += parse_pypi(getter(f"https://pypistats.org/api/packages/{a['paket']}/overall?mirrors=false"), a["paket"])
            else:
                bas = (bugun - dt.timedelta(days=180)).isoformat()
                npm += parse_npm(getter(f"https://api.npmjs.org/downloads/range/{bas}:{bugun.isoformat()}/{a['paket']}"), a["paket"])
        except Exception as e:  # noqa: BLE001
            hatalar.append(f"{a['ekosistem']}:{a['paket']}: {e}")
        time.sleep(BEKLE)
    for repo in sorted({a["github_repo"] for a in liste}):
        try:
            j = getter(f"https://api.github.com/repos/{repo}", gh_baslik)
            gh.append((bugun.isoformat(), repo, j["stargazers_count"], j["forks_count"], j["open_issues_count"]))
        except Exception as e:  # noqa: BLE001
            hatalar.append(f"github:{repo}: {e}")
        time.sleep(BEKLE / 5)
    os.makedirs(klasor, exist_ok=True)
    n1 = upsert(os.path.join(klasor, "pypi_gunluk.csv"), ["date", "package", "downloads"], pypi, 2)
    n2 = upsert(os.path.join(klasor, "npm_gunluk.csv"), ["date", "package", "downloads"], npm, 2)
    n3 = upsert(os.path.join(klasor, "arac_github_gunluk.csv"), ["date", "repo", "stars", "forks", "open_issues"], gh, 2)
    print(f"pypi: {len(pypi)} yeni satir (toplam {n1}) | npm: {len(npm)} (toplam {n2}) | github: {len(gh)} repo (toplam {n3})")
    for h in hatalar:
        print("  UYARI", h)
    return hatalar


if __name__ == "__main__":
    topla(sys.argv[1] if len(sys.argv) > 1 else VARSAYILAN_KLASOR)
