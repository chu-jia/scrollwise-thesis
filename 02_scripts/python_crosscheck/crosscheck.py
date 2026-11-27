"""
ScrollWise - independent cross-check of the R pipeline in Python.

Written separately from the R scripts and following the same preregistered
rules. It reproduces the matching, scoring and the main statistics so that the
numbers from R can be compared with an independent implementation.
It also creates the two manual coding sheets (the R script 03 does not
overwrite them if they exist).

Run from the project folder:  python 02_scripts/python_crosscheck/crosscheck.py
Needs: pandas, numpy, scipy, openpyxl
"""
import os, re, sys, zipfile, io
import numpy as np, pandas as pd
from scipy import stats, optimize

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
RAW = os.path.join(ROOT, "01_raw_data"); DER = os.path.join(ROOT, "03_derived_data")
COD = os.path.join(ROOT, "04_manual_coding"); OUT = os.path.join(ROOT, "05_output", "python_crosscheck")
for d in (DER, COD, OUT): os.makedirs(d, exist_ok=True)
log = []
def note(*a):
    s = "".join(str(x) for x in a); print(s); log.append(s)

# ---------------- Part 1 ----------------
p1 = pd.read_csv(os.path.join(RAW, "limesurvey_part1_197999_responses.csv"), dtype=str, encoding="utf-8-sig")
p1.columns = ["p1_id", "p1_submit", "p1_lastpage", "lang", "seed", "p1_start", "p1_last", "quota", "INFO",
              "CONSENTTXT", "CONSENT", "PID", "AGE", "GENDER", "PHONE"] + [f"ATI{i}" for i in range(1, 10)] + \
             ["START", "p1_total_s"] + list(p1.columns[26:])
p1["pid"] = p1.PID.fillna("").str.strip().str.lower(); p1["p1_id"] = p1.p1_id.astype(int)
p1["is_test"] = p1.p1_start.notna() & (p1.p1_start < "2026-11-03")
note("P1 records ", len(p1), "; tests ", p1.is_test.sum(), " ", p1.p1_id[p1.is_test].tolist())
c1 = p1[~p1.is_test & p1.p1_submit.notna()].copy()
c1["consent"] = c1.CONSENT == "Yes, I agree to take part"
c1["elig"] = c1.PHONE.isin(["iPhone (iOS)", "Android"])
note("P1 submitted ", len(c1), "; consent no ", (~c1.consent).sum(), "; consent but ineligible phone ", (c1.consent & ~c1.elig).sum())
ok1 = c1[c1.consent & c1.elig & (c1.pid != "")].sort_values(["pid", "p1_submit", "p1_id"])
note("P1 duplicate complete submissions dropped ", ok1.pid.duplicated().sum(), " (IDs ", ok1.pid[ok1.pid.duplicated()].nunique(), ")")
ok1 = ok1[~ok1.pid.duplicated()]
note("P1 unique eligible consenting complete ", len(ok1))

# ---------------- Part 2 ----------------
p2 = pd.read_csv(os.path.join(RAW, "limesurvey_part2_538823_responses.csv"), dtype=str, encoding="utf-8-sig")
p2.columns = ["p2_id", "p2_submit", "p2_lastpage", "lang", "seed", "p2_start", "p2_last", "quota", "PID2", "CODE",
              "FA1", "FA2", "FA3", "FAMEAN", "PP1", "PP2", "PP3", "TS1", "TS2", "TS3", "TS4", "MANIP",
              "ENJ1", "ENJ2", "ENJ3", "INT1", "INT2", "INT3", "COMMENT", "p2_total_s"] + list(p2.columns[30:])
p2["pid"] = p2.PID2.fillna("").str.strip().str.lower(); p2["code"] = p2.CODE.fillna("").str.strip(); p2["p2_id"] = p2.p2_id.astype(int)
ok2 = p2[p2.p2_submit.notna() & (p2.pid != "")].sort_values(["pid", "p2_submit", "p2_id"])
note("P2 records ", len(p2), "; submitted unique ", (~ok2.pid.duplicated()).sum())
ok2 = ok2[~ok2.pid.duplicated()]

