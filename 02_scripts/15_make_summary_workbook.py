"""ScrollWise - 15 summary workbook of the stimulus checks (exploratory, post hoc).

Primary sample: the 292 chapters of the 73 Narrative participants in the analysis sample; all 312 generated
chapters are given for comparison. Reads only saved outputs (scripts 05, 06, 08, 10, 11, 12b, 13, 14) and the
final consensus coding; recomputes nothing except counts, which are checked against the saved tables.
Output: 05_output/tables/ScrollWise_stimulus_checks_summary_2026-11-12.xlsx
"""
import sys; sys.path.insert(0, "02_scripts")
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment
from sim_common import load

T = "05_output/tables/"
OUT = T + "ScrollWise_stimulus_checks_summary_2026-11-12.xlsx"
DIM = {"genre": "genre", "role": "character arc", "analogy": "analogy domain"}
SAMPLE = {"analysis sample (292)": "analysis sample (292, primary)", "all 312": "all 312 (comparison)",
          "analysis_sample": "analysis sample (292, primary)", "all": "all 312 (comparison)",
          "analysis sample": "analysis sample (292, primary)"}

# ---- coding: completeness (final consensus vs original, from the coding file) -----------------------
fc = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx", sheet_name="coding")
kc = pd.read_csv(T + "05_story_key_content.csv")
rows = []
for set_, d in [("analysis_sample", fc[fc.in_analysis_sample]), ("all", fc)]:
    for ch in [1, 2, 3, 4, "total"]:
        s = d if ch == "total" else d[d.chapter == ch]
        if ch != "total":   # must agree with the table written by script 05
            r = kc[(kc.set == set_) & (kc.chapter == ch)].iloc[0]
            assert r.n == len(s) and r.stated == s.key_content_stated.sum()
        rows.append({"sample": SAMPLE[set_], "chapter": ch, "chapters": len(s),
                     "complete, before discussion (original coding)": f"{int(s.key_content_stated_original_v2.sum())} ({100*s.key_content_stated_original_v2.mean():.1f}%)",
                     "complete, coding after discussion": f"{int(s.key_content_stated.sum())} ({100*s.key_content_stated.mean():.1f}%)"})
KC = pd.DataFrame(rows)
# completeness with the agreed discussion decisions only (stated in the notes)
_ch = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx", sheet_name="changes")
_el = {r.chapter_id: dict(kv.split("=") for kv in r.elements_original_v2.split("; ")) for r in fc.itertuples()}
for r in _ch[_ch.source.str.startswith("discussion")].itertuples(): _el[r.chapter_id][r.element] = "0"
_f = fc.chapter_id.map(lambda c: 0 if "0" in _el[c].values() else 1)
assert int(_f[fc.in_analysis_sample].sum()) == 190
EL = pd.read_csv(T + "06_key_content_elements.csv"); EL["set"] = EL.set.map(SAMPLE)
EL["share stated"] = (EL.stated / EL.n_chapters).round(3)
EL = EL.rename(columns={"set": "sample", "n_chapters": "chapters", "stated": "element stated"}).drop(columns="unresolved")
CH = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx", sheet_name="changes")
CH = CH[["chapter_id", "chapter", "in_analysis_sample", "element", "original", "final", "chapter_code_original",
         "chapter_code_final", "source", "status", "second_coder_comment", "text"]]
assert len(CH) == 10 and int(fc[fc.in_analysis_sample].key_content_stated.sum()) == 188

# ---- sample: the 5 completed Narrative sessions outside the analysis sample ------------------------------
# The five app codes are replaced by [code_1]..[code_5] in this public copy, and the input file
# 14_unmatched_narrative_sessions.csv (written by script 14) is not included, because it contains the app codes.
UN = pd.read_csv(T + "14_unmatched_narrative_sessions.csv", dtype=str)
reason = {"[code_1]": "Part 1 started but not submitted; no Part 2 record (Prolific ID linked to this app code via the Prolific export).",
          "[code_2]": "Part 1 submitted; Part 2 started and the correct code entered, but Part 2 not submitted.",
          "[code_3]": "Part 1 and Part 2 submitted, but the code entered in Part 2 differs from the app code by one digit; excluded by the exact-match rule.",
          "[code_4]": "Part 1 submitted; no Part 2 record (the participant reported to the study team an error when opening Part 2).",
          "[code_5]": "Pilot: Part 1 started but not submitted; no Part 2 record; the app code was entered on Prolific instead of in Part 2 (counted as dropout)."}
