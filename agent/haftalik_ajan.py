"""Weekly report agent (Pydantic AI + local Ollama + the data stack's MCP server).

The agent decides which tools to call. Each tool asks the read-only MCP server (mcp_server/veri_mcp.py)
for data and returns a short, already-rounded summary, so the prompt stays small for a local model.
Every number the agent writes must appear in what the tools returned: otherwise Pydantic AI sends
the answer back for a retry. The report is saved to raporlar/ (personal data, not committed).

Usage:  python agent/haftalik_ajan.py            (model: AJAN_MODEL, default qwen2.5:7b on Ollama)
"""
import asyncio
import os as _os
_os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "mcp_server" / "veri_mcp.py"
DB = os.environ.get("VERI_DB", str(ROOT / "veri.duckdb"))
MODEL = os.environ.get("AJAN_MODEL", "qwen2.5:7b")
OLLAMA = os.environ.get("AJAN_OLLAMA_URL", "http://127.0.0.1:11434/v1")


class WeeklyReport(BaseModel):
    highlights: list[str] = Field(description="Exactly 3 short bullet points with numbers taken from the tools.", min_length=3, max_length=3)
    linkedin_draft: str = Field(description="A LinkedIn post of at most 120 words, first person, plain English, ending with one question.")
    caveats: list[str] = Field(description="1 or 2 short limits of the data (e.g. downloads are installs, not people).", min_length=1, max_length=2)


class Deps:
    def __init__(self):
        self.by_tool: dict[str, str] = {}  # one entry per tool, even if the model calls it again

    @property
    def facts(self) -> list[str]:
        return list(self.by_tool.values())


async def mcp_call(tool: str, args: dict) -> object:
    transport = StdioTransport(command=sys.executable, args=[str(SERVER)],
                               env={**os.environ, "VERI_DB": DB, "PYTHONUTF8": "1"})
    async with Client(transport) as client:
        res = await client.call_tool(tool, args)
    data = getattr(res, "structured_content", None) or getattr(res, "data", None)
    if data is None:  # tools that return a dict may come back only as JSON text
        texts = [c.text for c in (getattr(res, "content", None) or []) if getattr(c, "text", None)]
        data = json.loads(texts[0]) if len(texts) == 1 else [json.loads(t) for t in texts]
    if isinstance(data, dict) and set(data) == {"result"}:
        data = data["result"]
    return data


def _fmt(n) -> str:
    n = float(n or 0)
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e4:
        return f"{n / 1e3:.0f}k"
    return f"{n:.0f}"


agent = Agent(
    deps_type=Deps,
    output_type=WeeklyReport,
    retries=3,
    instructions=(
        "You write Asena's weekly data report. Call each of the three tools exactly once: my_github_traffic, "
        "tool_market_movers and release_highlights. Use only numbers that the tools returned, written the same way. "
        "Do not invent causes or comparisons the tools did not state. "
        "highlights: one about tools, one about releases, one about her GitHub traffic. "
        "linkedin_draft: written as Asena in the first person ('I track 20 AI and data tools...'), about the tool and "
        "release findings only, never her own GitHub traffic, no hashtags, end with one question to readers. "
        "caveats: limits of the data, e.g. downloads include CI and dependency installs."
    ),
)


@agent.tool
async def my_github_traffic(ctx: RunContext[Deps]) -> str:
    """Views, visitors and referrers of Asena's GitHub repos in the last 7 days."""
    d = await mcp_call("github_traffic", {"days": 7})
    t = d["totals"]
    refs = sorted(d.get("referrers") or [], key=lambda r: -float(next((v for k, v in r.items() if "ziyaret" in k), 0) or 0))[:2]
    ref_txt = ", ".join(f"{r.get('kaynak_turu', '?')} -> {r.get('repo', '?')}" for r in refs) or "none"
    s = (f"My GitHub, {t['from_day']} to {t['to_day']}: {t['views']} views, up to {t['unique_visitors_sum_of_daily']} visitors "
         f"(sum of daily uniques), views on {t['days_with_views']} of 7 days. Top referrers: {ref_txt}. "
         f"Clones ({t['clones']}) are mostly CI and bots.")
    ctx.deps.by_tool['github'] = s
    return s


