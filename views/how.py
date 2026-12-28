import altair as alt
import pandas as pd
import streamlit as st
from diafit import ui

C, m, R = ui.colours(), ui.model().m["metrics"], ui.load_json("reports/results.json")
st.title("How it works")
st.write(f"The model learned from {R['counts']['bouts']:,} real activity periods recorded by {R['counts']['people']} people with type 1 "
         f"diabetes. {R['counts']['lows']} of them were followed by a low. It was always tested on people it had never seen.")

st.subheader("What it gets wrong")
hi, lo = m["lows_called_high_risk"], m["lows_called_low_risk"]
st.write("This is what the model said before the lows that really happened:")
parts = [("Higher risk", hi, "high risk"), ("Not sure", 1 - hi - lo, "not sure"), ("Low risk (missed)", lo, "low risk")]
st.html('<div style="display:flex;gap:2px;height:30px;border-radius:4px;overflow:hidden">'
        + "".join(f'<div style="width:{v * 100:.1f}%;background:{C[c]}"></div>' for _, v, c in parts) + "</div>"
        + f'<div style="display:flex;flex-wrap:wrap;gap:8px 28px;margin-top:12px;color:{C["ink"]}">'
        + "".join(f'<div><span style="display:inline-block;width:12px;height:12px;border-radius:3px;background:{C[c]};margin-right:8px"></span>{n}: <b>{v:.0%}</b></div>' for n, v, c in parts) + "</div>")
st.write(f"When it said low risk, a low still followed {m['low_rate_when_low_risk']:.0%} of the time. It says \"not sure\" for {1 - m['answered']:.0%} of starts.")

st.subheader("Why the model is so simple")
st.write("Bigger models with insulin, carbs, steps and heart rate did no better on new people. The dot is the score and the line is its 95% "
         "interval. 0.5 is guessing and 1.0 is perfect.")
names = {"2-input logistic (shipped)": "Glucose + trend (this app)", "3-input logistic (baseline)": "Glucose + trend + duration",
         "XGBoost, app inputs + rest": "XGBoost, 9 inputs", "XGBoost, all inputs + rest": "XGBoost, 14 inputs"}
d = pd.DataFrame([{"model": n, "auc": round(R["models"][k]["roc_auc"], 2), "lo": round(R["models"][k]["roc_auc_ci"][0], 2),
                   "hi": round(R["models"][k]["roc_auc_ci"][1], 2)} for k, n in names.items()])
y = alt.Y("model:N", sort=list(names.values()), title=None, axis=alt.Axis(labelLimit=260))
tip = [alt.Tooltip("model:N", title="Model"), alt.Tooltip("auc:Q", title="ROC AUC"), alt.Tooltip("lo:Q", title="From"), alt.Tooltip("hi:Q", title="To")]
x = alt.X("lo:Q", title="ROC AUC on people the model had never seen", scale=alt.Scale(domain=[0.5, 1]),
          axis=alt.Axis(values=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0], format=".1f"))
bars = alt.Chart(d).mark_rule(strokeWidth=3, color=C["dot"]).encode(x=x, x2="hi:Q", y=y, tooltip=tip)
pts = alt.Chart(d).mark_circle(size=150, color=C["line"], opacity=1).encode(x="auc:Q", y=y, tooltip=tip)
lab = alt.Chart(d).mark_text(dy=-15, color=C["ink"], fontSize=14, font="Atkinson").encode(x="auc:Q", y=y, text=alt.Text("auc:Q", format=".2f"))
st.altair_chart(ui.style(bars + pts + lab, 230), theme=None, width="stretch")

st.subheader("What it cannot do")
st.markdown("- It was not tested on type 2 diabetes, on children or in pregnancy.\n"
            "- Activity was found from step counts, so cycling, swimming and weights were missed.\n"
            "- It does not know about your insulin, food, sleep or illness.\n"
            "- It looks 2 hours ahead. Lows later that day or overnight are not covered.\n"
            "- It does not compare workout types or lengths, because the data could not support that safely.")
st.caption("Data: Hidalgo et al., HUPA-UCM Diabetes Dataset, Mendeley Data, 2024, DOI 10.17632/3hbcscwz44.1, CC BY 4.0.")