assert set(UN.app_code) == set(reason)
u = UN.set_index("app_code")   # the stated reasons must agree with the flags written by script 14
assert u.loc["[code_1]", ["linked_part1_any_record", "linked_part1_submitted", "linked_part2_submitted"]].tolist() == ["TRUE", "FALSE", "FALSE"]
assert u.loc["[code_2]", ["part2_record_with_this_code", "part2_with_this_code_submitted", "linked_part1_submitted"]].tolist() == ["TRUE", "FALSE", "TRUE"]
assert u.loc["[code_3]", ["part2_code_one_digit_off", "linked_part1_submitted", "linked_part2_submitted"]].tolist() == ["TRUE", "TRUE", "TRUE"]
assert u.loc["[code_4]", ["linked_part1_submitted", "linked_part2_submitted"]].tolist() == ["TRUE", "FALSE"]
assert u.loc["[code_5]", ["code_entered_on_prolific", "linked_part1_any_record", "linked_part1_submitted", "linked_part2_submitted"]].tolist() == ["TRUE", "TRUE", "FALSE", "FALSE"]
SM = pd.DataFrame({"app session (code)": UN.app_code, "reason not in the analysis sample": UN.app_code.map(reason)})

# ---- similarity -----------------------------------------------------------------------------------------
cmpn = {"stories within chapter (pairs)": "within chapter", "stories vs stories of other chapters (reference)": "other chapters",
        "stories vs didactic lesson of the same chapter": "didactic text"}
mod = {"tfidf": "TF-IDF", "all-MiniLM-L6-v2": "MiniLM (all-MiniLM-L6-v2)", "bge-small-en-v1.5": "BGE (bge-small-en-v1.5)"}
D = pd.concat([pd.read_csv(T + "10_lexical_similarity_descriptives.csv"), pd.read_csv(T + "11_semantic_similarity_descriptives.csv")])
D["comparison"] = D.comparison.map(cmpn); D["model"] = D.model.map(mod); D["sample"] = D["sample"].map(SAMPLE)
S1 = D.pivot_table(index=["sample", "model", "chapter"], columns="comparison", values="mean").reset_index()
S1 = S1[["sample", "model", "chapter", "within chapter", "other chapters", "didactic text"]].round(3)
C = pd.concat([pd.read_csv(T + "10_lexical_similarity_by_choice.csv"), pd.read_csv(T + "11_semantic_similarity_by_choice.csv")])
C["model"] = C.model.map(mod); C["choice"] = C.choice.map(DIM); C["sample"] = C["sample"].map(SAMPLE)
S2 = C[["sample", "model", "chapter", "choice", "mean_same", "mean_different", "difference", "perm_p_two_sided", "p_holm_12_tests"]].round(4)
S2.columns = ["sample", "model", "chapter", "choice", "mean similarity, same choice", "mean similarity, different choice",
              "difference", "permutation p", "Holm p (12 tests per model and sample)"]

# ---- classification (Qwen2.5-7B, prompt version 2) -----------------------------------------------------
st, _ = load()
raw = pd.read_csv(T + "12b_llm_classification_raw_schema.csv", dtype=str)
m = st.merge(raw, on="chapter_id"); assert len(m) == 312
acc = pd.read_csv(T + "12b_llm_classification_accuracy.csv")
A = acc[acc.chapter == "pooled"].copy()
for _, r in A.iterrows():  # saved accuracy must equal the accuracy recomputed from the raw predictions
    s = m if r["sample"] == "all 312" else m[m.in_analysis_sample.astype(bool)]
    assert abs((s["pred_" + r.choice] == s[r.choice]).mean() - r.accuracy) < 1e-12
A["correct"] = (A.accuracy * A.n).round().astype(int)
A["p"] = A.perm_p_one_sided.map(lambda p: "<0.001" if p < 0.001 else round(p, 3))
A = A.assign(sample=A["sample"].map(SAMPLE), choice=A.choice.map(DIM))
A = A[["sample", "choice", "n", "correct", "accuracy", "boot_ci_low", "boot_ci_high", "chance", "majority_baseline", "kappa", "p", "participant_vote_accuracy"]]
A.columns = ["sample", "dimension", "chapters", "correct", "accuracy", "95% CI low (participant bootstrap)", "95% CI high",
             "uniform chance", "majority-class baseline", "Cohen's kappa", "participant-level permutation p (one-sided)",
             "accuracy of participant vote over 4 chapters"]
