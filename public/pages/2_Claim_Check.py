"""Claim Check: common beliefs about AI and data tools, re-tested daily against the public data."""
from pathlib import Path

import duckdb
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parents[2]
CLAIMS = ROOT / "public" / "claims.yml"
TABLES = {"hype": ROOT / "public_data" / "hype_kullanim.csv", "radar": ROOT / "public_data" / "surum_etkisi.csv"}
BADGE = {"holds": ("Holds", "green"), "does not hold": ("Does not hold", "red"),
         "partly": ("Partly", "orange"), "not enough data": ("Not enough data yet", "gray")}

st.set_page_config(page_title="Claim Check", layout="wide")


@st.cache_data(ttl=3600)
def evaluate():
    con = duckdb.connect()
    for name, path in TABLES.items():
        if path.exists():
            con.execute(f"create view {name} as select * from read_csv('{path.as_posix()}', header=true)")
    out = []
    for c in yaml.safe_load(CLAIMS.read_text(encoding="utf-8"))["claims"]:
        try:
            verdict, value, detail = con.execute(c["sql"]).fetchone()
        except Exception as e:
            verdict, value, detail = "not enough data", "n/a", f"Could not be checked: {e}"
        out.append({**c, "verdict": verdict, "value": value, "detail": detail})
    return out


st.title("Claim Check")
st.caption("Things people often say about AI and data tools, tested every day against public download and star data. "
           "The verdict can change as the data changes. Method and query for each claim are shown below it.")

for c in evaluate():
    label, color = BADGE.get(c["verdict"], (c["verdict"], "gray"))
    with st.container(border=True):
        st.markdown(f"### \"{c['claim']}\"")
        st.markdown(f":{color}-background[**{label}**] &nbsp; {c['value']}")
        st.write(c["detail"])
        with st.expander("How this is tested"):
            st.write(c["method"])
            st.code(c["sql"].strip(), language="sql")
