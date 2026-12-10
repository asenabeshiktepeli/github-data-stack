"""Hype vs. Usage: public, read-only view of public_data/hype_kullanim.csv (updated daily by GitHub Actions)."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "public_data" / "hype_kullanim.csv"
REPO = "https://github.com/asenabeshiktepeli/github-data-stack"
COLORS = alt.Scale(scheme="tableau10")

st.set_page_config(page_title="Hype vs. Usage", layout="wide")


@st.cache_data(ttl=3600)
def load():
    return pd.read_csv(DATA)


st.title("Hype vs. Usage")
st.caption(
    "GitHub stars (interest) vs. package downloads in the last 30 days (usage) for 20 AI and data tools. "
    "Downloads include CI and dependency installs, so read them as install volume, not users. "
    "PyPI and npm are ranked separately."
)

if not DATA.exists():
    st.warning("No data yet: the daily job has not run.")
    st.stop()
df = load()
st.caption(f"Downloads up to {df['indirme_son_gun'].max()} | stars on {df['yildiz_gunu'].max()} | "
           f"sources: PyPI (pypistats.org, without mirrors), npm downloads API, GitHub API | "
           f"[pipeline and code]({REPO})")

ekos = sorted(df["ekosistem"].unique())
eko = st.sidebar.selectbox("Ecosystem", ekos, index=ekos.index("pypi") if "pypi" in ekos else 0)
d = df[df["ekosistem"] == eko]
kat = st.sidebar.selectbox("Category", ["(all)"] + sorted(d["kategori"].unique()))
if kat != "(all)":
    d = d[d["kategori"] == kat]

c1, c2, c3 = st.columns(3)
c1.metric("Tools", len(d))
g = d.dropna(subset=["indirme_buyume_yuzde"])
if len(g):
    f = g.sort_values("indirme_buyume_yuzde", ascending=False).iloc[0]
    c2.metric("Fastest growing downloads", f["arac"], f"{f['indirme_buyume_yuzde']:+.1f}% vs prior 30d")
t = d.sort_values("yildiz_basina_indirme", ascending=False).iloc[0]
c3.metric("Most downloads per star", t["arac"], f"{t['yildiz_basina_indirme']:,.0f}", delta_color="off")

st.subheader("Stars vs. downloads (log scale)")
base = alt.Chart(d).encode(
    x=alt.X("yildiz:Q", scale=alt.Scale(type="log"), title="GitHub stars"),
    y=alt.Y("indirme_30g:Q", scale=alt.Scale(type="log"), title="Downloads, last 30 days"),
)
points = base.mark_circle(size=140).encode(
    color=alt.Color("kategori:N", title="Category", scale=COLORS),
    tooltip=["arac", "paket", "yildiz", alt.Tooltip("indirme_30g:Q", format=",.0f"), "indirme_buyume_yuzde"])
labels = base.mark_text(align="left", dx=9, fontSize=12).encode(
    text="arac", color=alt.Color("kategori:N", scale=COLORS, legend=None))
st.altair_chart((points + labels).properties(height=440))

st.subheader("Download growth vs. prior 30 days (%)")
st.altair_chart(alt.Chart(g).mark_bar().encode(
    x=alt.X("indirme_buyume_yuzde:Q", title="%"),
    y=alt.Y("arac:N", sort="-x", title=None, axis=alt.Axis(labelOverlap=False, labelLimit=260)),
    color=alt.condition("datum.indirme_buyume_yuzde >= 0", alt.value("#2a9d8f"), alt.value("#e76f51")),
).properties(height=max(180, 34 * len(g))))

st.subheader("Table")
cols = {"arac": "tool", "paket": "package", "kategori": "category", "yildiz": "stars",
        "indirme_30g": "downloads_30d", "indirme_buyume_yuzde": "growth_%",
        "yildiz_basina_indirme": "downloads_per_star", "kategori_ilgi_sirasi": "interest_rank",
        "kategori_kullanim_sirasi": "usage_rank", "kategori_hype_farki": "hype_gap"}
st.dataframe(d[[c for c in cols if c in d.columns]].rename(columns=cols), hide_index=True)
st.caption("hype_gap > 0: ranked higher on stars than on downloads within its category. "
           "Sample of 20 tools chosen by the author; core packages are counted for frameworks.")
