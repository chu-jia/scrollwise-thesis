"""Lexical similarity (TF-IDF, cosine) of the story chapters, post hoc.
Run from the project folder: python 02_scripts/10_lexical_similarity.py
"""
import sys; sys.path.insert(0, "02_scripts")
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sim_common import load, clean, compare, summary

st_all, lessons = load()
D, C, txt = [], [], []
for label, st in [("analysis sample (292)", st_all[st_all.in_analysis_sample.astype(bool)].reset_index(drop=True)),
                  ("all 312", st_all)]:
    corpus = [clean(t) for t in st.story_text] + [clean(lessons[k]) for k in (1, 2, 3, 4)]
    S = cosine_similarity(TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=1).fit_transform(corpus))
    d, c = compare(S, st, label="tfidf")
    d.insert(0, "sample", label); c.insert(0, "sample", label); D.append(d); C.append(c)
    txt.append(summary(d, c, f"LEXICAL similarity (TF-IDF cosine, names removed), {label}, n = {len(st)} chapters"))
assert len(D[0]) and set(D[0].n[D[0].comparison == "stories vs didactic lesson of the same chapter"]) == {73}
pd.concat(D).to_csv("05_output/tables/10_lexical_similarity_descriptives.csv", index=False)
pd.concat(C).to_csv("05_output/tables/10_lexical_similarity_by_choice.csv", index=False)
out = "Post hoc, requested by V. Vallesi on 9 Nov 2026.\n\n" + "\n".join(txt)
open("05_output/tables/10_lexical_similarity_summary.txt", "w", encoding="utf-8").write(out); print(out)
