"""Entry point of the public app: names the pages in the menu."""
import streamlit as st

st.navigation([
    st.Page("overview.py", title="Hype vs. Usage", default=True),
    st.Page("pages/1_Release_Radar.py", title="Release Radar"),
    st.Page("pages/2_Claim_Check.py", title="Claim Check"),
]).run()