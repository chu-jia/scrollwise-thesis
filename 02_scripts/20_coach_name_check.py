"""Coach name (Mia/Ari) by condition in the analysis sample, and timing of the choice
relative to the preset value and to randomisation.
Usage: python 02_scripts/20_coach_name_check.py <project folder>
Writes 05_output/tables/20_coach_name_check.txt. Uses 03_derived_data/study_id_mc_id_map.csv (see script 18).

Reproduces the statements in Chapter 3: every analysed participant has a recorded choice
1-13 s after the preset value and before the assignment; 103 Mia, 44 Ari;
chi2(1) = 0.44, p = .505 (no continuity correction, as for chat entry)."""
import sys, io, os, zipfile
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

B = sys.argv[1].rstrip('/') + '/'
_log = open(B + "05_output/tables/20_coach_name_check.txt", "w", encoding="utf-8")
def say(*a):
    print(*a); print(*a, file=_log)
z = zipfile.ZipFile(B + "01_raw_data/mobilecoach_analytics_export.zip")

# Final coach value per app participant
v = pd.read_csv(io.BytesIO(z.read("variables-table.csv")), sep=";", dtype=str)[["Participant ID", "$coach"]]
MAP = B + "03_derived_data/study_id_mc_id_map.csv"   # study ID <-> app ID, no Prolific IDs (created by script 18)
if not os.path.exists(MAP):
    pd.read_csv(B + "03_derived_data/KEY_prolific_to_study_id_DO_NOT_SHARE.csv", dtype=str)[["study_id", "mc_id"]].to_csv(MAP, index=False)
k = pd.read_csv(MAP, dtype=str)
s = pd.read_csv(B + "03_derived_data/scrollwise_analysis_data.csv")[["study_id", "condition"]]
m = s.merge(k, on="study_id", how="left").merge(v, left_on="mc_id", right_on="Participant ID", how="left")
assert len(m) == len(s) == 147, f"expected 147 analysed participants, got {len(m)}"
assert m["$coach"].notna().all(), "analysed participant without a coach value"

# Distribution by condition; chi2 without continuity correction (same as the chat-entry test)
t = pd.crosstab(m.condition, m["$coach"])
chi2, p, dof, _ = chi2_contingency(t, correction=False)
say(t)
say("totals:", m["$coach"].value_counts().to_dict())
say(f"chi2({dof}) = {chi2:.2f}, p = {p:.3f}")

# Timing, restricted to the analysis sample
h = pd.read_csv(io.BytesIO(z.read("variables-history-list.csv")), sep=";", dtype=str)
h["t"] = h["Timestamp"].astype(float) / 1000  # ms -> s
h = h[h["Participant ID"].isin(m["Participant ID"])]

rows = []
for pid, g in h.groupby("Participant ID"):
    c = g[g["Variable Name"] == "$coach"].sort_values("t")
    a = g[(g["Variable Name"] == "$armAssigned") & (g["Variable Value"] == "1")]
    rows.append({
        "pid": pid,
        "n_coach_records": len(c),
        "preset_to_choice_s": c.t.iloc[-1] - c.t.iloc[0] if len(c) > 1 else np.nan,
        "choice_before_assignment": (c.t.iloc[-1] < a.t.min()) if len(c) and len(a) else np.nan,
    })
r = pd.DataFrame(rows)

say(f"\nanalysed participants with history: {len(r)} of {len(m)}")
say("coach records per participant:", r.n_coach_records.value_counts().sort_index().to_dict())
d = r.preset_to_choice_s.dropna()
say(f"preset -> choice: n = {len(d)}, range {d.min():.1f}-{d.max():.1f} s, median {d.median():.1f} s")
say("last coach record before assignment:", r.choice_before_assignment.value_counts(dropna=False).to_dict())
