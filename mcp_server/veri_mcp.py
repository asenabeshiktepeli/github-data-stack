"""MCP server for the GitHub data stack: lets an AI assistant (e.g. Claude Desktop) read veri.duckdb.

Read-only by design: the database is opened with read_only=True for every call, and run_sql accepts
a single SELECT/WITH/DESCRIBE/SHOW statement. Results are capped at 200 rows.
Personal traffic data stays on this computer: the server runs locally over stdio.

Run (for testing):  python veri_mcp.py
"""
import os
import re
from pathlib import Path

import duckdb
from mcp.server.mcpserver import MCPServer

DB = Path(os.environ.get("VERI_DB", Path(__file__).resolve().parent / "veri.duckdb"))
MAX_ROWS = 200

server = MCPServer(
    name="veri-yigini",
    instructions=(
        "Read-only access to Asena's GitHub data stack (DuckDB). Gold tables: gunluk_trafik (daily views, "
        "unique visitors, clones of her GitHub repos), repo_performansi, trafik_kaynaklari (referrers), "
        "hype_kullanim (stars vs downloads of 20 AI/data tools), surum_etkisi (Release Radar), "
        "indirme_haftalik, trend_* and yukselen_repolar. Column names are Turkish. Prefer the summary tools; "
        "use run_sql for anything else, after describe_table. Downloads are install volume, not people."
    ),
)


def _query(sql: str, params: list | None = None) -> list[dict]:
    with duckdb.connect(str(DB), read_only=True) as c:
        cur = c.execute(sql, params or [])
        cols = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
    return [{k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in zip(cols, r)} for r in rows]


@server.tool(description="List the tables in the data stack with their schema and row count.")
def list_tables() -> list[dict]:
    tabs = _query("select table_schema, table_name from information_schema.tables "
                  "where table_schema in ('bronze','silver','gold') order by 1, 2")
    for t in tabs:
        t["rows"] = _query(f'select count(*) as n from "{t["table_schema"]}"."{t["table_name"]}"')[0]["n"]
    return tabs


@server.tool(description="Columns and types of one table, e.g. table='gold.gunluk_trafik'.")
def describe_table(table: str) -> list[dict]:
    schema, _, name = table.partition(".")
    if not name:
        schema, name = "gold", schema
    return _query("select column_name, data_type from information_schema.columns "
                  "where table_schema = ? and table_name = ? order by ordinal_position", [schema, name])


_ALLOWED = re.compile(r"^\s*(select|with|describe|show|summarize)\b", re.I)
_FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|export|import|install|load|pragma|set|call)\b", re.I)


@server.tool(description="Run one read-only SQL query (DuckDB dialect) and return up to 200 rows. "
                         "Only SELECT/WITH/DESCRIBE/SHOW/SUMMARIZE; tables are schema-qualified, e.g. gold.hype_kullanim.")
def run_sql(sql: str) -> list[dict]:
    s = sql.strip().rstrip(";")
    if ";" in s or not _ALLOWED.match(s) or _FORBIDDEN.search(re.sub(r"'[^']*'", "''", s)):
        raise ValueError("Only a single read-only SELECT/WITH/DESCRIBE/SHOW/SUMMARIZE statement is allowed.")
    return _query(s)


@server.tool(description="Views, unique visitors and clones of my GitHub repos over the last N days (default 14), "
                         "plus the top referrers. Clones include CI and bots.")
def github_traffic(days: int = 14) -> dict:
    days = max(1, min(int(days), 365))
    totals = _query("select sum(goruntulenme) as views, sum(tekil_ziyaretci) as unique_visitors_sum_of_daily, "
                    "sum(klon) as clones, count(*) filter (where goruntulenme > 0) as days_with_views, "
                    "min(cast(gun as date)) as from_day, max(cast(gun as date)) as to_day "
                    "from gold.gunluk_trafik where cast(gun as date) > (select max(cast(gun as date)) from gold.gunluk_trafik) - cast(? as integer)",
                    [days])[0]
    daily = _query("select cast(gun as date) as day, goruntulenme as views, tekil_ziyaretci as unique_visitors, klon as clones "
                   "from gold.gunluk_trafik order by gun desc limit ?", [days])
    try:
        referrers = _query("select * from gold.trafik_kaynaklari limit 20")
    except Exception:
        referrers = []
    return {"totals": totals, "daily": daily, "referrers": referrers}


@server.tool(description="Stars vs downloads for one tool or all tools (Hype vs. Usage). tool: part of the name, e.g. 'duckdb'.")
def hype_vs_usage(tool: str = "") -> list[dict]:
    return _query("select arac, ekosistem, kategori, yildiz as stars, indirme_30g as downloads_30d, "
                  "indirme_buyume_yuzde as growth_pct, kategori_hype_farki as hype_gap, indirme_son_gun as data_until "
                  "from gold.hype_kullanim where lower(arac) like ? or lower(paket) like ? order by indirme_30g desc",
                  [f"%{tool.lower()}%", f"%{tool.lower()}%"])


@server.tool(description="Release Radar: did major/minor releases change downloads? tool: part of the name; "
                         "status: 'hazir' (clean, measured), 'cakisiyor' (overlaps another release), 'veri_bekleniyor' (wait 14 days) or '' for all.")
def release_radar(tool: str = "", status: str = "hazir") -> list[dict]:
    return _query("select arac, surum, surum_turu, yayin_gunu, degisim_yuzde, piyasa_degisim_yuzde, net_etki_puan, durum "
                  "from gold.surum_etkisi where (lower(coalesce(arac, paket)) like ?) and (? = '' or durum = ?) "
                  "order by yayin_gunu desc", [f"%{tool.lower()}%", status, status])


if __name__ == "__main__":
    server.run("stdio")
