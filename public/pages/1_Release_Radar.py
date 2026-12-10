"""Release Radar: did a release change daily downloads? Reads public_data/surum_etkisi.csv."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parents[2] / "public_data" / "surum_etkisi.csv"
st.set_page_config(page_title="Release Radar", layout="wide")


@st.cache_data(ttl=3600)
def load():
    df = pd.read_csv(DATA, parse_dates=["yayin_gunu"])
    df["yayin_gunu"] = df["yayin_gunu"].dt.date
    return df


st.title("Release Radar")
st.caption(
    "Did a new release change how often a tool is installed? For every major or minor release of the 20 tools: "
    "average daily downloads in the 14 days before against the 14 days after, minus the median change of the other "
    "tools in the same ecosystem over the same days (the market). Release dates come from PyPI and npm."
)
if not DATA.exists():
    st.warning("No data yet: the daily job has not run.")
    st.stop()
df = load()

eko = st.sidebar.selectbox("Ecosystem", sorted(df["ekosistem"].unique()),
                           index=sorted(df["ekosistem"].unique()).index("pypi") if "pypi" in set(df["ekosistem"]) else 0)
d = df[df["ekosistem"] == eko]
show_overlap = st.sidebar.checkbox("Include releases close to another release", value=False,
                                   help="If two releases are within 14 days, their effects cannot be separated.")

ready = d[d["durum"] == "hazir"]
if show_overlap:
    ready = d[d["durum"].isin(["hazir", "cakisiyor"])]
ready = ready.dropna(subset=["net_etki_puan"])

c1, c2, c3 = st.columns(3)
c1.metric("Releases measured", len(ready))
if len(ready):
    c2.metric("Median net effect", f"{ready['net_etki_puan'].median():+.1f} pts")
    c3.metric("Beat the market", f"{(ready['net_etki_puan'] > 0).sum()}/{len(ready)}")

st.subheader("Net effect per release (points vs. market)")
if len(ready):
    r = ready.assign(label=ready["arac"].fillna(ready["paket"]) + " " + ready["surum"].astype(str))
    st.altair_chart(alt.Chart(r).mark_bar().encode(
        x=alt.X("net_etki_puan:Q", title="own change minus market change, percentage points"),
        y=alt.Y("label:N", sort="-x", title=None, axis=alt.Axis(labelLimit=280, labelOverlap=False)),
        color=alt.condition("datum.net_etki_puan >= 0", alt.value("#2a9d8f"), alt.value("#e76f51")),
        tooltip=["arac", "surum", "surum_turu", alt.Tooltip("yayin_gunu:T", format="%d %b %Y"),
                 "once_gunluk_ort", "sonra_gunluk_ort", "degisim_yuzde", "piyasa_degisim_yuzde", "net_etki_puan"],
    ).properties(height=max(200, 26 * len(r))))
else:
    st.info("No release in this ecosystem has a clean 14-day window yet.")

wait = d[d["durum"] == "veri_bekleniyor"].sort_values("yayin_gunu", ascending=False)
st.subheader("Waiting for data")
st.caption("Recent releases. Their result appears here automatically 14 days after release.")
st.dataframe(wait[["arac", "surum", "surum_turu", "yayin_gunu"]].rename(columns={
    "arac": "tool", "surum": "version", "surum_turu": "type", "yayin_gunu": "released"}), hide_index=True)

with st.expander("All releases and their status"):
    st.dataframe(d.sort_values("yayin_gunu", ascending=False), hide_index=True)
st.caption("A positive net effect is a correlation, not proof that the release caused it: announcements, blog posts "
           "or a dependent package can move downloads at the same time. Downloads include CI and dependency installs.")
