"""ScrollWise - 21 post hoc numbers on the pilot participants and on uniform lowest answers.

(a) Focused attention (FA) of the pilot participants by condition (thesis Section 7.2 and Table D.13).
(b) Participants who gave the lowest answer to all 16 rating items of the post-session questionnaire,
    or to all but two of them, and the primary comparison without them (thesis Section 7.2).
Welch t test, as in the primary analysis.
Usage: python 02_scripts/21_pilot_and_straightlining.py   (run from the project folder)
Writes 05_output/tables/21_pilot_and_straightlining.csv
"""
import pandas as pd
from scipy import stats

d = pd.read_csv("03_derived_data/scrollwise_analysis_data.csv")
assert len(d) == 147
d["pilot"] = d.pilot.astype(str).str.strip().str.lower().isin(["true", "1", "1.0", "yes"])
rows = []

# (a) pilot participants
for cond, g in d[d.pilot].groupby("condition"):
    rows.append(dict(analysis="pilot participants", group=cond, n=len(g), FA_mean=round(g.FA.mean(), 2)))

# (b) uniform lowest answers on the 16 rating items
ITEMS = ["FA1", "FA2", "FA3", "PP1", "PP2", "PP3", "TS1", "TS2", "TS3", "TS4",
         "ENJ1", "ENJ2", "ENJ3", "INT1", "INT2", "INT3"]
assert len(ITEMS) == 16
n_lowest = (d[ITEMS] == 1).sum(axis=1)          # 1 is the lowest answer of every item
low = d[n_lowest >= len(ITEMS) - 2]
for cond, g in low.groupby("condition"):
    rows.append(dict(analysis="lowest answer to at least 14 of 16 items", group=cond, n=len(g),
                     n_pilot=int(g.pilot.sum()), items_lowest=", ".join(str(x) for x in sorted(n_lowest[g.index]))))
rest = d.drop(low.index)
nar, did = rest[rest.condition == "narrative"].FA, rest[rest.condition == "didactic"].FA
t, p = stats.ttest_ind(nar, did, equal_var=False)
rows.append(dict(analysis="FA without these participants (Welch)", group="narrative - didactic",
                 n=len(rest), diff=round(nar.mean() - did.mean(), 2), t=round(t, 2), p=round(p, 3)))

out = pd.DataFrame(rows)
out.to_csv("05_output/tables/21_pilot_and_straightlining.csv", index=False)
print(out.to_string(index=False))
