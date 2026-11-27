"""ScrollWise - 11 semantic similarity of the generated chapters (NOT PREREGISTERED).

Exploratory analysis requested by V. Vallesi (e-mail of 9 Nov 2026). Same comparisons as script 10,
with sentence embeddings from open-source models run locally (no text is sent to an external API):
  - sentence-transformers/all-MiniLM-L6-v2 (max 256 tokens)  - BAAI/bge-small-en-v1.5 (max 512 tokens)
Names Sam/Lily removed; cosine similarity of normalised embeddings.
Embeddings of all 312 chapters + 4 didactic lessons are computed once (10 Nov 2026, local run) and cached in
05_output/tables/11_embeddings_<model>.npy (rows = 312 chapters in coding-sheet order, then lessons 1-4).
If the cache exists the model is not loaded again (the embeddings do not depend on the sample).
PRIMARY sample (from 12 Nov 2026): 292 chapters of the 73 Narrative participants in the analysis sample;
all 312 reported for comparison. Permutation tests as in script 10, Holm over the 12 tests per model and sample.
Run from the project folder:  python 02_scripts/11_semantic_similarity.py
"""
import os, sys; sys.path.insert(0, "02_scripts")
import numpy as np, pandas as pd
from sim_common import load, clean, compare, summary

MODELS = ["sentence-transformers/all-MiniLM-L6-v2", "BAAI/bge-small-en-v1.5"]
st_all, lessons = load()
texts = [clean(t) for t in st_all.story_text] + [clean(lessons[k]) for k in (1, 2, 3, 4)]
prim = st_all.in_analysis_sample.astype(bool).values
D, C, txt = [], [], []
for m in MODELS:
    short = m.split("/")[-1]; cache = f"05_output/tables/11_embeddings_{short}.npy"
    if os.path.exists(cache):
        E = np.load(cache)
    else:
        from sentence_transformers import SentenceTransformer
        E = SentenceTransformer(m, device="cpu").encode(texts, batch_size=16, normalize_embeddings=True)
        np.save(cache, E)
    assert E.shape[0] == len(texts) == 316
    E = E / np.linalg.norm(E, axis=1, keepdims=True)
    for label, keep in [("analysis sample (292)", prim), ("all 312", np.ones(312, bool))]:
        rows = np.r_[np.where(keep)[0], 312, 313, 314, 315]
        Es = E[rows]; st = st_all[keep].reset_index(drop=True)
        d, c = compare(Es @ Es.T, st, label=short)
        d.insert(0, "sample", label); c.insert(0, "sample", label); D.append(d); C.append(c)
        txt.append(summary(d, c, f"SEMANTIC similarity, {m}, {label}, n = {len(st)} chapters"))
pd.concat(D).to_csv("05_output/tables/11_semantic_similarity_descriptives.csv", index=False)
pd.concat(C).to_csv("05_output/tables/11_semantic_similarity_by_choice.csv", index=False)
out = ("Post hoc, requested by V. Vallesi on 9 Nov 2026. Names Sam/Lily removed. Embeddings computed locally on 10 Nov 2026 "
       "(python 3.11.5, sentence-transformers 6.2.0, torch 2.15.0+cpu; cached).\n\n" + "\n".join(txt))
open("05_output/tables/11_semantic_similarity_summary.txt", "w", encoding="utf-8").write(out); print(out)
