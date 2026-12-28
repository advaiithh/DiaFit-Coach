import time
import altair as alt
import pandas as pd
import streamlit as st
from diafit import ui, widgets
from diafit.deploy import assess

S, C = st.session_state, ui.colours()
RESULT = {
    "low risk": ("Low risk", "Most starts like this stayed above the line. Some still went low, so keep checking."),
    "not sure": ("Not sure", "The model cannot tell which way this will go. Treat it as no answer, not as a green light."),
    "high risk": ("Higher risk", "Going low was much more common from a start like this. Check your care plan before you begin."),
}


def answer(r):
    """The answer, the 100 dots and the next action. Used by both layouts."""
    if r["decision"] == "already low":
        title, text = "You are already low", f"You are below {ui.show(70)}. Do not start exercising. Treat the low the way your care plan says."
        ui.headline("high risk", title, text)
    elif r["decision"] == "out of range":
        title, text = "Too high for an answer", (f"Above {ui.show(300)} there was too little study data. Before exercising, follow your care plan, "
                                                 "including any ketone check it asks for.")
        ui.headline("not sure", title, text)
    else:
        title, text = RESULT[r["decision"]]
        ui.headline(r["decision"], title, text)
        st.write("Out of 100 starts like this, the model expects:")
        ui.dots(r["p"])
        text += f" Out of 100 starts like this, about {max(1, min(99, round(r['p'] * 100)))} go low within 2 hours."
    with st.container(horizontal=True, vertical_alignment="center"):
        if r["p"] is not None:
            if S.session:
                st.page_link("views/track.py", label="You are already tracking an activity. Open it", icon=":material/timer:")
            elif st.button("Track the next 2 hours", type="primary", icon=":material/timer:"):
                S.session = {"start": time.time(), "activity": S.activity or "General activity", "glucose": S.glucose, "trend": S.trend,
                             "risk": r["p"], "answer": r["decision"], "readings": [(0, S.glucose)]}
                S.checks, S.step = S.checks + 1, 1
                st.switch_page("views/track.py")
        widgets.speak(f"{title}. {text}", "speak_answer")


def details(r):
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


def planned():
    if S.activity:
        a, b = st.columns([4, 1], vertical_alignment="center")
        a.info(f"Planned activity: **{S.activity}**. It does not change the estimate.")
        if b.button("Remove", width="stretch"):
            S.activity = None
            st.rerun()


def go(step):
    S.step = step


def pick_trend(value):
    S.trend, S.step = value, 3


def pick_unit():
    S.unit = S.unit_pick or S.unit


def from_dial():
    v = S.dial.get("value") if S.get("dial") else None
    if v is not None:
        S.glucose = float(v)


def welcome():
    st.title("Welcome to DiaFit Coach")
    ui.says("Hi, I'm Dot! Before you exercise, I'll estimate how likely your glucose is to go low in the next 2 hours. "
            "You answer two quick questions.", "hello", 130)
    st.subheader("Which text is easiest to read?")
    cols = st.columns(3)
    for c, (name, px) in zip(cols, ui.SCALE.items()):
        c.html(f'<div style="font-size:{px}px;height:34px;line-height:34px;text-align:center;color:{C["ink"]}">Glucose 120</div>')
        if c.button(name, key=f"size_{name}", width="stretch", type="primary" if S.size == name else "secondary"):
            S.size = name
            st.rerun()
    st.write("This is a student demo, not a medical device. It was built for adults with type 1 diabetes. "
             "Children and anyone who needs help should use it with a carer.")
    if st.button("Start", type="primary", width="stretch", key="big_start"):
        S.welcomed = True
        st.rerun()
    st.caption("Your settings and journal are kept in this browser only. You can delete them in Settings.")


def guided():
    """One question on each screen."""
    st.progress(S.step / 3, text=f"Step {S.step} of 3")
    slide = "" if not S.motion else """@media (prefers-reduced-motion:no-preference){.st-key-card_%d{animation:slide .3s ease-out}
        @keyframes slide{from{transform:translateX(28px);opacity:0}}}""" % S.step
    st.html(f"<style>{slide}</style>")
    with st.container(key=f"card_{S.step}"):
        if S.step == 1:
            st.title("What is your glucose now?")
            planned()
            st.segmented_control("Unit", [ui.MGDL, ui.MMOL], default=S.unit, key="unit_pick", on_change=pick_unit, label_visibility="collapsed")
            widgets.dial(S.glucose, S.unit, C, from_dial)
            st.button("Next", type="primary", width="stretch", key="big_next", on_click=go, args=(2,))
        elif S.step == 2:
            st.title("Which way is it going?")
            st.write(f"You entered **{ui.show(S.glucose)}**. Tap the arrow your sensor shows.")
            for i, (name, v) in enumerate(list(ui.TRENDS.items())[::-1]):
                st.button(name, key=f"big_trend{i}", width="stretch", on_click=pick_trend, args=(v,))
            with st.expander("I don't have an arrow"):
                before = ui.glucose_input("Glucose 15 minutes ago", S.glucose, "before")
                t = max(-3.0, min(3.0, (S.glucose - before) / 15))
                st.write(f"That means your glucose is **{ui.trend_word(t)}**.")
                st.button("Use this", type="primary", on_click=pick_trend, args=(t,))
                st.caption("No earlier reading? Wait 15 minutes, check again, then come back.")
            st.button("Back", icon=":material/arrow_back:", on_click=go, args=(1,))
        else:
            r = assess(ui.model(), S.glucose, S.trend)
            st.write(f"**{ui.show(S.glucose)}**, {ui.trend_word(S.trend)}" + (f", before {S.activity}" if S.activity else ""))
            answer(r)
            if r["p"] is not None:
                with st.expander("Why this answer, and what would change it"):
                    details(r)
            st.button("Start again", icon=":material/restart_alt:", on_click=go, args=(1,))


def one_page():
    st.title("Is now a good time to be active?")
    st.write(f"Enter your glucose and where it is heading. You get the chance of dropping below {ui.show(70)} in the next 2 hours.")
    planned()
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.segmented_control("Unit", [ui.MGDL, ui.MMOL], default=S.unit, key="unit_pick", on_change=pick_unit)
        S.glucose = ui.glucose_input("Glucose now", S.glucose, "now")
        if st.toggle("I don't have a trend arrow", key="no_arrow"):
            before = ui.glucose_input("Glucose 15 minutes ago", S.glucose, "before")
            S.trend = max(-3.0, min(3.0, (S.glucose - before) / 15))
            st.caption(f"That is {ui.trend_word(S.trend)}.")
        else:
            names = list(ui.TRENDS)
            near = min(range(5), key=lambda i: abs(ui.TRENDS[names[i]] - S.trend))
            S.trend = ui.TRENDS[st.radio("Trend arrow on your sensor", names, index=near, key="arrow")]
    r = assess(ui.model(), S.glucose, S.trend)
    with right:
        answer(r)
    if r["p"] is not None:
        details(r)


if not S.welcomed:
    welcome()
elif S.guided:
    guided()
else:
    one_page()
