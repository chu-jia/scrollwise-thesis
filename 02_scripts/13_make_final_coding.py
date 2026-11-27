"""ScrollWise - 13 final coding of the key content after discussion with the second coder.

Principle: where the second coder agreed with the researcher's proposal, the proposal is used;
  where she did not agree, her decision is used. All other codes stay the researcher's original codes.
  The 20 rows of the discussion sheet returned by V. Vallesi
  (04_manual_coding/second_coding_discussion_sheet_VV.xlsx): 'yes' -> the proposed codes;
  'no' -> her decision (S07 D, S10 A and B, S12 E, S36 C).
  At her request, the two rules stated in her decisions are applied to all stories of the chapter,
  which changes two further stories (C092 ch2 C as S36; C029 ch1 D, same wording as S07).
  Readings clarified in rows where she agreed with the proposal are not extended to other stories.
Two earlier, withdrawn versions also extended those readings (Appendix D of the thesis); they are not part of this repository.
Input (unchanged):  04_manual_coding/story_key_content_coding_sheet - manual (v2).xlsx (original independent codes)
Output:             04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx
Script 07 keeps reading the original file for agreement BEFORE discussion.
"""
import re, shutil
import pandas as pd, openpyxl

SRC = "04_manual_coding/story_key_content_coding_sheet - manual (v2).xlsx"
DISC = "04_manual_coding/second_coding_discussion_sheet_VV.xlsx"
OUT = "04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx"
COL = "elements_final (A–E: 1/0/?)"
VV_NO = {"S07": ["D"], "S10": ["A", "B"], "S12": ["E"], "S36": ["C"]}   
SAME_CASE = [("C092", "C", "S36", "ch2 C: only 'harder to unwind' / 'restful night', no link to sleep (same case as S36)"),
             ("C029", "D", "S07", "ch1 D: 'saving one useful action and stopping' without any reference to the reading (same wording as S07)")]


def parse(s): return dict(kv.split("=") for kv in re.split(r";\s*", s))
def fmt(d): return "; ".join(f"{k}={v}" for k, v in d.items())
def final(d): return 0 if "0" in d.values() else ("?" if "?" in d.values() else 1)


st = pd.read_excel(SRC, sheet_name="coding")
assert st.chapter_id.is_unique and len(st) == 312
idx = {c: i for i, c in enumerate(st.chapter_id)}
orig = st[COL].map(parse).tolist()
new = [dict(d) for d in orig]

# ---- 1. discussion rows ---------------------------------------------------------------------------------
ds = pd.read_excel(DISC, sheet_name="discussion", dtype=str)
assert len(ds) == 20
no_rows = ds.loc[ds["Vanessa_agree (yes / no)"].str.lower() == "no", "sc_id"].tolist()
assert sorted(no_rows) == sorted(VV_NO), no_rows
log = []
for _, r in ds.iterrows():
    cid, sid = r["chapter_id"], r["sc_id"]
    if sid == "S11":   # coded later by the second coder; the researcher's original codes were hidden from her
        vv = {e: str(r[f"{e}_second"]) for e in "ABCDE"}
        assert all(v == "1" for v in vv.values()) and all(v == "1" for v in orig[idx[cid]].values()), "S11 differs"
        continue
    agree = str(r["Vanessa_agree (yes / no)"]).strip().lower()
    prop = {t[0]: t[1:] for t in str(r["proposed_elements (Chu, to be discussed)"]).split()}
    assert set(prop) == set(orig[idx[cid]]), (sid, prop)
    if agree == "no":
        for e in VV_NO[sid]:
            assert str(r[f"{e}_second"]) in ("0", "?"), (sid, e)   # her own rating was 0 or unsure; her comment decides 0
            prop[e] = "0"
    else:
        assert agree == "yes", (sid, agree)
    for e, v in prop.items():
        if v != orig[idx[cid]][e]:
            assert orig[idx[cid]][e] == "1" and v == "0", (sid, e)
            new[idx[cid]][e] = v
            log.append(dict(chapter_id=cid, element=e, source=f"discussion {sid}",
                            status="decided with the second coder" if agree == "yes" else "decided by the second coder (she did not agree with the proposal)",
                            second_coder_comment=r["Vanessa_comment"] if isinstance(r["Vanessa_comment"], str) else ""))

