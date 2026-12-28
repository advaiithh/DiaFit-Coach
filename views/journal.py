import pandas as pd
import streamlit as st
from diafit import journal, report, ui

S = st.session_state
st.title("Your journal")
st.write("Every activity you save is compared with what the model expected, so you can see how well it fits you.")

if S.pop("just_saved", False):
    ui.says("Saved! Checking for the full 2 hours is the habit that matters.", "proud")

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
    st.caption("Kept in this browser on this device. Download a copy before you clear your browser or change device.")
    row = st.container(horizontal=True)
    row.download_button("Report for my care team", report.build(S.journal, None if S.sensor_is_example else S.sensor, ui.show),
                        "diafit-report.html", "text/html", type="primary", icon=":material/description:")
    row.download_button("Download journal", journal.to_csv(S.journal), "diafit-journal.csv", "text/csv", icon=":material/download:")
    with row.popover("Clear journal"):
        st.write(f"This removes all {len(S.journal)} entries from the app.")
        if st.button("Clear all entries"):
            S.journal = []
            st.rerun()
else:
    st.info("Your journal is empty. Track an activity and save it, or open a journal you downloaded earlier.")
    st.page_link("views/check.py", label="Go to Check", icon=":material/speed:")

st.subheader("Your badges")
st.write("Badges are for checking, never for how your glucose turned out.")
cols = st.columns(4)
for c, (name, have, need, what) in zip(cols, journal.badges(S)):
    done = have >= need
    with c:
        st.html(f'<div style="text-align:center;opacity:{1 if done else .45}">{ui.face("proud" if done else "calm", 76)}'
                f'<div style="font-weight:700;color:{ui.colours()["ink"]}">{name}</div><div style="color:{ui.colours()["muted"]};min-height:3.2em">{what}</div></div>')
        st.progress(min(1.0, have / need), text="Earned" if done else f"{have} of {need}")

st.subheader("Open a saved journal")
f = st.file_uploader("Journal file (.csv)", type="csv")
if f and st.button("Add these entries"):
    try:
        new = [e for e in journal.from_csv(f.getvalue()) if e not in S.journal]
        S.journal = sorted(S.journal + new, key=lambda e: str(e["date"]))
        st.rerun()
    except ValueError as e:
        st.error(f"{e} Choose a file you downloaded from this page.")
