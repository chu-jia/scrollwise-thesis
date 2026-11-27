"""ScrollWise - 12 recognisability of the personalisation: LLM classification (NOT PREREGISTERED).

Exploratory analysis: can a model other than the
generator (GPT-4o mini) tell from a chapter which genre, character arc (role) and analogy domain
the participant chose? PRELIMINARY run with a local open-source model (Qwen2.5 via Ollama on this
computer; no text leaves the computer). 

Step 1 (classification): each of the 312 chapters is classified once, temperature 0, fixed seed.
  The options are given with the descriptions participants saw (film examples left out).
  Results are cached in 05_output/tables/12_llm_classification_raw.csv (re-running continues).
Step 2 (evaluation), per choice dimension:
  - accuracy per chapter and pooled; chance = 1/k; majority-class baseline; Cohen's kappa
  - pooled test: participant-level permutation (each participant's chosen label is kept for all
    four chapters and shuffled across participants, 10000 permutations), because the four
    chapters of a person are not independent; participant-level bootstrap 95% CI
  - participant-level majority vote over the four chapters
  - analysis sample (292 chapters) as sensitivity
Step 3 (validation of the classifier): 40 random chapters are written to a blind sheet
  (no true label, no model label) for human labelling; low accuracy may also reflect the classifier.
Run from the project folder:  python 02_scripts/12_llm_preference_classification.py
Environment: OLLAMA_MODEL (default qwen2.5:7b), OLLAMA_HOST (default http://127.0.0.1:11434)
"""
import os, sys, json, time, urllib.request
import numpy as np, pandas as pd
sys.path.insert(0, "02_scripts")
from sim_common import load

MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
RAW = "05_output/tables/12_llm_classification_raw.csv"
OPT = {
    "genre": {"suspense": "Suspense: full of tension, puzzles and 'what happens next?'",
              "comedy": "Comedy: light, witty and fun tone",
              "sci_fi": "Science fiction: an imaginative, future-oriented world",
              "real_life": "Real-life story: grounded drama, practical, relatable everyday situations"},
    "role": {"problem_solver": "Problem-solver: takes challenges head-on, rebuilding phone habits with courage",
             "explorer": "Explorer: uncovers how attention and feeds work, step by step",
             "evidence_checker": "Evidence-checker: tests small phone changes based on evidence, not hype"},
    "analogy": {"cooking": "Cooking & food: recipes and ingredients, like preparing a meal",
                "sports": "Sports & teamwork: team roles and game plans, like coordinating a team",
                "nature": "Nature & gardens: plant growth and seasons, like a natural ecosystem",
                "machines": "Machines & tech: gears and filters, like parts connecting in a machine",
                "routines": "Daily routines: schedules and habits, like planning a daily timetable"},
}
PROMPT = """The following text is one chapter of a short personalised story about phone habits.
When the story was written, the reader had chosen ONE option in each of three categories.
Decide which option in each category the text most likely reflects. Choose exactly one option per category.

Category "genre" (story style):
{genre}
Category "role" (journey of the main character):
{role}
Category "analogy" (comparisons used to explain the ideas):
{analogy}

Text:
\"\"\"{text}\"\"\"

Answer only with JSON: {{"genre": "<key>", "role": "<key>", "analogy": "<key>"}}"""


def fmt(d): return "\n".join(f"- {k}: {v}" for k, v in d.items())


def ask(text):
    body = dict(model=MODEL, stream=False, format="json",
                options=dict(temperature=0, seed=20261110, num_ctx=4096),
                messages=[{"role": "user", "content": PROMPT.format(text=text, **{k: fmt(v) for k, v in OPT.items()})}])
    req = urllib.request.Request(HOST + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())["message"]["content"]


st, _ = load()
st["participant"] = st.mc_id
# ---- step 1: classify (resumable)
done = pd.read_csv(RAW, dtype=str) if os.path.exists(RAW) else pd.DataFrame(columns=["chapter_id"])
todo = st[~st.chapter_id.isin(done.chapter_id)]
print(f"{MODEL}: {len(done)} chapters already classified, {len(todo)} to do")
for i, r in enumerate(todo.itertuples(), 1):
    t0 = time.time(); raw = ask(r.story_text)
    try: js = json.loads(raw)
    except Exception: js = {}
    row = dict(chapter_id=r.chapter_id, model=MODEL, raw=raw,
               **{f"pred_{k}": (str(js.get(k, "")).strip().lower() if str(js.get(k, "")).strip().lower() in OPT[k] else "INVALID") for k in OPT})
    pd.DataFrame([row]).to_csv(RAW, mode="a", header=not os.path.exists(RAW), index=False)
    print(f"{i}/{len(todo)} {r.chapter_id} {row['pred_genre']} {row['pred_role']} {row['pred_analogy']} ({time.time()-t0:.0f}s)", flush=True)