# ---------------- MobileCoach ----------------
z = zipfile.ZipFile(os.path.join(RAW, "mobilecoach_analytics_export.zip"))
rd = lambda n: pd.read_csv(io.BytesIO(z.read(n)), sep=";", dtype=str)
v = rd("variables-table.csv")
app = pd.DataFrame({
    "mc_id": v["Participant ID"], "condition": v["$arm"], "code": v["$completionCode"].fillna("").str.strip(),
    "completed": v["$interventionCompleted"] == "true",
    "start_ms": v["$sessionStartTs"].astype(float), "end_ms": v["$chatEndTs"].astype(float),
    "q1": v["$lockMC02"].astype(int), "q2": v["$lockMC03"].astype(int), "q3": v["$lockMC06"].astype(int), "q4": v["$lockMC08"].astype(int),
    "chat_entered": v["$optContinue"].astype(int), "chat_turns_auto": v["$optTurns"].astype(int),
    "protagonist": v["$protagonistName"], "genre": v["$genrePref"], "role": v["$narrativeRole"], "analogy": v["$analogyDomain"]})
for i in range(1, 11): app[f"chat_{i}"] = v[f"$optQuestion{i}"]
app.loc[app.code == "0", "code"] = ""
app["app_min"] = np.where(app.completed, (app.end_ms - app.start_ms) / 60000, np.nan)
note("App sessions ", len(app), " ", app.condition.value_counts().to_dict(), "; completed ", app.completed.sum(),
     "; duplicate codes ", app.code[app.code != ""].duplicated().sum())

# ---------------- Matching ----------------
m = ok2.merge(ok1, on="pid", how="left", suffixes=("", "_p1"))
m["has_p1"] = m.p1_id.notna(); m["code_ok"] = m.code.isin(set(app.code[app.code != ""]))
note("P2 submitted without P1: ", (~m.has_p1).sum(), "; P2 code not matching app: ", (~m.code_ok).sum(),
     " ", m.loc[~m.code_ok, ["pid", "code"]].values.tolist())
a = m[m.has_p1 & m.code_ok].merge(app, on="code").sort_values("start_ms").reset_index(drop=True)
note("ANALYSIS SAMPLE ", len(a), " ", a.condition.value_counts().to_dict())
a["pilot"] = a.start_ms < pd.Timestamp("2026-11-03 15:00", tz="UTC").value / 1e6
note("  pilot ", a.pilot.sum(), " ", a[a.pilot].condition.value_counts().to_dict())
p2s_ms = pd.to_datetime(a.p2_start).dt.tz_localize("UTC").map(lambda t: t.value / 1e6)
a["p2_gap_min"] = (p2s_ms - a.end_ms) / 60000
a["p2_after_app"] = a.p2_gap_min >= 0
note("Part 2 started after app end (LimeSurvey times read as UTC): ", a.p2_after_app.sum(), " of ", len(a), "; gap minutes: ", a.p2_gap_min.describe().round(1).to_dict())
a["study_id"] = [f"SW{i+1:03d}" for i in range(len(a))]

prol = pd.read_csv(os.path.join(RAW, "prolific_demographic_export.csv"), dtype=str)
prol["pid"] = prol["Participant id"].str.strip().str.lower()
cp = prol[prol.Status.isin(["APPROVED", "REJECTED", "AWAITING REVIEW"])].copy()
def reason(i):
    if i in set(a.pid): return "included"
    if i not in set(p1.pid) and i not in set(p2.pid): return "no Part 1 or Part 2 record"
    if i not in set(ok1.pid): return "Part 1 not submitted"
    if i not in set(ok2.pid): return "Part 2 missing or not submitted"
    return "completion code does not match an app record"
