import time
from datetime import datetime
import pandas as pd
import streamlit as st
from diafit import ui

S = st.session_state
st.title("Track the next 2 hours")
if not S.session:
    st.write("Nothing is being tracked. Check your glucose first, then choose **Track the next 2 hours**.")
    st.page_link("views/check.py", label="Go to Check", icon=":material/speed:")
    st.stop()

s = S.session


@st.fragment(run_every=20)
def clock():
    m = (time.time() - s["start"]) / 60
    since = m - max(t for t, _ in s["readings"])
    st.progress(min(1.0, m / 120), text=f"**{s['activity']}**: {int(min(m, 120))} of 120 minutes")
    if m >= 120:
        st.success("The 2 hours are over. Save what happened below.", icon=":material/check:")
    elif since >= 15:
        st.warning(f"Your last reading was {int(since)} minutes ago. Check your glucose and add it.", icon=":material/notifications:")
    else:
        st.info(f"Next check in {max(1, round(15 - since))} minutes.", icon=":material/schedule:")


clock()
st.caption("This page only reminds you while it is open. Keep your sensor's own low alarm on.")

if s["readings"][-1][1] < 70:
    ui.headline("high risk", "You are low now", "Stop and treat the low the way your care plan says. Check again after treating it.")

with st.form("reading", clear_on_submit=False):
    a, b = st.columns([3, 1], vertical_alignment="bottom")
    g = ui.glucose_input("Glucose now", s["readings"][-1][1], "reading", a)
    if b.form_submit_button("Add reading", type="primary", width="stretch"):
        s["readings"].append((round((time.time() - s["start"]) / 60, 1), g))
        st.rerun()

d = pd.DataFrame(s["readings"], columns=["minute", "glucose"])
ui.glucose_chart(d, "minute", "Minutes since you started", points=True, domain=[0, max(120, float(d["minute"].max()))])
if len(d) > 1 and st.button("Remove last reading", type="tertiary"):
    s["readings"].pop()
    st.rerun()

st.subheader("Finish and save")
done, low = time.time() - s["start"] >= 7200, bool((d["glucose"] < 70).any())
choices = {f"Yes, I went below {ui.show(70)}": "went low", "No, I stayed above it": "stayed above 70", "I don't know": "unknown"}
with st.form("finish"):
    out = st.radio("Did you go low at any time in the 2 hours?", list(choices), index=0 if low else 2)
    note = st.text_input("Note (optional)", max_chars=200, placeholder="For example: ate a snack at 30 minutes")
    if st.form_submit_button("Save to journal", type="primary"):
        outcome = choices[out]
        if low and outcome != "went low":
            st.error(f"One of your readings is below {ui.show(70)}. Choose \"Yes\", or remove that reading if it was a mistake.")
        elif outcome == "stayed above 70" and not done:
            st.error("The 2 hours are not over, so a low could still come. Wait until then, or choose \"I don't know\".")
        else:
            S.journal.append({"date": datetime.fromtimestamp(s["start"]).strftime("%Y-%m-%d %H:%M"), "activity": s["activity"],
                              "glucose_mg_dl": round(s["glucose"]), "trend_mg_dl_min": round(s["trend"], 2), "risk": round(s["risk"], 3),
                              "answer": s["answer"], "outcome": outcome, "lowest_mg_dl": round(d["glucose"].min()), "note": note})
            S.session = None
            st.switch_page("views/journal.py")
if st.button("Stop without saving", type="tertiary"):
    S.session = None
    st.rerun()
