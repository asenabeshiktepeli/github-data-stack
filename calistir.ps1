# Veri yığınını uçtan uca çalıştırır: BRONZE (yükleme) → SILVER/GOLD (dbt) → testler → dokümantasyon
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
.\.venv\Scripts\python toplayicilar\kullanim_topla.py
.\.venv\Scripts\python yukle.py
.\.venv\Scripts\dbt build --profiles-dir .
if ($LASTEXITCODE -ne 0) { Write-Host "`nTESTLERDEN BIRI BASARISIZ: gold tablolari guncellenmedi. Yukaridaki FAIL satirina bak." -ForegroundColor Red; exit 1 }
.\.venv\Scripts\dbt source freshness --profiles-dir .
.\.venv\Scripts\dbt docs generate --profiles-dir . | Out-Null
Write-Host "`nTAMAM: tum katmanlar ve testler gecti." -ForegroundColor Green
