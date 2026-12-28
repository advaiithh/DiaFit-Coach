import re
import streamlit as st
from diafit import dot, ui, widgets

S = st.session_state
if S.get("playing"):
    e = S.playing
    st.title(e["name"])
    m = re.match(r"(\d+) min", e["duration"])
    widgets.player(e["name"], e["steps"], int(m[1]) if m else 0, dot.uri("calm", S.motion), dot.uri("proud", S.motion), S.motion)
    st.warning("Stop if you feel shaky, sweaty, dizzy or confused, and check your glucose.", icon=":material/warning:")
    if S.session:
        st.page_link("views/track.py", label="Add a glucose reading in Track", icon=":material/timer:")
    if st.button("Back to all activities", icon=":material/arrow_back:"):
        S.playing = None
        st.rerun()
    st.stop()

st.title("Find an activity")
st.write("Pick something you like, then check your glucose before you start. The model does not rank activities.")
a, b, c = st.columns(3)
place = a.segmented_control("Where", ["Indoor", "Outdoor"], default="Indoor") or "Indoor"
age = b.selectbox("Your age", ["Under 30", "30 to 59", "60 and over"])
longest = c.select_slider("Time you have", [10, 15, 20, 30, 45, 60], value=30, format_func=lambda m: f"{m} min")
find = st.text_input("Search", placeholder="For example: yoga").strip().lower()
group = {"Under 30": "young", "30 to 59": "medium", "60 and over": "older"}[age]

seen, hits = set(), []
for e in ui.load_json("data/exercises.json"):
    m = re.match(r"(\d+) min", e["duration"])
    if e["place"] == place.lower() and e["age_group"] == group and e["name"] not in seen and find in e["name"].lower() \
            and (not m or int(m[1]) <= longest):
        seen.add(e["name"])
        hits.append(e)
if not hits:
    st.info("Nothing matches. Try more time, the other place, or a different search word.")
else:
    st.caption(f"{len(hits)} {'activity' if len(hits) == 1 else 'activities'}")
for e in hits:
    with st.expander(f"**{e['name']}**, {e['duration']}"):
        st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(e["steps"], 1)))
        with st.container(horizontal=True):
            if st.button("Check my glucose first", key=f"pick_{e['name']}", type="primary"):
                S.activity, S.step = e["name"], 1
                st.switch_page("views/check.py")
            if st.button("Show me step by step", key=f"play_{e['name']}", icon=":material/play_arrow:"):
                S.playing = e
                st.rerun()
            if e["video"]:
                st.link_button("Watch video", e["video"], icon=":material/play_circle:")