cp["reason"] = cp.pid.map(reason)
note("Prolific completed submissions ", len(cp), ": ", cp.reason.value_counts().to_dict())
na = app[~app.mc_id.isin(a.mc_id)]
note("Randomised but not analysed ", len(na), " ", na.condition.value_counts().to_dict())

# ---------------- Scoring ----------------
FA = {"Strongly disagree": 1, "Disagree": 2, "Neither agree nor disagree": 3, "Agree": 4, "Strongly agree": 5}
S7 = {"Strongly disagree": 1, "Disagree": 2, "Somewhat disagree": 3, "Neither agree nor disagree": 4,
      "Somewhat agree": 5, "Agree": 6, "Strongly agree": 7}
TS = {"1 – Not at all": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7 – Very much": 7}
ATI = {"Completely disagree": 1, "Largely disagree": 2, "Slightly disagree": 3, "Slightly agree": 4,
       "Largely agree": 5, "Completely agree": 6}
items = {"FA": (["FA1", "FA2", "FA3"], FA), "PP": (["PP1", "PP2", "PP3"], S7), "TS": (["TS1", "TS2", "TS3", "TS4"], TS),
         "ENJ": (["ENJ1", "ENJ2", "ENJ3"], S7), "INT": (["INT1", "INT2", "INT3"], S7), "ATI": ([f"ATI{i}" for i in range(1, 10)], ATI)}
for s, (its, sc) in items.items():
    for it in its:
        a[it] = a[it].map(sc); assert a[it].notna().all(), it
for it in ["ATI3", "ATI6", "ATI8"]: a[it + "_r"] = 7 - a[it]
ati = ["ATI1", "ATI2", "ATI3_r", "ATI4", "ATI5", "ATI6_r", "ATI7", "ATI8_r", "ATI9"]
for s, (its, _) in items.items(): a[s] = a[ati if s == "ATI" else its].mean(axis=1)

def omega(df):
    R = np.corrcoef(df.values.T); p = R.shape[0]
    def f(par):
        l = par[:p]; u = np.exp(par[p:]); S = np.outer(l, l) + np.diag(u)
        return np.log(np.linalg.det(S)) + np.trace(R @ np.linalg.inv(S)) - np.log(np.linalg.det(R)) - p
    r = optimize.minimize(f, np.r_[np.full(p, .7), np.log(np.full(p, .5))], method="L-BFGS-B")
    l = np.abs(r.x[:p]); u = 1 - l ** 2
    k = df.shape[1]; alpha = k / (k - 1) * (1 - df.var().sum() / df.sum(axis=1).var())
    return l.sum() ** 2 / (l.sum() ** 2 + u.sum()), alpha
rel = []
for s, (its, _) in items.items():
    o, al = omega(a[ati if s == "ATI" else its]); rel.append((s, round(o, 3), round(al, 3)))
note("Reliability (omega, alpha): ", rel)

# ---------------- Statistics ----------------
def hedges(x, y):
    n1, n2 = len(x), len(y); df = n1 + n2 - 2
    sp = np.sqrt(((n1 - 1) * x.var(ddof=1) + (n2 - 1) * y.var(ddof=1)) / df)
    d = (x.mean() - y.mean()) / sp; J = 1 - 3 / (4 * df - 1); k = np.sqrt(1 / n1 + 1 / n2); t = d / k
    lo = optimize.brentq(lambda nc: stats.nct.cdf(t, df, nc) - .975, t - 20, t + 20)
    hi = optimize.brentq(lambda nc: stats.nct.cdf(t, df, nc) - .025, t - 20, t + 20)
    return d * J, lo * k * J, hi * k * J
def welch_ci(x, y, conf):
    vx, vy = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y); se = np.sqrt(vx + vy)
    df = (vx + vy) ** 2 / (vx ** 2 / (len(x) - 1) + vy ** 2 / (len(y) - 1)); diff = x.mean() - y.mean()
    q = stats.t.ppf(1 - (1 - conf) / 2, df); return diff, se, df, diff - q * se, diff + q * se
