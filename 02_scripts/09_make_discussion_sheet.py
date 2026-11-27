"""ScrollWise - discussion sheet for the second coding (after agreement before discussion was saved by script 07).
Lists every sampled chapter with a chapter-level disagreement, an element-level disagreement, a '?' or a blank,
with the story text, both coders' element codes and notes, and empty columns for the consensus decision.
Run from the project folder:  python 02_scripts/09_make_discussion_sheet.py
Inputs are read only; the coders' original sheets are not changed."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
COD = "04_manual_coding/"
vv = pd.read_excel(COD + "ScrollWise_second_coder_sheet_VV.xlsx", sheet_name="coding", dtype=str)
st = pd.read_excel(COD + "story_key_content_coding_sheet - manual (v2).xlsx", sheet_name="coding")
key = pd.read_csv("03_derived_data/story_second_coder_key.csv", dtype=str)
elcol = [c for c in st.columns if c.startswith("elements_final")][0]
notecol = [c for c in st.columns if c.startswith("note")][0]
import hashlib, datetime, os, sys
OUT = COD + "second_coding_discussion_sheet.xlsx"
if os.path.exists(OUT):
    sys.exit("STOP: " + OUT + " already exists and may contain consensus decisions. Rename it or delete it yourself before creating a new blank sheet.")
assert key.sc_id.is_unique and key.chapter_id.is_unique, "key file has duplicate ids"
assert vv.sc_id.is_unique, "duplicate sc_id in the second-coder sheet"
assert set(vv.sc_id) == set(key.sc_id), "second-coder sheet and key file do not contain the same sc_ids"
vv["chapter_id"] = vv.sc_id.map(dict(zip(key.sc_id, key.chapter_id)))
assert vv.chapter_id.notna().all() and vv.chapter_id.is_unique
st_idx = st.set_index("chapter_id")
assert all(int(st_idx.loc[c, "chapter"]) == int(ch) for c, ch in zip(vv.chapter_id, vv.chapter)), "chapter numbers differ"
assert all(str(st_idx.loc[c, "story_text"]).strip() == str(t).strip() for c, t in zip(vv.chapter_id, vv.story_text)), "story texts differ"
for e in "ABCDE":
    bad = set(vv[e].dropna().astype(str).str.strip()) - {"0", "1", "?", "n/a", ""}
    assert not bad, f"unexpected codes in element {e}: {bad}"
def md5(f): return hashlib.md5(open(f, "rb").read()).hexdigest()
FILES = [COD + "ScrollWise_second_coder_sheet_VV.xlsx", COD + "story_key_content_coding_sheet - manual (v2).xlsx", "03_derived_data/story_second_coder_key.csv"]
ref = st.set_index("chapter_id").loc[vv.chapter_id].reset_index()
els = list("ABCDE")
def clean(x):
    x = "" if pd.isna(x) else str(x).strip()
    return "" if x in ("n/a", "nan") else x.replace(".0", "")
rows = []
for i, r in vv.iterrows():
    ch = int(r.chapter); need = els if ch == 1 else els[:4]
    e1 = dict(x.split("=") for x in ref.loc[i, elcol].split("; "))
    e2 = {e: clean(r[e]) for e in need}
    v = list(e2.values())
    c2 = "0" if "0" in v else ("1" if all(x == "1" for x in v) else ("?" if "?" in v else "blank"))
    c1 = str(int(ref.loc[i, "key_content_stated"]))
    el_dis = [e for e in need if e2[e] in ("0", "1") and e1[e] != e2[e]]
    el_q = [e for e in need if e2[e] == "?"]
    el_blank = [e for e in need if e2[e] == ""]
    reasons = []
    if c2 in ("0", "1") and c1 != c2: reasons.append("chapter-level disagreement")
    if el_dis: reasons.append("element disagreement: " + ", ".join(el_dis))
    if el_q: reasons.append("'?' by second coder: " + ", ".join(el_q))
    if el_blank: reasons.append("not coded by second coder: " + ", ".join(el_blank))
    if not reasons: continue
    rows.append(dict(sc_id=r.sc_id, chapter_id=r.chapter_id, chapter=ch, issue="; ".join(reasons),
        required_key_content=r.required_key_content, story_text=r.story_text,
        **{f"{e}_researcher": e1.get(e, "") for e in els}, **{f"{e}_second": e2.get(e, "") for e in els},
        chapter_researcher=c1, chapter_second=c2,
        note_researcher=ref.loc[i, notecol], note_second="" if pd.isna(r.note) else r.note,
        consensus_elements="", consensus_chapter="", reason_for_decision="", rule_clarification_needed=""))
d = pd.DataFrame(rows).sort_values(["chapter", "sc_id"])
wb = Workbook(); ws0 = wb.active; ws0.title = "Instructions"
for i, t in enumerate([
    "Second coding of the key content - discussion sheet",
    "The coders' original sheets are kept unchanged; agreement BEFORE discussion was saved by script 07 (05_output/tables/07_second_coder_*).",
    f"Rows: {len(d)} sampled chapters with a chapter-level disagreement, an element-level disagreement, a '?' or a blank.",
    "Codes: researcher = final manual coding (v2); second = V. Vallesi (returned 9 Nov 2026). Red = different 0/1 codes; yellow = '?' or not coded by the second coder.",
    "For each row: agree on the element codes and the chapter code, and write the reason, quoting the text evidence.",
    "If a decision requires a clarification of a rule (e.g. what counts as an explicit link to sleep in chapter 2, element C), note it in 'rule_clarification_needed'.",
    "A clarified rule must then be applied to ALL 78 chapters of that chapter number, not only to the sampled ones, and documented with its date.",
    "Agreement after discussion must not be reported as inter-rater reliability.",
    "Consensus chapter code must follow the elements: 0 if any element is 0, 1 only if all are 1 (checked by script when the consensus is read in)."], 1):
    ws0.cell(i, 1, t).alignment = Alignment(wrap_text=True)
ws0.column_dimensions["A"].width = 130; ws0["A1"].font = Font(bold=True, size=13)
ws = wb.create_sheet("discussion")
cols = list(d.columns); ws.append(cols)
for c in ws[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="3B6EA8"); c.alignment = Alignment(wrap_text=True)
thin = Side(style="thin", color="BBBBBB")
for _, r in d.iterrows():
    ws.append([r[c] for c in cols]); row = ws[ws.max_row]
    for c in row: c.alignment = Alignment(wrap_text=True, vertical="top"); c.border = Border(top=thin, bottom=thin, left=thin, right=thin)
    for e in els:
        a, b = r[f"{e}_researcher"], r[f"{e}_second"]
        if a and b in ("?", ""):
            row[cols.index(f"{e}_second")].fill = PatternFill("solid", fgColor="FFF2CC")   # unsure or not coded: yellow
        elif a and b and a != b:
            for cn in (f"{e}_researcher", f"{e}_second"): row[cols.index(cn)].fill = PatternFill("solid", fgColor="F8CBAD")  # disagreement: red
    if r.chapter_researcher != r.chapter_second:
        for cn in ("chapter_researcher", "chapter_second"): row[cols.index(cn)].fill = PatternFill("solid", fgColor="F8CBAD")
    for cn in ("consensus_elements", "consensus_chapter", "reason_for_decision", "rule_clarification_needed"):
        row[cols.index(cn)].fill = PatternFill("solid", fgColor="E2EFDA")
widths = dict(sc_id=7, chapter_id=9, chapter=7, issue=28, required_key_content=40, story_text=70, note_researcher=45, note_second=45,
              chapter_researcher=10, chapter_second=10, consensus_elements=20, consensus_chapter=12, reason_for_decision=40, rule_clarification_needed=30)
from openpyxl.utils import get_column_letter
for j, c in enumerate(cols, 1): ws.column_dimensions[get_column_letter(j)].width = widths.get(c, 6)
ws.freeze_panes = "G2"
a = pd.read_csv("05_output/tables/07_second_coder_agreement.csv")
ws2 = wb.create_sheet("agreement_before_discussion")
ws2.append(["Copied from 05_output/tables/07_second_coder_agreement.csv (script 07). Check that script 07 was run on the same input files:"])
ws2.append(["created", datetime.datetime.now().isoformat(timespec="seconds")])
for f in FILES: ws2.append(["md5 " + f, md5(f)])
ws2.append(["07 output last modified", datetime.datetime.fromtimestamp(os.path.getmtime("05_output/tables/07_second_coder_agreement.csv")).isoformat(timespec="seconds")])
ws2.append([])
ws2.append(list(a.columns))
for _, r in a.iterrows(): ws2.append([None if pd.isna(x) else x for x in r])
wb.save(OUT)
print(len(d), "rows"); print(d.issue.str.contains("chapter-level").sum(), "chapter-level disagreements")
