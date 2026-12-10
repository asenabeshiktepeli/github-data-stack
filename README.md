# GitHub Data Stack — dbt + DuckDB medallion pipeline

[![dbt tests](https://github.com/asenabeshiktepeli/github-data-stack/actions/workflows/dbt.yml/badge.svg)](https://github.com/asenabeshiktepeli/github-data-stack/actions/workflows/dbt.yml)
[![daily data](https://github.com/asenabeshiktepeli/github-data-stack/actions/workflows/daily.yml/badge.svg)](https://github.com/asenabeshiktepeli/github-data-stack/actions/workflows/daily.yml)

A small, fully local data stack that tracks my own GitHub repositories (traffic, clones, referrers) and the wider GitHub trend of newly created repositories. It runs every morning on my laptop, tests every layer, and only builds the reporting tables when the tests pass.

Built to learn and show modern data engineering practice on real data: layered modelling, data tests, contracts and freshness checks.

## Architecture

```mermaid
flowchart LR
  A[GitHub REST API<br/>own repos + Search API] -->|daily CSV| B[(Bronze<br/>raw, all text)]
  B --> C[(Silver<br/>staging views:<br/>types, cleaning)]
  C --> D[(Gold<br/>tested marts)]
  D --> E[Analysis]
```

| Layer | What happens | Where |
|---|---|---|
| Bronze | CSVs loaded as text, with load time and source file | `yukle.py` |
| Silver | Types, cleaning, labels (e.g. referrer type) | `models/staging/` |
| Gold | Reporting tables with enforced contracts | `models/marts/` |

## Models (names are in Turkish)

- `gunluk_trafik` — daily views and clones per repo
- `repo_performansi` — last 7 days vs previous 7 days per repo
- `trafik_kaynaklari` — where visitors come from (own site, GitHub, LinkedIn, search, other)
- `trend_konular` / `trend_diller` — topics and languages of the most-starred new repos
- `yukselen_repolar` — fastest-rising repos between two daily snapshots

## Quality checks

- 6 Python unit tests for the loader (pytest) and 26 data tests (unique keys, not null, accepted values, custom non-negative and unique-combination tests)
- Data contracts on gold tables
- Source freshness: warn after 2 days, error after 7
- Gold models are skipped automatically if an upstream test fails

## Run

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install dbt-core dbt-duckdb duckdb
.\calistir.ps1   # load bronze -> dbt build -> freshness -> docs
```

The CSV collectors (GitHub REST + Search API) run before this, scheduled daily with Windows Task Scheduler. Data files and the database are not committed.

## What I learned

- GitHub keeps traffic data for only 14 days, so the pipeline keeps its own history with daily snapshots.
- Raw counts can mislead. Checking a trend claim against GitHub search showed one topic grew 17x in a month, yet fewer than 0.2% of those new repos reached 50 stars: volume is not interest.
- Tests that block the gold layer caught a deliberately injected duplicate before it reached the reports.

## CI

Every push runs the full pipeline on GitHub Actions with a small synthetic dataset in `ci/sample_data`: bronze load, all models and all 26 data tests.

## Hype vs. Usage

Do the AI and data tools people talk about get used? For 20 tools (15 PyPI, 5 npm), the pipeline compares **interest** (GitHub stars of the tool's main repository) with **usage** (package downloads over the last 30 days).

- Sources: [pypistats.org](https://pypistats.org) (downloads without mirrors), the [npm downloads API](https://github.com/npm/registry/blob/main/docs/download-counts.md) and the GitHub REST API. No scraping.
- Package names and repositories are checked against the official PyPI and npm records (`seeds/araclar.csv`). Where the package repo differs from the project's main repo (DuckDB), the main repo is used for stars and the reason is noted.
- For LangChain, LlamaIndex, CrewAI and Pydantic AI, usage is counted on the core package (langchain-core, llama-index-core, crewai-core, pydantic-ai-slim): the main package depends on it, so every install is counted once. Plugins also depend on the core package, so this measures the tool's ecosystem.
- `hype_kullanim`: ranks within each ecosystem and within each category (frameworks with frameworks, SDKs with SDKs, because SDKs are pulled in as dependencies and rarely starred); `hype_farki` > 0 means a tool ranks higher on stars than on downloads.
- `indirme_haftalik`: complete weeks only.
- Limits: downloads include CI runs and automated installs, and stars can be bought. Read the ranks and the changes, not the absolute numbers. PyPI and npm downloads are not compared with each other.

## Panel

Interactive Hype vs. Usage panel (Streamlit):

```bash
pip install -r requirements-app.txt
streamlit run app.py
```

## Live

A GitHub Actions job (`.github/workflows/daily.yml`) runs every morning: it collects GitHub stars and PyPI/npm downloads for the 20 tools, rebuilds the dbt models and commits the result to `public_data/hype_kullanim.csv`. The public page `public/hype_app.py` reads that file: **https://hype-vs-usage.streamlit.app** Only public package and repository statistics are collected in the cloud; personal GitHub traffic stays on the local machine.

### Release Radar and Claim Check

- **Release Radar** (`models/marts/surum_etkisi.sql`): for every major/minor release of the 20 tools (dates from the PyPI and npm registries), average daily downloads 14 days before vs 14 days after, minus the median change of the other tools in the same ecosystem over the same days. Releases within 14 days of another release are flagged, because their effects cannot be separated.
- **Claim Check** (`public/claims.yml`): common beliefs about AI and data tools, each with a SQL test that runs against the daily data and returns a verdict. Add a claim by adding an entry.
- Both are pages of the live app: https://hype-vs-usage.streamlit.app
