import streamlit as st
from diafit import saved, ui

S = st.session_state
st.title("Settings")


def keep(name, widget, convert=lambda v: v):
    if S[widget] is not None:
        S[name] = convert(S[widget])


st.segmented_control("Text size", list(ui.SCALE), default=S.size, key="w_size", on_change=keep, args=("size", "w_size"))
st.segmented_control("Glucose unit", [ui.MGDL, ui.MMOL], default=S.unit, key="w_unit", on_change=keep, args=("unit", "w_unit"))
st.radio("Check page", ["One question at a time", "Everything on one page"], index=0 if S.guided else 1, key="w_guided", on_change=keep,
         args=("guided", "w_guided", lambda v: v.startswith("One")))
st.toggle("Reminder sound while tracking", S.sound, key="w_sound", on_change=keep, args=("sound", "w_sound"))
st.toggle("Animations", S.motion, key="w_motion", on_change=keep, args=("motion", "w_motion"))

st.subheader("More pages")
for f, t, i in [("sensor", "Sensor data", "monitoring"), ("practice", "Practice", "school"), ("how", "How it works", "help")]:
    st.page_link(f"views/{f}.py", label=t, icon=f":material/{i}:")

st.subheader("Your data")
st.write("Settings, journal and any running activity are kept in this browser on this device. Other people who use this browser can see them.")
with st.popover("Delete everything"):
    st.write("This removes your settings, journal and running activity. Download your journal first if you want to keep it.")
    if st.button("Delete it all", type="primary"):
        for k in [*saved.SETTINGS, *saved.COUNTS, "journal", "session", "sensor", "activity", "glucose", "trend", "step", "quiz", "playing"]:
            S.pop(k, None)
        S.wipe = True
        st.switch_page("views/check.py")
