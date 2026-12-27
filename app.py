"""streamlit run app.py"""
import json
from pathlib import Path
import streamlit as st
from diafit.deploy import Deployed, assess

ROOT = Path(__file__).parent
MODEL = Deployed(ROOT / "models/diafit.json")
EXERCISES = json.loads((ROOT / "data/exercises.json").read_text(encoding="utf-8"))
ARROWS = {"↓ falling fast": -2.0, "↘ falling": -1.5, "→ steady": 0.0, "↗ rising": 1.5, "↑ rising fast": 2.0}
SAYS = {
    "low risk": (st.success, "Low risk", "Most similar moments in the study stayed above 70 mg/dL. It can still happen, so keep checking."),
    "high risk": (st.error, "Higher risk", "Going low within 2 hours was much more common from this starting point."),
    "not sure": (st.warning, "Not sure", "The model cannot separate the two outcomes here. Treat this as no answer, not as a green light."),
}

st.set_page_config(page_title="DiaFit Coach", page_icon="🏃")
st.title("DiaFit Coach")
st.write("If I start being active now, how likely is my glucose to drop below 70 mg/dL in the next 2 hours?")
st.caption("Student research demo built on data from people with type 1 diabetes. Not a medical device. It does not give "
           "insulin or food advice. Follow your own care plan and your sensor or meter.")

a, b = st.columns(2)
glucose = a.number_input("Glucose now (mg/dL)", 40, 500, 130, help="mmol/L × 18 = mg/dL")
arrow = b.selectbox("Sensor trend arrow", list(ARROWS), index=2)
r = assess(MODEL, glucose, ARROWS[arrow])

if r["decision"] == "already low":
    st.error("**You are already below 70 mg/dL.** Do not start exercising. Treat the low the way your care plan says.")
elif r["decision"] == "out of range":
    st.warning("**Above 300 mg/dL the model has too little data to answer.** Follow your care plan, including any ketone "
               "check it asks for, before exercising.")
else:
    box, title, text = SAYS[r["decision"]]
    box(f"**{title}: about {r['p']:.0%}**\n\n{text}")
    push = r["reasons"]
    st.write("**Why:** " + "; ".join(
        f"{'starting glucose' if k == 'glucose' else 'trend'} {'raises' if v > 0.05 else 'lowers' if v < -0.05 else 'barely changes'} the risk"
        for k, v in sorted(push.items(), key=lambda t: -abs(t[1]))) + " compared with an average start.")
    st.write("**Same trend, other starting levels**")
    st.table([{"Glucose at start": f"{g} mg/dL", "Estimated risk": f"{q['p']:.0%}", "Answer": q["decision"]}
              for g in (90, 120, 150, 180, 220) for q in [assess(MODEL, g, ARROWS[arrow])]])
    st.caption("Most lows in the study began after the activity had ended, so keep checking for the full 2 hours.")

if r["decision"] == "low risk":
    st.subheader("Exercise ideas")
    c, d = st.columns(2)
    place = c.radio("Where", ["indoor", "outdoor"], horizontal=True)
    age = d.radio("Age", ["under 30", "30 to 59", "60 and over"], horizontal=True)
    group = {"under 30": "young", "30 to 59": "medium", "60 and over": "older"}[age]
    seen = set()
    for e in EXERCISES:
        if e["place"] == place and e["age_group"] == group and e["name"] not in seen:
            seen.add(e["name"])
            with st.expander(f"{e['name']} ({e['duration']})"):
                st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(e["steps"], 1)))
                if e["video"]:
                    st.link_button("Watch video", e["video"])
    st.caption("This list comes from the original app. The model does not rank exercises.")

with st.expander("How good is this model?"):
    m = MODEL.m["metrics"]
    st.markdown(
        f"- Tested on people it had never seen: ROC AUC **{m['roc_auc']:.2f}** (95% interval {m['roc_auc_ci'][0]:.2f} to {m['roc_auc_ci'][1]:.2f})\n"
        f"- It gives an answer {m['answered']:.0%} of the time and says \"not sure\" otherwise\n"
        f"- When it says low risk, a low still followed {m['low_rate_when_low_risk']:.0%} of the time\n"
        f"- {m['lows_called_low_risk']:.0%} of all lows were wrongly called low risk")
