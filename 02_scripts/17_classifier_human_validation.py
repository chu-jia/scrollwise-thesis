"""ScrollWise - 17 human check of the classifier (exploratory).
40 randomly drawn chapters (sheet written by script 12) were labelled by the researcher (C. Jia) without seeing
the model predictions or the participants' choices: 04_manual_coding/12_classifier_validation_human_CJ.xlsx.
Compared with the actual choices and with Qwen2.5-7B (prompt version 2, script 12b). One '?' (C302 analogy) excluded.
Note: the researcher's genre/role criteria partly differ from the generation prompt (e.g. 'worry' as a cue for
suspense, 'recalling' for evidence_checker), so genre/role results describe this coder's reading, not an ideal coder.
"""
import sys; sys.path.insert(0, "02_scripts")
import numpy as np, pandas as pd
from sim_common import load
st, _ = load()
h = pd.read_excel("04_manual_coding/12_classifier_validation_human_CJ.xlsx")
for c in ["human_genre", "human_role", "human_analogy"]: h[c] = h[c].astype(str).str.strip()
q = pd.read_csv("05_output/tables/12b_llm_classification_raw_schema.csv", dtype=str)
m = h.drop(columns="story_text").merge(st[["chapter_id", "genre", "role", "analogy", "in_analysis_sample"]], on="chapter_id").merge(q, on="chapter_id")
assert len(m) == 40  # original random human-check draw
# Principal report uses the chapters belonging to the 292-chapter analysis corpus.
# Accept the boolean/string encodings produced by the existing workbook loader.
main_sample = m["in_analysis_sample"].astype(str).str.strip().str.lower().isin(["true", "1", "1.0"])
m = m.loc[main_sample].copy()
assert len(m) == 38, "Expected 38 human-labelled chapters in the principal analysis sample"
def kap(a, b):
    labs = sorted(set(a) | set(b)); po = np.mean(a == b); pe = sum(np.mean(a == l) * np.mean(b == l) for l in labs); return (po - pe) / (1 - pe)
rows, cts = [], {}
for d in ["genre", "role", "analogy"]:
    s = m[m["human_" + d] != "?"]; H, T, Q = s["human_" + d].values, s[d].values, s["pred_" + d].values
    rows.append(dict(dimension=d, n=len(s), human_correct=int((H == T).sum()), human_accuracy=(H == T).mean(), human_kappa=kap(H, T),
                     qwen_correct=int((Q == T).sum()), qwen_accuracy=(Q == T).mean(), qwen_kappa=kap(Q, T),
                     human_qwen_agreement=(H == Q).mean(), human_qwen_kappa=kap(H, Q),
                     majority_baseline=pd.Series(T).value_counts(normalize=True).iloc[0], chance=1 / len(set(st[d]))))
    cts[d] = pd.crosstab(pd.Series(T, name="actual choice"), pd.Series(H, name="human label"), margins=True, margins_name="total")
R = pd.DataFrame(rows).round(3); R.to_csv("05_output/tables/17_classifier_human_validation.csv", index=False)
with pd.ExcelWriter("05_output/tables/17_classifier_human_validation_confusion.xlsx") as w:
    for d, ct in cts.items(): ct.to_excel(w, sheet_name=d)
print(R.to_string())
