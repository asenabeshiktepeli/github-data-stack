"""My GitHub: views, visitors, clones and referrers collected daily by the data stack."""
import altair as alt
import pandas as pd
import duckdb
import streamlit as st

st.set_page_config(page_title="My GitHub", layout="wide")
MINE = ["gunluk_trafik", "repo_performansi", "trafik_kaynaklari"]


@st.cache_data(ttl=600)
def q(sql):
    with duckdb.connect("veri.duckdb", read_only=True) as c:
        return c.execute(sql).df()


def num_cols(df):
    return [c for c in df.columns if str(df[c].dtype).startswith(("int", "float", "Int", "Float"))]


st.title("My GitHub")
st.caption("Collected daily from the GitHub API. GitHub keeps traffic for 14 days only, so the history here exists "
           "because the robot saves it every day. GitHub shows counts, never who the visitors are.")

t = q("select cast(gun as date) as gun, goruntulenme, tekil_ziyaretci, klon, ziyaret_alan_repo "
      "from gold.gunluk_trafik order by gun")
last14 = t[t["gun"] >= t["gun"].max() - pd.Timedelta(days=13)] if len(t) else t

c1, c2, c3, c4 = st.columns(4)
c1.metric("Views, last 14 days", int(last14["goruntulenme"].sum()))
c2.metric("Unique visitors (sum of daily)", int(last14["tekil_ziyaretci"].sum()))
c3.metric("Days with a visit", f"{int((last14['goruntulenme'] > 0).sum())}/{len(last14)}")
c4.metric("Clones, last 14 days", int(last14["klon"].sum()))
st.caption("Clones include automated checkouts (for example GitHub Actions CI runs and bots), so they are much "
           "higher than views and do not mean people downloaded your code.")

st.subheader("Daily views and unique visitors")
long = t.melt("gun", ["goruntulenme", "tekil_ziyaretci"], var_name="metric", value_name="count")
long["metric"] = long["metric"].map({"goruntulenme": "views", "tekil_ziyaretci": "unique visitors"})
st.altair_chart(alt.Chart(long).mark_bar().encode(
    x=alt.X("yearmonthdate(gun):O", title=None, axis=alt.Axis(labelAngle=-45, format="%d %b")),
    xOffset="metric:N", y=alt.Y("count:Q", title=None),
    color=alt.Color("metric:N", title=None, scale=alt.Scale(scheme="tableau10")),
    tooltip=[alt.Tooltip("gun:T", format="%d %b %Y"), "metric", "count"]).properties(height=280))

left, right = st.columns(2)
for col, name, title in [(left, "repo_performansi", "Repos"), (right, "trafik_kaynaklari", "Where visitors came from")]:
    with col:
        st.subheader(title)
        try:
            df = q(f"select * from gold.{name}")
            n = num_cols(df)
            key = next((c for c in ("goruntulenme_toplam", "ziyaret_14g", "goruntulenme_7g") if c in df.columns), n[0] if n else None)
            if key:
                df = df.sort_values(key, ascending=False)
            st.dataframe(df, hide_index=True)
        except Exception as e:
            st.info(f"{name}: {e}")

with st.expander("All daily rows"):
    st.dataframe(t.sort_values("gun", ascending=False), hide_index=True)
