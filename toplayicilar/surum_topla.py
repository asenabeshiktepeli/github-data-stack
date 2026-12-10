"""Collect release dates for the Hype vs. Usage tools from the package registries.

Sources (official, no key): PyPI JSON API (pypi.org/pypi/<pkg>/json, upload_time of each release)
and the npm registry (registry.npmjs.org/<pkg>, the "time" map). The registry date is the moment
users could install the release, which is what a download curve reacts to.

Writes public_data/surumler.csv: ekosistem, paket, surum, surum_turu, yayin_tarihi (UTC date).
Pre-releases (a, b, rc, dev, alpha, beta, canary, next, ...) are skipped. Only the last 400 days are kept.
Usage: python toplayicilar/surum_topla.py [output_folder]
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "seeds" / "araclar.csv"
FIELDS = ["ekosistem", "paket", "surum", "surum_turu", "yayin_tarihi"]
PRE = re.compile(r"(a|b|rc|dev|alpha|beta|pre|canary|next|nightly|insiders|experimental|snapshot)\d*", re.I)
KEEP_DAYS = 400


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "github-data-stack/0.1 (release radar)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def kind(version):
    """major / minor / patch from the first three numbers; None for pre-releases or odd versions."""
    if "-" in version or PRE.search(version.split("+")[0].split(".", 3)[-1] if "." in version else version):
        return None
    nums = re.findall(r"\d+", version)
    if len(nums) < 2 or not re.fullmatch(r"\d+(\.\d+){1,3}", version.split("+")[0]):
        return None
    nums = [int(n) for n in nums[:3]] + [0] * (3 - len(nums[:3]))
    if nums[1] == 0 and nums[2] == 0:
        return "major"
    return "minor" if nums[2] == 0 else "patch"


def pypi_releases(pkg, getter):
    data = getter(f"https://pypi.org/pypi/{urllib.parse.quote(pkg)}/json")
    for ver, files in (data.get("releases") or {}).items():
        times = [f.get("upload_time_iso_8601") or f.get("upload_time") for f in files if not f.get("yanked")]
        times = [t for t in times if t]
        if times:
            yield ver, min(times)[:10]


def npm_releases(pkg, getter):
    data = getter("https://registry.npmjs.org/" + urllib.parse.quote(pkg, safe="@"))
    for ver, t in (data.get("time") or {}).items():
        if ver not in ("created", "modified") and ver in (data.get("versions") or {}):
            yield ver, t[:10]


def packages():
    with open(SEED, encoding="utf-8") as f:
        return sorted({(r["ekosistem"], r["paket"]) for r in csv.DictReader(f)})


def topla(out_dir="public_data", getter=get_json, pause=1.0, today=None):
    today = today or datetime.now(timezone.utc).date()
    cutoff = (today - timedelta(days=KEEP_DAYS)).isoformat()
    rows, errors = [], []
    for eko, pkg in packages():
        try:
            src = pypi_releases(pkg, getter) if eko == "pypi" else npm_releases(pkg, getter)
            for ver, day in src:
                k = kind(ver)
                if k and day >= cutoff:
                    rows.append({"ekosistem": eko, "paket": pkg, "surum": ver, "surum_turu": k, "yayin_tarihi": day})
        except Exception as e:
            errors.append(f"{eko}/{pkg}: {e!r}")
        time.sleep(pause)
    rows.sort(key=lambda r: (r["ekosistem"], r["paket"], r["yayin_tarihi"], r["surum"]))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "surumler.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows, errors


if __name__ == "__main__":
    rows, errors = topla(sys.argv[1] if len(sys.argv) > 1 else "public_data")
    print(f"releases: {len(rows)}; errors: {errors}")
    if len(errors) > 5:
        sys.exit("too many errors")
