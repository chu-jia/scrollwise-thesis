"""Independent Python check of script 08 (descriptives, completeness patterns and the
outcome ~ number of complete chapters regressions). The GLMM is not re-estimated here.
Run from the project folder:  python 02_scripts/python_crosscheck/crosscheck_08.py
"""
import pandas as pd
from scipy import stats
d = pd.read_csv("03_derived_data/scrollwise_analysis_data.csv")
st = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx", sheet_name="coding")
k = pd.read_csv("03_derived_data/story_chapters_key.csv")
m = st.merge(k, on="chapter_id"); m = m[m.study_id.notna()]
nar = d[d.condition == "narrative"].copy()
assert m.groupby("study_id").chapter.apply(sorted).apply(lambda x: x == [1, 2, 3, 4]).all()
assert set(m.study_id) == set(nar.study_id)
m = m.merge(d[["study_id"] + [f"comp_q{i}_correct" for i in range(1, 5)]], on="study_id")
m["correct"] = [r[f"comp_q{r.chapter}_correct"] for _, r in m.iterrows()]
print(m.groupby(["chapter", "key_content_stated"]).correct.agg(["sum", "count"]))
nar["n_complete"] = nar.study_id.map(m.groupby("study_id").key_content_stated.sum())
print(nar.n_complete.value_counts().sort_index().to_dict())
print(m.pivot(index="study_id", columns="chapter", values="key_content_stated").astype(int).astype(str).agg("".join, axis=1).value_counts().to_dict())
for v in ["FA", "PP", "ENJ", "INT", "TS", "comp_total_correct"]:
    r = stats.linregress(nar.n_complete, nar[v])
    print(v, round(r.slope, 3), round(r.pvalue, 3), nar.groupby("n_complete")[v].agg(["count", "mean", "std"]).round(2).to_dict("index"))
