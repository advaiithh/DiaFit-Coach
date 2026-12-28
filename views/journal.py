import pandas as pd
import streamlit as st
from diafit import journal, ui

S = st.session_state
st.title("Your journal")
st.write("Every activity you save is compared with what the model expected, so you can see how well it fits you.")

if S.journal:
    r = journal.track_record(S.journal)
    if r["known"]:
        a, b, c = st.columns(3)
        a.metric("Activities with a known result", r["known"])
        b.metric("Lows the model expected", f"{r['expected']:.1f}")
        c.metric("Lows that happened", r["happened"])
        if r["missed"]:
            st.warning(f"The model said \"low risk\" before {r['missed']} of your lows.", icon=":material/warning:")
        if not r["enough"]:
            st.caption(f"With fewer than {journal.ENOUGH} results, a difference between these numbers can easily be chance.")
    d = pd.DataFrame(S.journal)
    st.dataframe(pd.DataFrame({
        "Date": d["date"], "Activity": d["activity"], "Start": d["glucose_mg_dl"].map(ui.show), "Risk": d["risk"].map(lambda p: f"{float(p):.0%}"),
        "Answer": d["answer"].str.capitalize(), "Result": d["outcome"].str.capitalize(),
        "Lowest": d["lowest_mg_dl"].map(ui.show), "Note": d["note"]})[::-1], hide_index=True, width="stretch")
    st.warning("The journal disappears when you close or reload this page. Download it to keep it.", icon=":material/save:")
    st.download_button("Download journal", journal.to_csv(S.journal), "diafit-journal.csv", "text/csv", type="primary", icon=":material/download:")
    with st.popover("Clear journal"):
        st.write(f"This removes all {len(S.journal)} entries from the app.")
        if st.button("Clear all entries"):
            S.journal = []
            st.rerun()
else:
    st.info("Your journal is empty. Track an activity and save it, or open a journal you downloaded earlier.")
    st.page_link("views/check.py", label="Go to Check", icon=":material/speed:")

st.subheader("Open a saved journal")
f = st.file_uploader("Journal file (.csv)", type="csv")
if f and st.button("Add these entries"):
    try:
        new = [e for e in journal.from_csv(f.getvalue()) if e not in S.journal]
        S.journal = sorted(S.journal + new, key=lambda e: str(e["date"]))
        st.rerun()
    except ValueError as e:
        st.error(f"{e} Choose a file you downloaded from this page.")
