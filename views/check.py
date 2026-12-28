import time
import altair as alt
import pandas as pd
import streamlit as st
from diafit import ui
from diafit.deploy import assess

S, C = st.session_state, ui.colours()
st.title("Is now a good time to be active?")
st.write(f"Enter your glucose and where it is heading. You get the chance of dropping below {ui.show(70)} in the next 2 hours.")
if S.activity:
    a, b = st.columns([4, 1], vertical_alignment="center")
    a.info(f"Planned activity: **{S.activity}**. It does not change the estimate.")
    if b.button("Remove", width="stretch"):
        S.activity = None
        st.rerun()

left, right = st.columns([2, 3], gap="large")
with left:
    S.unit = st.segmented_control("Unit", [ui.MGDL, ui.MMOL], default=S.unit, key="unit_pick") or S.unit
    S.glucose = ui.glucose_input("Glucose now", S.glucose, "now")
    no_arrow = st.toggle("I don't have a trend arrow", key="no_arrow")
    if no_arrow:
        before = ui.glucose_input("Glucose 15 minutes ago", S.glucose, "before")
        S.trend = max(-3.0, min(3.0, (S.glucose - before) / 15))
        st.caption(f"That is {ui.trend_word(S.trend)}.")
    else:
        names = list(ui.TRENDS)
        near = min(range(5), key=lambda i: abs(ui.TRENDS[names[i]] - S.trend))
        S.trend = ui.TRENDS[st.radio("Trend arrow on your sensor", names, index=near, key="arrow")]

r = assess(ui.model(), S.glucose, S.trend)
with right:
    if r["decision"] == "already low":
        ui.headline("high risk", "You are already low", f"You are below {ui.show(70)}. Do not start exercising. Treat the low the way your care plan says.")
    elif r["decision"] == "out of range":
        ui.headline("not sure", "Too high for an answer", f"Above {ui.show(300)} there was too little study data. Before exercising, follow "
                    "your care plan, including any ketone check it asks for.")
    else:
        ui.headline(r["decision"], *{
            "low risk": ("Low risk", "Most starts like this stayed above the line. Some still went low, so keep checking."),
            "not sure": ("Not sure", "The model cannot tell which way this will go. Treat it as no answer, not as a green light."),
            "high risk": ("Higher risk", "Going low was much more common from a start like this. Check your care plan before you begin."),
        }[r["decision"]])
        st.write("Out of 100 starts like this, the model expects:")
        ui.dots(r["p"])
        if S.session:
            st.page_link("views/track.py", label="You are already tracking an activity. Open it", icon=":material/timer:")
        elif st.button("Track the next 2 hours", type="primary", icon=":material/timer:"):
            S.session = {"start": time.time(), "activity": S.activity or "General activity", "glucose": S.glucose, "trend": S.trend,
                         "risk": r["p"], "answer": r["decision"], "readings": [(0, S.glucose)]}
            st.switch_page("views/track.py")

if r["p"] is not None:
    st.subheader("Why this answer")
    mean = ui.model().m["mean"]
    def effect(v):
        return "raises" if v > 0.05 else "lowers" if v < -0.05 else "hardly changes"
    side = "close to" if abs(S.glucose - mean[0]) < 3 else "lower than" if S.glucose < mean[0] else "higher than"
    st.markdown(f"- **Starting glucose:** {ui.show(S.glucose)} is {side} the study average of {ui.show(mean[0])}. This {effect(r['reasons']['glucose'])} the risk.\n"
                f"- **Direction:** your glucose is {ui.trend_word(S.trend)}. Compared with an average start, this {effect(r['reasons']['trend'])} the risk.")

    st.subheader("How the risk changes")
    st.write("Each box shows how many starts in 100 are expected to go low. The outlined box is you.")
    levels = [80, 100, 120, 140, 160, 180, 220, 260]
    mine = min(levels, key=lambda v: abs(v - S.glucose))
    levels[levels.index(mine)] = S.glucose          # show the person's own number, so it matches the answer above
    names = list(ui.TRENDS)[::-1]
    rows = [{"g": f"{ui.num(g)}", "trend": t, "risk": round(q["p"] * 100, 1), "n": f"{q['p'] * 100:.0f}" if q["p"] >= .01 else "<1", "answer": q["decision"].capitalize(),
             "you": g == S.glucose and t == min(names, key=lambda n: abs(ui.TRENDS[n] - S.trend))}
            for g in levels for t in names for q in [assess(ui.model(), g, ui.TRENDS[t])]]
    d = pd.DataFrame(rows)
    x = alt.X("g:N", sort=[f"{ui.num(g)}" for g in levels], title=f"Glucose at the start ({S.unit})", axis=alt.Axis(labelAngle=0))
    y = alt.Y("trend:N", sort=names, title=None, axis=alt.Axis(labelLimit=200))
    tip = [alt.Tooltip("g:N", title=S.unit), alt.Tooltip("trend:N", title="Trend"), alt.Tooltip("n:N", title="Go low, of 100"),
           alt.Tooltip("answer:N", title="Answer")]
    cells = alt.Chart(d).mark_rect(stroke=C["bg"], strokeWidth=2).encode(
        x=x, y=y, tooltip=tip, color=alt.Color("risk:Q", scale=alt.Scale(domain=[0, 75], range=C["ramp"]), legend=None))
    you = alt.Chart(d[d["you"]]).mark_rect(fillOpacity=0, stroke=C["ink"], strokeWidth=4).encode(x=x, y=y)
    text = alt.Chart(d).mark_text(fontSize=15, font="Atkinson").encode(
        x=x, y=y, text="n:N", tooltip=tip,
        color=alt.condition(f"datum.risk > {C['flip']}", alt.value(C["bg"]), alt.value(C["ink"])))
    st.altair_chart(ui.style(cells + you + text, 250), theme=None, width="stretch")
    st.caption("In the study, about 6 in 10 lows began after the activity had ended. Keep checking for the full 2 hours.")
