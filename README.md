# DiaFit Coach

**If I start being active now, how likely is my glucose to drop below 70 mg/dL in the next 2 hours?**

DiaFit Coach answers with a calibrated risk, or says "not sure". It was built and tested on real sensor data from
people with type 1 diabetes.

> Student research demo, not a medical device. It gives no insulin or food advice. It has not been tested on type 2
> diabetes, on children, or by clinicians.

![The answer screen](docs/check.png)

![Tracking the next 2 hours](docs/track.png)

## What the app does

| Page | What it is for |
|---|---|
| **Check** | One question per screen: turn the glucose dial, tap your trend arrow, see the answer as 100 dots. Everything on one page is also available |
| **Track** | Dot runs a 2-hour track. A sound and message ask you to check every 15 minutes, and a low reading gives a warning |
| **Exercises** | Search by place, age and time, then follow steps with a timer |
| **Journal** | Expected lows against real lows, badges for checking, and a printable report for a care team |
| **Sensor data** | LibreView, Dexcom Clarity or simple CSV files: time in range, usual day, low count |
| **Practice** | A five-round game: guess how many of 100 starts go low |
| **How it works** | Scores, mistakes and limits in plain language |
| **Settings** | Text size, unit, sound, animations, delete all data |

Built to be easy at any age: three text sizes, large buttons, read-aloud, plain words, no meaning carried by colour alone, and
animations that respect the device setting and can be switched off. Studies of older adults using diabetes apps found that
[unclear functions, menus and small text](https://pmc.ncbi.nlm.nih.gov/articles/PMC4376102) were the main barriers.

The journal, settings and a running activity are kept in the browser on that device. Reminders work only while the page is open.

## Results

Tested on people the model had never seen: 1,125 activity bouts, 200 followed by a low, 23 people.
Intervals come from resampling whole people.

| Model | ROC AUC (95% interval) | Brier (lower is better) |
|---|---|---|
| **Glucose + trend, logistic (shipped)** | **0.80 (0.75 to 0.84)** | **0.112** |
| Glucose + trend + duration, logistic (baseline) | 0.79 (0.74 to 0.83) | 0.114 |
| XGBoost, same 3 inputs | 0.78 (0.74 to 0.83) | 0.114 |
| XGBoost, 9 inputs (adds insulin, carbs, steps, heart rate, time) | 0.80 (0.75 to 0.84) | 0.116 |
| XGBoost, 14 inputs | 0.80 (0.76 to 0.84) | 0.116 |
| Always guessing the average | 0.50 | 0.139 |

What the shipped model does in practice:

- It answers 81% of the time and says "not sure" for the rest.
- After "low risk", a low still followed 5% of the time. After "high risk", 36%.
- **16% of all lows were wrongly called low risk.** This is the main reason it must not be used for real decisions.

## What I learned

1. **Most lows come after the activity ends.** 62% of the lows in the 2-hour window began once the activity was over.
2. **Bigger models did not help.** XGBoost with 14 inputs did no better than two numbers, so the simple model ships.
   [A 2026 study](https://link.springer.com/article/10.1007/s00125-026-06692-8) of 16,430 workouts also found that a
   3-input model came close to one with 406.
3. **One person can fake a result.** One participant has 573 days of data and supplies 57% of the bouts. Every score
   here limits how much each person counts.

## What did not work

- **Personalisation.** Adding a person's own first 3 or 7 days gave no measurable gain. Of the three people with months
  of data, one improved after 28 days, one got worse at 14 and 28 days, and one had only 2 lows to test on.
- **Comparing workout lengths.** Longer activity looked slightly *safer* in this data, most likely because people stop
  early when they feel low. Showing that as advice would be dangerous, so duration was removed from the app.

The shipped model was picked after seeing these results. The gaps between models are small, so treat the ranking as
tentative until it is repeated on other data.

## Data problems found and handled

All rules are in `diafit/config.py` and `diafit/data.py`.

| Problem in the files | What the code does |
|---|---|
| Glucose gaps filled with straight lines, some for hours | Removes straight runs of 45 minutes or more |
| 5-minute values are filled in between sensor readings, which can leak the next reading | Uses only glucose at least 15 minutes old |
| Carbs in 10 g servings for most people, grams for a few | Converts to grams (a guess based on entry size) |
| No insulin or carb log for some people | Marks as unknown, not zero |

## Run it

```
python -m venv .venv
.venv\Scripts\activate            # Windows; use  source .venv/bin/activate  on macOS/Linux
pip install -r requirements.txt
streamlit run app.py
python -m pytest -q
```

### Retrain

1. Download the [HUPA-UCM Diabetes Dataset](https://data.mendeley.com/datasets/3hbcscwz44/1) and unzip it into `data/HUPA-UCM/`.
2. Run `python train.py --data data/HUPA-UCM` (a few minutes). It rewrites `models/diafit.json` and `reports/results.json`.

## Layout

| Path | Purpose |
|---|---|
| `app.py`, `views/` | Streamlit app, one file per page |
| `diafit/ui.py`, `widgets.py`, `dot.py` | Shared interface, browser components (dial, track, player, saving), the character |
| `diafit/cgm.py`, `journal.py`, `report.py`, `saved.py` | Sensor files, journal, printable report, checks on saved data |
| `diafit/data.py`, `features.py` | Cleaning, activity detection, inputs and labels |
| `diafit/model.py` | Baseline, XGBoost, calibration, "not sure" rule |
| `diafit/evaluate.py` | Unseen-person testing, intervals, personalisation study |
| `diafit/deploy.py` | Shipped model as plain JSON, with fixed safety rules in front of it |
| `data/exercises.json` | The original app's exercise list, cleaned |
| `tests/` | Includes checks that no input can see the future |

## Limits

- Activity is detected from step counts (about 50 steps a minute for 15 minutes or more). Cycling, swimming and weights are missed.
- Only 23 people, all with type 1 diabetes, and few lows per person.
- The app takes your current reading, while training used readings at least 15 minutes old.
- The "not sure" rule targets a 20% error rate per outcome. That is not guaranteed for any one person.

## Credit

Data: Hidalgo et al., *HUPA-UCM Diabetes Dataset*, Mendeley Data, 2024, DOI 10.17632/3hbcscwz44.1, CC BY 4.0.
Sensor file reading was tested on small samples in the LibreView and Dexcom layouts, not on real exports.
Font: Atkinson Hyperlegible Next, SIL Open Font License (`static/FONT-LICENSE.txt`).
The original 2025 version of DiaFit Coach was a rule-based exercise planner; it is in this repository's git history.
