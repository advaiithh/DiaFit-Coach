"""streamlit run app.py"""
import streamlit as st
from diafit import ui

st.set_page_config(page_title="DiaFit Coach", page_icon=":material/directions_run:", layout="centered")
ui.init()
st.html("""<style>
.block-container{max-width:940px;padding-top:5rem}
h1{font-size:2.3rem!important;line-height:1.15!important;letter-spacing:-.01em}
h2{font-size:1.4rem!important}
[data-testid="stRadio"] label{padding:3px 0}
</style>""")
if ui.colours() is ui.DARK:       # the light blue dark-mode button needs dark text to be readable
    st.html('<style>[data-testid^="stBaseButton-primary"],[data-testid^="stBaseButton-primary"] *{color:#10202f!important}</style>')
page = st.navigation([
    st.Page("views/check.py", title="Check", icon=":material/speed:", default=True),
    st.Page("views/track.py", title="Track", icon=":material/timer:"),
    st.Page("views/journal.py", title="Journal", icon=":material/menu_book:"),
    st.Page("views/sensor.py", title="Sensor data", icon=":material/monitoring:"),
    st.Page("views/exercises.py", title="Exercises", icon=":material/fitness_center:"),
    st.Page("views/how.py", title="How it works", icon=":material/help:"),
], position="top")
page.run()
st.divider()
st.caption("Student research demo built on data from adults with type 1 diabetes. It is not a medical device and gives no insulin or "
           "food advice. Follow your care plan and your own sensor or meter.")
