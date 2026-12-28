"""Shared pieces of the interface."""
import json
from pathlib import Path
import streamlit as st
from . import dot
from .deploy import Deployed

ROOT = Path(__file__).resolve().parents[1]
TRENDS = {"↓ Falling fast": -2.0, "↘ Falling": -1.5, "→ Steady": 0.0, "↗ Rising": 1.5, "↑ Rising fast": 2.0}
MGDL, MMOL = "mg/dL", "mmol/L"
LIGHT = {"low risk": "#008a72", "not sure": "#c08a00", "high risk": "#ad1f45", "ink": "#14304a", "muted": "#50677c",
         "grid": "#dbe5ee", "line": "#1d5fa8", "bg": "#fbfdff", "dot": "#9db7cf", "ramp": ["#e6f0fa", "#0f4c8c"], "flip": 48}
DARK = {"low risk": "#14a898", "not sure": "#c39400", "high risk": "#e0457a", "ink": "#e8f0f7", "muted": "#a9bccd",
        "grid": "#2a4158", "line": "#6db0f2", "bg": "#10202f", "dot": "#5f7f9d", "ramp": ["#1c3650", "#8cc4fa"], "flip": 36}
ICONS = {"low risk": "✓", "not sure": "?", "high risk": "!"}


@st.cache_resource
def model():
    return Deployed(ROOT / "models/diafit.json")


@st.cache_data
def load_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def colours():
    try:
        return DARK if st.context.theme.type == "dark" else LIGHT
    except Exception:
        return LIGHT


def init():
    for k, v in {"unit": MGDL, "glucose": 130.0, "trend": 0.0, "activity": None, "session": None, "journal": [],
                 "sensor": None, "sensor_is_example": False, "size": "Normal", "guided": True, "motion": True, "sound": True,
                 "welcomed": False, "checks": 0, "readings": 0, "practice": 0, "step": 1, "loaded": False, "wipe": False}.items():
        st.session_state.setdefault(k, v)


def show(mg):
    """Glucose in the person's own unit."""
    return f"{mg / 18:.1f} mmol/L" if st.session_state.unit == MMOL else f"{mg:.0f} mg/dL"


def num(mg):
    return round(mg / 18, 1) if st.session_state.unit == MMOL else round(mg)


def glucose_input(label, value_mg, key, where=st):
    """Number box in the chosen unit; always returns mg/dL."""
    if st.session_state.unit == MMOL:
        return where.number_input(f"{label} (mmol/L)", 2.0, 30.0, float(min(30, max(2, round(value_mg / 18, 1)))), 0.1,
                                  format="%.1f", key=f"{key}_mmol") * 18
    return float(where.number_input(f"{label} (mg/dL)", 36, 540, int(min(540, max(36, round(value_mg)))), 1, key=f"{key}_mg"))


def trend_word(t):
    return ("falling fast" if t <= -2 else "falling" if t <= -1 else "steady" if t < 1 else "rising" if t < 2 else "rising fast")


def dots(p):
    """100 starts like this one: the share expected to go low sits under the 70 line."""
    c, n = colours(), max(1, min(99, round(p * 100)))
    def block(count, fill, cls=""):
        dot = f'<div class="{cls}" style="aspect-ratio:1;border-radius:50%;background:{fill}"></div>'
        return ('<div aria-hidden="true" style="display:grid;grid-template-columns:repeat(25,1fr);gap:4px 5px">' + dot * count + "</div>")
    st.html(f"""<style>@media (prefers-reduced-motion: {'no-preference' if st.session_state.motion else 'x'}){{.drop{{animation:drop .45s ease-in both}}
        @keyframes drop{{from{{transform:translateY(-40px);opacity:.2}}to{{transform:none;opacity:1}}}}}}</style>
        <div style="color:{c['muted']};margin-bottom:8px">{100 - n} stay above {show(70)}</div>{block(100 - n, c['dot'])}
        <div style="height:3px;background:{c['ink']};margin:9px 0"></div>{block(n, c['high risk'], 'drop')}
        <div style="color:{c['ink']};font-weight:700;margin-top:8px">{n} go low within 2 hours</div>""")