A = A.round(3).sort_values(["sample", "dimension"], ascending=[False, True])
rec, conf = [], {}
for label, s in [("analysis sample (292, primary)", m[m.in_analysis_sample.astype(bool)]), ("all 312 (comparison)", m)]:
    for k, name in DIM.items():
        for c, g in s.groupby(k):
            rec.append({"sample": label, "dimension": name, "category": c, "chapters": len(g),
                        "correctly identified": int((g["pred_" + k] == c).sum()), "recall": round((g["pred_" + k] == c).mean(), 3),
                        "times predicted": int((s["pred_" + k] == c).sum())})
        if label.startswith("analysis"):
            conf[name] = pd.crosstab(s[k].rename("actual choice"), s["pred_" + k].rename("predicted"), margins=True, margins_name="total")
R = pd.DataFrame(rec)

notes = [
    "ScrollWise - stimulus checks (exploratory, post hoc), updated 12 Nov 2026.",
    "PRIMARY SAMPLE: 292 chapters of the 73 Narrative participants in the analysis sample (same sample for completeness, similarity and classification). All 312 generated chapters (78 completed Narrative app sessions) are shown for comparison. Group comparisons between conditions use all 147 participants.",
    "Sheet 1: why 5 completed Narrative app sessions (20 chapters) are not in the analysis sample.",
    "Key content (sheets 2-4): coding after discussion. 20 discussion rows: where the second coder agreed (15), the researcher's proposal is used; where she did not agree (4: S07, S10, S12, S36), her decision is used. All other codes are the researcher's original independent codes. As she asked, her rules were applied in the same way to the other stories, which changed C092 (as S36) and C029 (as S07). Sheet 4 lists all 10 element changes (in S10 her rating for B is used as well as for A). 188/292 chapters are complete (190 with the discussion rows alone). Agreement before discussion is unchanged: 68/78 chapters (87.2%), computed from the original independent codes; S11 was coded later (all elements 1, same as the original codes) and is not part of it.",
    "Similarity (sheets 5-6): cosine similarity; TF-IDF = word overlap; MiniLM and BGE = sentence embeddings, computed locally. Cosine values are not percentages of shared content; absolute levels differ between methods. Character names removed. Permutation test: choices shuffled across participants (10,000 permutations); Holm over the 12 tests (4 chapters x 3 choices) of each method and sample.",
    "Classification (sheets 7-9): Qwen2.5-7B-Instruct (Ollama, local), temperature 0, prompt version 2 (option descriptions from the generation prompt; answers restricted to the option keys). Version 1 produced highly concentrated predictions and is not shown. 12/12 constructed control texts were classified correctly; the classifier has not been validated against human judgements. Permutation test and bootstrap at participant level (each participant's four chapters kept together).",
]
with pd.ExcelWriter(OUT, engine="openpyxl") as w:
    pd.DataFrame({"Notes": notes}).to_excel(w, "Notes", index=False)
    SM.to_excel(w, "1 Sample", index=False)
    KC.to_excel(w, "2 Key content complete", index=False)
    EL.to_excel(w, "3 Key content elements", index=False)
    CH.to_excel(w, "4 Coding changes", index=False)
    S1.to_excel(w, "5 Similarity", index=False)
    S2.to_excel(w, "6 Similarity by choice", index=False)
    A.to_excel(w, "7 Classification accuracy", index=False)
    R.to_excel(w, "8 Recognition by category", index=False)
    r0 = 0
    for name, ct in conf.items():
        pd.DataFrame({f"{name} (analysis sample, 292 chapters)": []}).to_excel(w, "9 Confusion (292)", startrow=r0, index=False)
        ct.to_excel(w, "9 Confusion (292)", startrow=r0 + 1); r0 += len(ct) + 4
wb = load_workbook(OUT)
for ws in wb:
    for c in ws[1]: c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="top")
    for col in ws.columns: ws.column_dimensions[col[0].column_letter].width = 16
    ws.freeze_panes = "A2"
for name, width in [("Notes", 140), ("1 Sample", 0), ("4 Coding changes", 0)]:
    ws = wb[name]
    if width: ws.column_dimensions["A"].width = width
for ws, cols in [(wb["1 Sample"], {"B": 110}), (wb["4 Coding changes"], {"J": 45, "K": 70, "L": 100})]:
    for k, v in cols.items(): ws.column_dimensions[k].width = v
for name in ["Notes", "1 Sample", "4 Coding changes"]:
    for row in wb[name].iter_rows():
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
wb.save(OUT)
print(KC.to_string()); print(A.to_string())