rows = []
for s in ["FA", "PP", "ENJ", "INT", "TS"]:
    x = a.loc[a.condition == "narrative", s]; y = a.loc[a.condition == "didactic", s]
    t = stats.ttest_ind(x, y, equal_var=False); diff, se, df, lo, hi = welch_ci(x, y, .95)
    g = hedges(x, y); mw = stats.mannwhitneyu(x, y, alternative="two-sided", method="asymptotic", use_continuity=True)
    rows.append(dict(outcome=s, n_n=len(x), M_n=x.mean(), SD_n=x.std(), n_d=len(y), M_d=y.mean(), SD_d=y.std(),
                     diff=diff, ci_lo=lo, ci_hi=hi, t=t.statistic, df=df, p=t.pvalue,
                     g=g[0], g_lo=g[1], g_hi=g[2], W=mw.statistic, p_mwu=mw.pvalue))
res = pd.DataFrame(rows); res.to_csv(os.path.join(OUT, "crosscheck_group_comparisons.csv"), index=False)
note(res.round(3).to_string())
x = a.loc[a.condition == "narrative", "FA"]; y = a.loc[a.condition == "didactic", "FA"]
diff, se, df, lo90, hi90 = welch_ci(x, y, .90)
pl = stats.t.sf((diff + .4) / se, df); pu = stats.t.cdf((diff - .4) / se, df)
note(f"TOST FA: 90% CI [{lo90:.3f}, {hi90:.3f}], p_lower={pl:.4g}, p_upper={pu:.4g}, equivalent={(pl < .05) and (pu < .05)}")

tab = pd.crosstab(a.condition, a.chat_entered); chi = stats.chi2_contingency(tab, correction=False)
note("Chat entered:\n", tab.to_string(), f"\nchi2={chi[0]:.3f}, df={chi[2]}, p={chi[1]:.4f}, min expected={chi[3].min():.2f}")
xt = a.loc[a.condition == "narrative", "chat_turns_auto"]; yt = a.loc[a.condition == "didactic", "chat_turns_auto"]
mw = stats.mannwhitneyu(xt, yt, alternative="two-sided", method="asymptotic", use_continuity=True)
note(f"Chat turns (automatic count, PROVISIONAL): narrative sum {xt.sum()}, didactic sum {yt.sum()}, W={mw.statistic}, p={mw.pvalue:.4f}")

# Descriptives
a["manip"] = a.MANIP.map({"I mostly followed a personalised story about a character based on my choices.": "story",
                          "I mostly received general coaching lessons, without a personalised story character.": "lessons",
                          "Not sure.": "not sure"})
note("Manipulation check:\n", pd.crosstab(a.manip, a.condition).to_string())
note("Comprehension % correct:\n", (a.groupby("condition")[["q1", "q2", "q3", "q4"]].mean() * 100).round(1).to_string())
a["age"] = a.AGE.astype(float)
note("Age: ", a.age.describe().round(1).to_dict())
note("Gender: ", a.GENDER.value_counts().to_dict(), "; phone: ", a.PHONE.value_counts().to_dict())
note("ATI mean by condition: ", a.groupby("condition").ATI.agg(["mean", "std"]).round(2).to_dict())
note("App minutes by condition: ", a.groupby("condition").app_min.describe().round(1).to_string())
a["p1_min"] = a.p1_total_s.astype(float) / 60; a["p2_min"] = a.p2_total_s.astype(float) / 60
note("P1/P2 minutes median: ", a.p1_min.median().round(1), " / ", a.p2_min.median().round(1))
nar = a[a.condition == "narrative"]
for c in ["protagonist", "genre", "role", "analogy"]: note("Story choice ", c, ": ", nar[c].value_counts().to_dict())

