import pandas as pd
import streamlit as st
from diafit import cgm, ui

S, C = st.session_state, ui.colours()
st.title("Your sensor data")
st.write("Open an export from your sensor app to see your time in range and your lows. LibreView, Dexcom Clarity and simple files "
         "with a time and a glucose column work.")
f = st.file_uploader("Glucose file (.csv)", type=["csv", "txt"])
if f and S.get("sensor_file") != f.file_id:
    try:
        S.sensor, S.sensor_is_example, S.sensor_file = cgm.read_export(f.getvalue()), False, f.file_id
    except (cgm.CannotRead, StopIteration, ValueError, pd.errors.ParserError) as e:
        S.sensor = None
        st.error(f"This file could not be read. {e if isinstance(e, cgm.CannotRead) else 'Check that it is a CSV export with time and glucose columns.'}")
if S.sensor is None:
    if st.button("Try it with example data"):
        S.sensor, S.sensor_is_example = cgm.example(), True
        st.rerun()
    st.caption("Your file is read by the computer running this app and is not saved.")
    st.stop()

d = S.sensor
if S.sensor_is_example:
    st.info("This is made-up example data, not a real person.")
k = cgm.summary(d)
st.subheader("Time in range")
parts = [("Below 70", "high risk", f"Below {ui.show(70)}"), ("70 to 180", "low risk", f"{ui.num(70)} to {ui.show(180)}"), ("Above 180", "not sure", f"Above {ui.show(180)}")]
bar = "".join(f'<div style="width:{k["share"][n] * 100:.2f}%;background:{C[c]}"></div>' for n, c, _ in parts if k["share"][n] > 0)
key = "".join(f'<div><span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:{C[c]};margin-right:8px"></span>'
              f'{label}: <b>{"under 1%" if 0 < k["share"][n] < .01 else f"{k['share'][n]:.0%}"}</b></div>' for n, c, label in parts)
st.html(f'<div style="display:flex;gap:2px;height:30px;border-radius:4px;overflow:hidden">{bar}</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px 28px;margin-top:12px;color:{C["ink"]}">{key}</div>')
a, b, c = st.columns(3)
a.metric("Average glucose", ui.show(k["mean"]))
b.metric("Times you went low", k["low_episodes"])
c.metric("Days of data", f"{k['days']:.0f}" if k["days"] >= 1 else "Under 1")

st.subheader("Glucose over time")
span = st.segmented_control("Show", ["Last day", "Last 3 days", "Last 2 weeks"], default="Last day") or "Last day"
days = {"Last day": 1, "Last 3 days": 3, "Last 2 weeks": 14}[span]
part = d[d["time"] > d["time"].max() - pd.Timedelta(days=days)]
if len(part) > 1500:
    part = part.iloc[::len(part) // 1500 + 1]
ui.glucose_chart(part, "time", "Time", "T")

if k["days"] >= 3:
    st.subheader("Your usual day")
    st.write("The line is your middle value at each hour. The band holds 8 out of 10 of your readings.")
    import altair as alt
    h = cgm.by_hour(d)
    for col in ("low", "mid", "high"):
        h[col] = h[col].map(ui.num)
    x = alt.X("hour:Q", title="Hour of the day", scale=alt.Scale(domain=[0, 23]), axis=alt.Axis(values=[0, 3, 6, 9, 12, 15, 18, 21], format="02d", grid=False))
    tip = [alt.Tooltip("hour:Q", title="Hour"), alt.Tooltip("mid:Q", title="Middle"), alt.Tooltip("low:Q", title="8 in 10 from"), alt.Tooltip("high:Q", title="to")]
    band = alt.Chart(h).mark_area(color=C["line"], opacity=.2).encode(x=x, y=alt.Y("low:Q", title=f"Glucose ({S.unit})", scale=alt.Scale(domain=[0, max(h["high"].max() * 1.05, ui.num(200))])), y2="high:Q", tooltip=tip)
    mid = alt.Chart(h).mark_line(color=C["line"], strokeWidth=3).encode(x=x, y="mid:Q", tooltip=tip)
    rule = alt.Chart({"values": [{"y": ui.num(70)}]}).mark_rule(color=C["high risk"], strokeWidth=2).encode(y="y:Q")
    st.altair_chart(ui.style(band + mid + rule, 260), theme=None, width="stretch")

g, t, when = cgm.latest(d)
st.subheader("Use your last reading")
st.write(f"**{ui.show(g)}**" + (f", {ui.trend_word(t)}," if t is not None else ",") + f" recorded {when:%d %B %Y at %H:%M}.")
st.caption("Only use this if it is from the last few minutes.")
a, b = st.columns([1, 1])
if a.button("Use it in Check", type="primary", width="stretch"):
    S.glucose = g
    if t is not None:
        S.trend = max(-3.0, min(3.0, t))
    S.step = 3 if t is not None else 2
    st.switch_page("views/check.py")
if b.button("Remove this data", width="stretch"):
    S.sensor = None
    st.rerun()