# ---- step 2: evaluate
pr = pd.read_csv(RAW, dtype=str).drop_duplicates("chapter_id", keep="last")
d = st.merge(pr, on="chapter_id"); assert len(d) == 312
rng = np.random.default_rng(20261110)


def kappa(y, p, labels):
    po = np.mean(y == p); pe = sum(np.mean(y == l) * np.mean(p == l) for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


rows, conf, lines = [], [], [f"PRELIMINARY classification with {MODEL} (local, Ollama), temperature 0. Exploratory, post hoc.", ""]
for sample, dd in [("all 312", d), ("analysis sample", d[d.in_analysis_sample.astype(str).isin(["1", "True", "TRUE", "yes"])])]:
    parts = dd.participant.unique()
    for dim, opts in OPT.items():
        y, p = dd[dim].values, dd[f"pred_{dim}"].values
        for c in (1, 2, 3, 4, "pooled"):
            m = np.ones(len(dd), bool) if c == "pooled" else (dd.chapter.values == c)
            yy, pp = y[m], p[m]
            rows.append(dict(sample=sample, choice=dim, chapter=c, n=m.sum(), accuracy=np.mean(yy == pp),
                             chance=1 / len(opts), majority_baseline=pd.Series(yy).value_counts(normalize=True).iloc[0],
                             kappa=kappa(yy, pp, opts), invalid=np.mean(pp == "INVALID")))
        # participant-level permutation and bootstrap for the pooled accuracy
        lab = dd.groupby("participant")[dim].first()
        obs = np.mean(y == p)
        pidx = dd.participant.map({q: i for i, q in enumerate(lab.index)}).values
        perm = np.array([np.mean(rng.permutation(lab.values)[pidx] == p) for _ in range(10000)])
        rows[-1]["perm_p_one_sided"] = (np.sum(perm >= obs) + 1) / 10001
        rows[-1]["perm_null_mean"] = perm.mean()
        hit = pd.Series(y == p).groupby(dd.participant.values).agg(["sum", "count"])
        bs = [hit.iloc[ix]["sum"].sum() / hit.iloc[ix]["count"].sum() for ix in (rng.integers(0, len(hit), len(hit)) for _ in range(5000))]
        rows[-1]["boot_ci_low"], rows[-1]["boot_ci_high"] = np.quantile(bs, [.025, .975])
        # participant-level majority vote over the four chapters
        vote = dd.groupby("participant")[f"pred_{dim}"].agg(lambda s: s.value_counts().index[0])
        rows[-1]["participant_vote_accuracy"] = np.mean(vote.values == lab.loc[vote.index].values)
        if sample == "all 312":
            conf.append(pd.crosstab(pd.Series(y, name=f"chosen_{dim}"), pd.Series(p, name=f"predicted_{dim}")))
res = pd.DataFrame(rows)
res.to_csv("05_output/tables/12_llm_classification_accuracy.csv", index=False)
with pd.ExcelWriter("05_output/tables/12_llm_classification_confusion.xlsx") as w:
    for dim, cm in zip(OPT, conf): cm.to_excel(w, sheet_name=dim)
for _, r in res[res["sample"] == "all 312"].iterrows():
    s = f"{r.choice:8s} ch {str(r.chapter):6s} acc {r.accuracy:.2f} (chance {r.chance:.2f}, majority {r.majority_baseline:.2f}, kappa {r.kappa:.2f})"
    if r.chapter == "pooled":
        s += f"; participant-level permutation p = {r.perm_p_one_sided:.4f}, 95% CI {r.boot_ci_low:.2f}-{r.boot_ci_high:.2f}; participant vote acc {r.participant_vote_accuracy:.2f}"
    lines.append(s)
txt = "\n".join(lines) + "\n"
open("05_output/tables/12_llm_classification_summary.txt", "w", encoding="utf-8").write(txt); print(txt)

# ---- step 3: blind validation sheet (only created once)
vf = "04_manual_coding/12_classifier_validation_blind.xlsx"
if not os.path.exists(vf):
    s = d.sample(40, random_state=20261110)[["chapter_id", "chapter", "story_text"]].copy()
    for k in OPT: s[f"human_{k}"] = ""
    s.to_excel(vf, index=False)
    print("validation sheet written:", vf)
