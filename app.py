"""streamlit run app.py"""
import streamlit as st
from diafit import saved, ui, widgets

st.set_page_config(page_title="DiaFit Coach", page_icon=":material/directions_run:", layout="centered")
ui.init()
S = st.session_state

# Read what this browser kept, once, before anything is written back to it.
kept = widgets.store(saved.dump(S) if S.loaded and not S.wipe else None, S.wipe)
if S.wipe:
    S.wipe = False
elif not S.loaded and kept is not None:
    for k, v in saved.load(kept).items():
        S[k] = v
    S.loaded = True
    st.rerun()

still = "" if S.motion else "*,*::before,*::after{animation:none!important;transition:none!important}"
st.html(f"""<style>
html{{font-size:{ui.SCALE[S.size]}px!important}}
.block-container{{max-width:min(940px,100%);padding-top:5rem}}
h1{{font-size:2.2rem!important;line-height:1.15!important;letter-spacing:-.01em}}
h2{{font-size:1.4rem!important}}
[data-testid="stRadio"] label{{padding:5px 0}}
.stButton button,.stFormSubmitButton button,.stDownloadButton button,.stLinkButton a{{min-height:48px}}
[class*="st-key-big_"] button{{min-height:76px;font-size:1.15rem;justify-content:flex-start;padding:10px 20px}}
[class*="st-key-big_"] button p{{font-size:1.15rem;font-weight:700}}
.st-key-tabbar{{display:none}}
@media (max-width:640px){{
  .st-key-tabbar{{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:999;background:var(--background-color,{ui.colours()['bg']});
    border-top:1px solid {ui.colours()['grid']};padding:4px 4px calc(4px + env(safe-area-inset-bottom));gap:0;flex-direction:row;flex-wrap:nowrap}}
  .st-key-tabbar>div{{flex:1 1 0;min-width:0;width:auto!important}}
  .st-key-tabbar a{{flex-direction:column;gap:0;padding:6px 0;justify-content:center;min-height:54px}}
  .st-key-tabbar a p{{font-size:12px!important}}
  .block-container{{padding-top:3.6rem;padding-bottom:7rem}} h1{{font-size:1.8rem!important}}
}}
{still}</style>""")
if ui.colours() is ui.DARK:       # the light blue dark-mode button needs dark text to be readable
    st.html('<style>[data-testid^="stBaseButton-primary"],[data-testid^="stBaseButton-primary"] *{color:#10202f!important}</style>')

page = st.navigation({
    "": [st.Page("views/check.py", title="Check", icon=":material/speed:", default=True),
         st.Page("views/track.py", title="Track", icon=":material/timer:"),
         st.Page("views/exercises.py", title="Exercises", icon=":material/fitness_center:")],
    "My data": [st.Page("views/journal.py", title="Journal", icon=":material/menu_book:"),
                st.Page("views/sensor.py", title="Sensor data", icon=":material/monitoring:")],
    "More": [st.Page("views/practice.py", title="Practice", icon=":material/school:"),
             st.Page("views/how.py", title="How it works", icon=":material/help:"),
             st.Page("views/settings.py", title="Settings", icon=":material/settings:")],
}, position="top")
widgets.top(f"{page.title}|{S.step}|{S.welcomed}|{bool(S.get('playing'))}|{S.get('quiz_round')}|{bool(S.get('quiz') and S.quiz['pick'] is not None)}")
with st.container(key="tabbar"):
    for f, t, i in [("check", "Check", "speed"), ("track", "Track", "timer"), ("exercises", "Exercise", "fitness_center"),
                    ("journal", "Journal", "menu_book"), ("settings", "More", "more_horiz")]:
        st.page_link(f"views/{f}.py", label=t, icon=f":material/{i}:")
page.run()
st.divider()
st.caption("Student research demo built on data from adults with type 1 diabetes. It is not a medical device and gives no insulin or "
           "food advice. Follow your care plan and your own sensor or meter.")