# ---- 2. same case as a decision of the second coder ----------------------------------------------------
for cid, e, ref, why in SAME_CASE:
    assert new[idx[cid]][e] == "1"
    new[idx[cid]][e] = "0"
    log.append(dict(chapter_id=cid, element=e, source=f"same case as {ref}",
                    status="same case as a decision of the second coder; her rule applied as she asked", second_coder_comment=why))

lg = pd.DataFrame(log)
lg.insert(1, "chapter", [int(st.chapter[idx[c]]) for c in lg.chapter_id])
lg.insert(2, "in_analysis_sample", [bool(st.in_analysis_sample[idx[c]]) for c in lg.chapter_id])
lg["original"] = 1; lg["final"] = 0
lg["chapter_code_original"] = [final(orig[idx[c]]) for c in lg.chapter_id]
lg["chapter_code_final"] = [final(new[idx[c]]) for c in lg.chapter_id]
lg["text"] = [st.story_text[idx[c]].replace("\n", " ") for c in lg.chapter_id]

# ---- write ------------------------------------------------------------------------------------------------
shutil.copyfile(SRC, OUT)
st["elements_original_v2"] = st[COL]; st["key_content_stated_original_v2"] = st.key_content_stated
st[COL] = [fmt(d) for d in new]; st["key_content_stated"] = [final(d) for d in new]
wb = openpyxl.load_workbook(OUT)
ws = wb["coding"]; hdr = [c.value for c in ws[1]]
for name in ["elements_original_v2", "key_content_stated_original_v2"]:
    ws.cell(1, ws.max_column + 1).value = name; hdr.append(name)
for i in range(len(st)):
    for col in [COL, "key_content_stated", "elements_original_v2", "key_content_stated_original_v2"]:
        v = st[col].iloc[i]; ws.cell(i + 2, hdr.index(col) + 1).value = v.item() if hasattr(v, "item") else v
ni = hdr.index("note (reason for the score)") + 1
ws.cell(1, ni).value = "note (reason for the ORIGINAL score, before discussion)"
nf = ws.max_column + 1; ws.cell(1, nf).value = "final_coding_note (12 Nov 2026)"
for cid, g in lg.groupby("chapter_id"):
    ws.cell(idx[cid] + 2, nf).value = ("Changed after discussion: " + ", ".join(f"{e} 1->0" for e in g.element) +
                                       ". The original reason in the previous column no longer applies to these elements; see sheet 'changes'.")
wr = wb["rules"]
for line in [None,
             "CODING AFTER DISCUSSION (12 Nov 2026, script 13 version 3). Codes were changed only where the second coder decided so "
             "(discussion sheet returned 11 Nov 2026: 15 agreements, 4 different decisions: S07 D, S10 A, S12 E, S36 C; S11 coded later, all 1, same as the original codes).",
             "Researcher's proposal used where the second coder agreed; her decision used where she did not agree; all other codes are the original codes. "
             "As she asked, her rules were applied in the same way to the other stories: C092 (ch2 C, as S36) and C029 (ch1 D, as S07) set to 0.",
             "All other codes are the original independent codes. Agreement before discussion is computed from the original codes (file 'manual (v2)')."]:
    wr.append([line])
wc = wb.create_sheet("changes"); wc.append(list(lg.columns))
for row in lg.itertuples(index=False): wc.append(list(row))
wb.save(OUT)

# ---- checks ---------------------------------------------------------------------------------------------
chk = pd.read_excel(OUT, sheet_name="coding")
assert (chk.key_content_stated == [final(parse(s)) for s in chk[COL]]).all()
assert (chk.elements_original_v2 == pd.read_excel(SRC, sheet_name="coding")[COL]).all()
diff = [(c, e) for c, a, b in zip(chk.chapter_id, chk.elements_original_v2, chk[COL]) for e in parse(a) if parse(a)[e] != parse(b)[e]]
assert sorted(diff) == sorted(zip(lg.chapter_id, lg.element)), "changes sheet does not match the codes"
for s, d in [("all 312", chk), ("analysis 292", chk[chk.in_analysis_sample])]:
    print(s, "complete original", int(d.key_content_stated_original_v2.sum()), "/", len(d), "-> final", int(d.key_content_stated.sum()))
    print(d.groupby("chapter").agg(orig=("key_content_stated_original_v2", "sum"), final=("key_content_stated", "sum")).T.to_string())
print(lg[["chapter_id", "element", "source", "in_analysis_sample", "chapter_code_original", "chapter_code_final"]].to_string())
