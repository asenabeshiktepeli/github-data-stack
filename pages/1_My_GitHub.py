"""My GitHub: views, clones and referrers collected daily by the data stack.

Reads every table in the gold schema of veri.duckdb, so it keeps working when models change.
Tables used by the Hype vs. Usage page are skipped here.
"""
import duckdb
import streamlit as st

st.set_page_config(page_title="My GitHub", layout="wide")
SKIP = {"hype_kullanim", "indirme_haftalik"}


@st.cache_data(ttl=600)
def tables():
    with duckdb.connect("veri.duckdb", read_only=True) as c:
        rows = c.execute("""select table_name, column_name, data_type
                            from information_schema.columns
                            where table_schema = 'gold' order by table_name, ordinal_position""").fetchall()
    out = {}
    for t, col, typ in rows:
        if t not in SKIP:
            out.setdefault(t, []).append((col, typ))
    return out


@st.cache_data(ttl=600)
def load(t):
    with duckdb.connect("veri.duckdb", read_only=True) as c:
        return c.execute(f'select * from gold."{t}"').df()


st.title("My GitHub")
st.caption("Collected daily from the GitHub API by the data stack. GitHub keeps traffic for 14 days only, "
           "so the history here exists because the robot saves it every day.")

tabs = tables()
if not tabs:
    st.warning("No gold tables found. Run the daily job (calistir.ps1) first.")
    st.stop()

t = st.sidebar.selectbox("Table", sorted(tabs))
df = load(t)
cols = dict(tabs[t])
date_cols = [c for c, typ in cols.items() if typ.upper().startswith(("DATE", "TIMESTAMP"))]
num_cols = [c for c, typ in cols.items() if any(k in typ.upper() for k in ("INT", "DOUBLE", "DECIMAL", "FLOAT", "HUGEINT"))]
text_cols = [c for c, typ in cols.items() if typ.upper().startswith("VARCHAR")]

st.subheader(t)
st.caption(f"{len(df)} rows Â· columns: " + ", ".join(cols))

if date_cols and num_cols:
    d = date_cols[0]
    by = st.sidebar.selectbox("Split by", ["(none)"] + text_cols) if text_cols else "(none)"
    metric = st.sidebar.selectbox("Metric", num_cols)
    g = df.copy()
    if by != "(none)":
        top = g.groupby(by)[metric].sum().nlargest(8).index
        g = g[g[by].isin(top)].pivot_table(index=d, columns=by, values=metric, aggfunc="sum")
    else:
        g = g.groupby(d)[metric].sum().to_frame()
    st.line_chart(g)
elif text_cols and num_cols:
    st.bar_chart(df.groupby(text_cols[0])[num_cols[0]].sum().nlargest(15))

st.dataframe(df, hide_index=True)