# ---------------- Coding sheets ----------------
chat_xlsx = os.path.join(COD, "chat_turns_coding_sheet.xlsx")
if not os.path.exists(chat_xlsx):
    e = pd.concat([pd.DataFrame({"study_id": a.study_id, "entry_no": i, "entry_text": a[f"chat_{i}"]}) for i in range(1, 11)])
    e = e[e.entry_text.notna() & (e.entry_text != "0")].sample(frac=1, random_state=20261105).reset_index(drop=True)
    e["entry_id"] = [f"E{i+1:03d}" for i in range(len(e))]
    sheet = pd.DataFrame({"entry_id": e.entry_id, "entry_text": e.entry_text, "valid_turn": None, "unclear": None, "note": None})
    rules = pd.DataFrame({"coding_rules": [
        "Code every row: valid_turn = 1 or 0.",
        "Valid turn (1): a question or comment about the session content or the app.",
        "Not valid (0): only an acknowledgement (e.g. 'ok', 'thanks'), single characters, random strings or empty input.",
        "If unsure, set unclear = 1 and discuss the case with a second researcher until consensus; then enter the final code in valid_turn.",
        "Do not look up the condition of a participant while coding.",
        "Source: ScrollWise preregistration, section 'Data exclusion and data handling'."]})
    with pd.ExcelWriter(chat_xlsx) as w:
        sheet.to_excel(w, sheet_name="coding", index=False); rules.to_excel(w, sheet_name="rules", index=False)
    e[["entry_id", "study_id", "entry_no"]].to_csv(os.path.join(DER, "chat_entries_key.csv"), index=False)
    note("Created chat coding sheet with ", len(sheet), " entries")
story_xlsx = os.path.join(COD, "story_key_content_coding_sheet.xlsx")
if not os.path.exists(story_xlsx):
    l = rd("llm-call-logs-list.csv")
    l = l[l.Prompt.str.startswith("Write ONE short story chapter") & (l.Timestamp.astype(float) >= pd.Timestamp("2026-11-03", tz="UTC").value / 1e6)].copy()
    l["chapter"] = l.Prompt.str.extract(r"CHAPTER Chapter (\d) of 4")[0].astype(int)
    l["key"] = l.Prompt.str.extract(r"REQUIRED KEY CONTENT \([^)]*\): (.*?) RULES", flags=re.S)[0]
    l["study_id"] = l["Participant ID"].map(dict(zip(a.mc_id, a.study_id)))
    l = l.sort_values(["chapter", "Timestamp"]).reset_index(drop=True)
    l["chapter_id"] = [f"C{i+1:03d}" for i in range(len(l))]
    sheet = pd.DataFrame({"chapter_id": l.chapter_id, "chapter": l.chapter, "in_analysis_sample": l.study_id.notna(),
                          "required_key_content": l.key, "story_text": l.Result,
                          "words": l.Result.str.split().str.len(), "key_content_stated": None, "note": None})
    rules = pd.DataFrame({"coding_rules": [
        "For each generated chapter, decide whether the REQUIRED KEY CONTENT is stated clearly in plain words (1) or not / only implied (0).",
        "All parts of the required key content must be stated for a 1. Use 'note' to record which part is missing.",
        "Unclear cases: discuss with a second researcher and record the decision in 'note'.",
        "Source: ScrollWise preregistration, section 'Other variables (descriptive)'."]})
    with pd.ExcelWriter(story_xlsx) as w:
        sheet.to_excel(w, sheet_name="coding", index=False); rules.to_excel(w, sheet_name="rules", index=False)
    l[["chapter_id", "Participant ID", "study_id"]].rename(columns={"Participant ID": "mc_id"}).to_csv(
        os.path.join(DER, "story_chapters_key.csv"), index=False)
    note("Created story coding sheet with ", len(sheet), " chapters; words: ", sheet.words.describe().round(0).to_dict())

open(os.path.join(OUT, "crosscheck_log.txt"), "w", encoding="utf-8").write("\n".join(log))
