import random
import streamlit as st
from diafit import ui
from diafit.deploy import assess

S = st.session_state
ROUNDS = 5
st.title("Practice: guess the risk")


def new_round():
    names = list(ui.TRENDS)
    while True:
        g, t = random.randrange(80, 261, 10), random.choice(names)
        p = max(1, round(assess(ui.model(), g, ui.TRENDS[t])["p"] * 100))
        if not S.get("quiz") or (g, t) != (S.quiz["g"], S.quiz["t"]):
            break
    # The three choices sit far enough apart to be told apart by eye.
    wrong = [v for v in (3, 15, 35, 60, 80) if abs(v - p) >= 12]
    options = sorted([p, *random.sample(wrong, 2)])
    S.quiz = {"g": g, "t": t, "p": p, "options": options, "pick": None}


def restart():
    S.quiz_round, S.quiz_score = 1, 0
    S.quiz = None
    new_round()


def pick(v):
    S.quiz["pick"] = v
    S.quiz_score += v == S.quiz["p"]
    S.practice += 1


def following():
    S.quiz_round += 1
    if S.quiz_round <= ROUNDS:
        new_round()


if not S.get("quiz"):
    restart()
if S.quiz_round > ROUNDS:
    ui.says(f"You got {S.quiz_score} of {ROUNDS}. Two things matter most: a lower start and a falling arrow both raise the risk.", "proud", 130)
    st.button("Play again", type="primary", on_click=restart)
    st.stop()

q = S.quiz
st.progress(S.quiz_round / ROUNDS, text=f"Round {S.quiz_round} of {ROUNDS}, score {S.quiz_score}")
if q["pick"] is None:
    ui.says(f"Someone starts exercising at <b>{ui.show(q['g'])}</b> with this arrow: <b>{q['t'].lower()}</b>. "
            "Out of 100 starts like this, how many go low within 2 hours?", "thinking")
    for i, v in enumerate(q["options"]):
        st.button(f"About {v}", key=f"big_opt{i}", width="stretch", on_click=pick, args=(v,))
else:
    right = q["pick"] == q["p"]
    ui.says(("That's right! " if right else f"Not quite. You said {q['pick']}. ") + f"The model expects about <b>{q['p']}</b> in 100.",
            "proud" if right else "calm")
    ui.dots(q["p"] / 100)
    st.button("Next round" if S.quiz_round < ROUNDS else "See my score", type="primary", on_click=following, width="stretch", key="big_following")
st.caption("This is for learning only. The answers are the model's estimates, not facts about you.")