def face(mood, width=96):
    return f'<img alt="" src="{dot.uri(mood, st.session_state.motion)}" style="width:{width}px;flex:none">'


MOODS = {"low risk": "calm", "not sure": "thinking", "high risk": "worried"}


def headline(decision, title, text, mood=None):
    c = colours()
    st.html(f"""<div role="status" style="display:flex;gap:18px;align-items:center;margin-bottom:4px">{face(mood or MOODS[decision])}
        <div><div style="font-size:1.75rem;font-weight:700;line-height:1.2;color:{c['ink']}"><span aria-hidden="true" style="display:inline-block;
        width:1.25em;height:1.25em;line-height:1.25em;border-radius:50%;background:{c[decision]};color:{c['bg']};text-align:center;font-size:.8em;
        margin-right:.4em">{ICONS[decision]}</span>{title}</div>
        <div style="margin-top:6px;line-height:1.5;color:{c['ink']}">{text}</div></div></div>""")


def says(text, mood="hello", width=110):
    """Dot with a speech bubble. Text must come from the app, not from a person."""
    c = colours()
    st.html(f"""<div style="display:flex;gap:14px;align-items:center">{face(mood, width)}<div style="background:{'#1a2f43' if c is DARK else '#eaf1f7'};
        border-radius:4px 18px 18px 18px;padding:14px 18px;line-height:1.5;color:{c['ink']}">{text}</div></div>""")


SCALE = {"Normal": 17, "Large": 21, "Extra large": 25}


def style(chart, height=260):
    c = colours()
    return (chart.properties(height=height, background="transparent").configure_view(stroke=None)
            .configure_axis(labelColor=c["muted"], titleColor=c["muted"], gridColor=c["grid"], domainColor=c["grid"],
                            tickColor=c["grid"], labelFontSize=SCALE[st.session_state.size] - 4, titleFontSize=SCALE[st.session_state.size] - 4, titleFontWeight="normal", labelFont="Atkinson",
                            titleFont="Atkinson"))


def glucose_chart(df, x, x_title, x_type="Q", points=False, domain=None, height=280):
    """One glucose line with the 70 threshold named directly on the plot."""
    import altair as alt
    c = colours()
    d = df.assign(value=df["glucose"].map(num))
    top = max(d["value"].max() * 1.08, num(200))
    enc_x = alt.X(f"{x}:{x_type}", title=x_title, scale=alt.Scale(domain=domain) if domain else alt.Undefined)
    if x_type == "Q":
        enc_x = enc_x.axis(values=list(range(0, int(domain[1]) + 1, 30)))
    else:
        enc_x = enc_x.axis(grid=False, labelOverlap=True, tickCount=6)
    base = alt.Chart(d).encode(x=enc_x, y=alt.Y("value:Q", title=f"Glucose ({st.session_state.unit})", scale=alt.Scale(domain=[0, top])),
                               tooltip=[alt.Tooltip(f"{x}:{x_type}", title=x_title), alt.Tooltip("value:Q", title=st.session_state.unit)])
    line = base.mark_line(strokeWidth=2, color=c["line"], point=alt.OverlayMarkDef(size=80, color=c["line"]) if points else False)
    rule = alt.Chart({"values": [{"y": num(70)}]}).mark_rule(color=c["high risk"], strokeWidth=2).encode(y="y:Q")
    text = alt.Chart({"values": [{"y": num(70), "t": f"Low: {num(70)}"}]}).mark_text(
        align="left", dx=6, dy=12, color=c["ink"], fontSize=13, font="Atkinson").encode(x=alt.value(0), y="y:Q", text="t:N")
    st.altair_chart(style(line + rule + text, height), theme=None, width="stretch")
