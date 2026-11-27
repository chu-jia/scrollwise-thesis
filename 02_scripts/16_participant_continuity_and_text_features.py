"""ScrollWise - 16 exploratory stimulus descriptions (NOT PREREGISTERED).

Primary sample: 292 chapters of the 73 Narrative participants in the analysis sample.

A. Continuity across a participant's four chapters (semantic, cached embeddings of script 11, names removed).
   For every pair of chapters (c1, c2) with c1 != c2 (6 combinations), cosine similarity of
   - the two chapters of the SAME participant, and
   - chapters of DIFFERENT participants (same chapter combination).
   Difference same - different, averaged over the 6 combinations. Permutation test: the participant labels
   are shuffled independently within each chapter (10000 permutations), which breaks the link between a
   participant's chapters but keeps the chapter structure. Also compared with different participants who made
   the SAME three choices (genre, role, analogy) and protagonist, to see whether continuity goes beyond the choices.
B. Basic text features of the stories and the fixed didactic lessons: words, sentences, words per sentence,
   Flesch Reading Ease (syllables counted with a simple vowel-group rule; approximate), and the moving-average
   type-token ratio (MATTR, window 50 words). Descriptive only.
Run from the project folder:  python 02_scripts/16_participant_continuity_and_text_features.py
"""
import re, sys
sys.path.insert(0, "02_scripts")
import numpy as np, pandas as pd
from sim_common import load

T = "05_output/tables/"
rng = np.random.default_rng(20261112)
st_all, lessons = load()
import io, zipfile
_v = pd.read_csv(io.BytesIO(zipfile.ZipFile("01_raw_data/mobilecoach_analytics_export.zip").read("variables-table.csv")), sep=";", dtype=str)
PROT = dict(zip(_v["Participant ID"], _v["$protagonistName"]))
prim = st_all.in_analysis_sample.astype(bool).values
st = st_all[prim].reset_index(drop=True)
assert len(st) == 292 and st.mc_id.nunique() == 73 and (st.groupby("mc_id").chapter.nunique() == 4).all()

# ---- A. continuity -------------------------------------------------------------------------------------
out, lines = [], ["A. Continuity across a participant's chapters (292 chapters, 73 participants; names removed)"]
for model in ["all-MiniLM-L6-v2", "bge-small-en-v1.5"]:
    E = np.load(T + f"11_embeddings_{model}.npy")[:312][prim]
    E = E / np.linalg.norm(E, axis=1, keepdims=True)
    parts = sorted(st.mc_id.unique())
    M = {c: np.stack([E[(st.mc_id == p).values & (st.chapter == c).values][0] for p in parts]) for c in (1, 2, 3, 4)}
    ch1 = st[st.chapter == 1].set_index("mc_id").loc[parts]
    key = np.array([f"{g}|{r}|{a}|{PROT[pid]}" for pid, g, r, a in zip(parts, ch1.genre, ch1.role, ch1.analogy)], dtype=object)
    combos = [(a, b) for a in (1, 2, 3, 4) for b in (1, 2, 3, 4) if a < b]
    n = len(parts); off = ~np.eye(n, dtype=bool); samekey = (key[:, None] == key[None, :]) & off

    def stat(perm=None):
        d_all, s_list, o_list, k_list = [], [], [], []
        for a, b in combos:
            A = M[a] if perm is None else M[a][perm[a]]
            B = M[b] if perm is None else M[b][perm[b]]
            S = A @ B.T
            s, o = np.diag(S).mean(), S[off].mean()
            d_all.append(s - o); s_list.append(s); o_list.append(o); k_list.append(S[samekey].mean() if samekey.any() else np.nan)
        return np.mean(d_all), np.mean(s_list), np.mean(o_list), np.nanmean(k_list)
    obs, s, o, k = stat()
    null = np.array([stat({c: rng.permutation(n) for c in (1, 2, 3, 4)})[0] for _ in range(10000)])
    p = (np.sum(null >= obs) + 1) / (len(null) + 1)
    out.append(dict(model=model, same_participant=s, different_participants=o, different_participants_same_choices=k,
                    difference=obs, perm_p_one_sided=p, n_participant_pairs_same_choices=int(samekey.sum() // 2)))
    lines.append(f"  {model}: same participant {s:.3f}, different participants {o:.3f} (same choices and protagonist: {k:.3f}); "
                 f"difference {obs:+.3f}, permutation p = {p:.4f}")
A = pd.DataFrame(out); A.to_csv(T + "16_participant_continuity.csv", index=False)

# ---- B. text features ------------------------------------------------------------------------------------
def words(t): return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", t)
def sentences(t): return [s for s in re.split(r"(?<=[.!?])\s+", t.replace("\n", " ").strip()) if re.search(r"[A-Za-z]", s)]
def syll(w):
    w = w.lower(); g = re.findall(r"[aeiouy]+", w); n = len(g)
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")): n -= 1
    return max(n, 1)
def mattr(ws, k=50):
    ws = [w.lower() for w in ws]
    if len(ws) <= k: return len(set(ws)) / len(ws)
    return float(np.mean([len(set(ws[i:i + k])) / k for i in range(len(ws) - k + 1)]))
def feats(t):
    ws, ss = words(t), sentences(t)
    return dict(words=len(ws), sentences=len(ss), words_per_sentence=len(ws) / len(ss),
                flesch_reading_ease=206.835 - 1.015 * len(ws) / len(ss) - 84.6 * sum(map(syll, ws)) / len(ws), mattr50=mattr(ws))
F = pd.DataFrame([feats(t) for t in st.story_text]); F["chapter"] = st.chapter.values
rows = []
for c in (1, 2, 3, 4):
    f = F[F.chapter == c].drop(columns="chapter"); lf = feats(lessons[c])
    for v in f.columns:
        rows.append(dict(chapter=c, feature=v, stories_mean=f[v].mean(), stories_sd=f[v].std(ddof=1),
                         stories_min=f[v].min(), stories_max=f[v].max(), didactic_lesson=lf[v]))
B = pd.DataFrame(rows).round(3); B.to_csv(T + "16_text_features.csv", index=False)
lines += ["", "B. Text features (stories: mean, SD; didactic lesson of the same chapter). Flesch is approximate."]
for c in (1, 2, 3, 4):
    b = B[B.chapter == c].set_index("feature")
    lines.append(f"  ch{c}: " + "; ".join(f"{v} {b.loc[v,'stories_mean']:.2f} ({b.loc[v,'stories_sd']:.2f}) vs {b.loc[v,'didactic_lesson']:.2f}"
                                          for v in ["words", "words_per_sentence", "flesch_reading_ease", "mattr50"]))
txt = "POST HOC, exploratory (points 3 and 4 of the e-mail of 10 Nov 2026).\n\n" + "\n".join(lines) + "\n"
open(T + "16_summary.txt", "w", encoding="utf-8").write(txt); print(txt)
