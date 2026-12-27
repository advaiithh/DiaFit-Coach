"""Every threshold that shapes the dataset lives here, so results can be traced to a setting."""
BIN_MIN = 5            # dataset grid, minutes
LOW = 70               # mg/dL, hypoglycaemia threshold used for the label
HORIZON_MIN = 120      # look-ahead from activity start
# Libre 2 reports every 15 min and the 5-min grid is filled in between readings. A filled value
# can contain information from the NEXT reading, so features only see glucose this old or older.
GLUCOSE_LAG_MIN = 15
STEPS_ACTIVE = 250     # steps per 5 min (~50/min) for a bin to count as active
MIN_BOUT_MIN = 15
MAX_GAP_BINS = 1       # short pauses that do not end a bout
MAX_BOUT_MIN = 120
INSULIN_ACTION_MIN = 240
REST_EVERY_MIN = 30    # ordinary moments also used for training (never for testing), planned duration 0
CAP_BOUTS = 30         # most weight one person's bouts can carry: one person has 573 days, most have ~13
CAP_REST = 60          # same, for ordinary moments
FILLED_RUN_BINS = 9    # a perfectly straight glucose line this long is gap filling, not a sensor
MIN_BOLUS_PER_DAY = 1  # below this the insulin log is treated as missing, not as "no insulin"
MIN_CARBS_PER_DAY = 10
GRAMS_IF_ENTRY_OVER = 20   # carb logs are in 10 g servings for most people and in grams for a few
ALPHA = 0.2            # conformal error target per class
SEED = 42

BASE = ["glucose", "trend", "duration"]
SHIPPED = ["glucose", "trend"]      # duration is left out on purpose, see README "What did not work"
APP = BASE + ["iob", "carbs_2h", "steps_1h", "heart_rate", "hour_sin", "hour_cos"]
FULL = APP + ["glucose_sd_1h", "glucose_min_2h", "pct_low_24h", "slope_30", "basal_1h"]