@agent.tool
async def tool_market_movers(ctx: RunContext[Deps]) -> str:
    """Fastest and slowest growing of the 20 AI/data tools by downloads (last 30 days vs the 30 before)."""
    rows = await mcp_call("hype_vs_usage", {"tool": ""})
    rows = [r for r in rows if r.get("growth_pct") is not None]
    rows.sort(key=lambda r: -float(r["growth_pct"]))
    pick = lambda rs: "; ".join(f"{r['arac']} {float(r['growth_pct']):+.0f}% ({_fmt(r['downloads_30d'])} downloads, {_fmt(r['stars'])} stars)" for r in rs)
    s = (f"Tool downloads up to {rows[0]['data_until']}. Fastest: {pick(rows[:3])}. Slowest: {pick(rows[-2:])}. "
         "Downloads include CI and dependency installs.")
    ctx.deps.by_tool['market'] = s
    return s


@agent.tool
async def release_highlights(ctx: RunContext[Deps]) -> str:
    """Latest measured releases: download change after the release minus the market's change (net points)."""
    rows = (await mcp_call("release_radar", {"tool": "", "status": "hazir"}))[:4]
    if not rows:
        s = "No release has a clean 14-day window yet."
    else:
        s = "Latest measured releases (net effect vs market, points): " + "; ".join(
            f"{r['arac']} {r['surum']} on {str(r['yayin_gunu'])[:10]}: {float(r['net_etki_puan']):+.0f}" for r in rows)
    ctx.deps.by_tool['releases'] = s
    return s


_NUM = re.compile(r"\d[\d,.]*")


@agent.output_validator
async def numbers_must_come_from_tools(ctx: RunContext[Deps], out: WeeklyReport) -> WeeklyReport:
    if len(ctx.deps.by_tool) < 3:
        raise ModelRetry("Call all three tools before writing the report.")
    facts = " ".join(ctx.deps.facts).replace(",", "")
    text = " ".join(out.highlights + [out.linkedin_draft] + out.caveats).replace(",", "")
    unknown = sorted({n.rstrip(".") for n in _NUM.findall(text) if len(n.rstrip(".")) >= 2 and n.rstrip(".") not in facts})
    if unknown:
        raise ModelRetry(f"These numbers are not in the tool results: {', '.join(unknown)}. Use only numbers from the tools.")
    draft = out.linkedin_draft
    if "#" in draft or "Asena's" in draft or re.search(r"\b(views|visitors|clones)\b", draft, re.I):
        raise ModelRetry("linkedin_draft: first person, no hashtags, and leave out her own GitHub traffic (views/visitors/clones).")
    return out


def build_model():
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.ollama import OllamaProvider
    return OpenAIChatModel(MODEL, provider=OllamaProvider(base_url=OLLAMA))


async def main(model=None):
    deps = Deps()
    result = await agent.run("Write this week's report.", deps=deps, model=model or build_model())
    r = result.output
    md = [f"# Haftalik rapor - {date.today()}", "", "## Ozet", *[f"- {h}" for h in r.highlights], "",
          "## LinkedIn taslagi", "", r.linkedin_draft, "", "## Sinirlar", *[f"- {c}" for c in r.caveats], "",
          "## Araclarin dondurdugu veri (kontrol icin)", *[f"- {f}" for f in deps.facts], "",
          f"_Model: {MODEL} (Ollama, yerel). Rakamlar araclardan geldigi kontrol edildi._"]
    out = ROOT / "raporlar" / f"haftalik_{date.today()}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nKaydedildi: {out}")
    return r


if __name__ == "__main__":
    asyncio.run(main())
