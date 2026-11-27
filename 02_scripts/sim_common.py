"""Shared loading and comparison code for scripts 10 and 11 (similarity of generated chapters)."""
import io, re, zipfile
import numpy as np, pandas as pd


def load():
    z = zipfile.ZipFile("01_raw_data/mobilecoach_analytics_export.zip")
    v = pd.read_csv(io.BytesIO(z.read("variables-table.csv")), sep=";", dtype=str)
    dl = pd.read_csv(io.BytesIO(z.read("dialog-messages-list.csv")), sep=";", dtype=str)
    st = pd.read_excel("04_manual_coding/story_key_content_coding_sheet - manual (v2).xlsx", sheet_name="coding")
    key = pd.read_csv("03_derived_data/story_chapters_key.csv", dtype=str)
    st = st.merge(key[["chapter_id", "mc_id", "study_id"]], on="chapter_id")
    ch = v.set_index("Participant ID")[["$genrePref", "$narrativeRole", "$analogyDomain"]]
    ch.columns = ["genre", "role", "analogy"]
    st = st.join(ch, on="mc_id")
    assert st[["genre", "role", "analogy"]].notna().all().all() and len(st) == 312
    # didactic lessons: the fixed lesson text is the second message after the "Chapter k of 4" header
    lessons = {}
    for pid in v.loc[v["$arm"] == "didactic", "Participant ID"]:
        g = dl[dl["Participant ID"] == pid].copy(); g["o"] = g.Order.astype(int)
        g = g.sort_values("o").reset_index(drop=True); msg = g.Message.fillna("")
        for i in g.index[msg.str.match(r"^Chapter \d of 4")]:
            if i + 2 not in msg.index: continue   # incomplete session
            k = int(re.match(r"^Chapter (\d)", msg[i]).group(1))
            lessons.setdefault(k, set()).add(msg[i + 2])
    assert all(len(s) == 1 for s in lessons.values()) and sorted(lessons) == [1, 2, 3, 4]
    lessons = {k: next(iter(s)) for k, s in lessons.items()}
    return st.reset_index(drop=True), lessons


def clean(t):
    """Remove the protagonist names so that the name choice does not raise similarity."""
    return re.sub(r"\b(Sam|Lily)('s)?\b", " ", str(t))


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, (m - r) * p[i]); adj[i] = min(1, run)
    return adj


def q(a):
    return dict(mean=a.mean(), sd=a.std(ddof=1), p05=np.quantile(a, .05), median=np.median(a),
                p95=np.quantile(a, .95), min=a.min(), max=a.max())


def compare(S, st, n_perm=10000, seed=20261110, label=""):
    """S: (312+4)x(312+4) similarity matrix, rows 312..315 = didactic lessons of chapters 1..4.
    Within each chapter every participant has exactly one story, so shuffling the choice labels
    across the stories of a chapter = shuffling across participants."""
    rng = np.random.default_rng(seed)
    n = len(st); L = {k: n + k - 1 for k in (1, 2, 3, 4)}
    desc, rows = [], []
    for c in (1, 2, 3, 4):
        idx = np.where(st.chapter.values == c)[0]
        assert st.mc_id.values[idx].size == len(set(st.mc_id.values[idx]))
        a, b = np.triu_indices(len(idx), 1)
        w = S[np.ix_(idx, idx)][a, b]
        other = np.where(st.chapter.values != c)[0]
        desc += [dict(model=label, chapter=c, comparison="stories within chapter (pairs)", n=len(w), **q(w)),
                 dict(model=label, chapter=c, comparison="stories vs stories of other chapters (reference)",
                      n=len(idx) * len(other), **q(S[np.ix_(idx, other)].ravel())),
                 dict(model=label, chapter=c, comparison="stories vs didactic lesson of the same chapter",
                      n=len(idx), **q(S[idx, L[c]]))]
        for dim in ("genre", "role", "analogy"):
            lab = st[dim].values[idx]
            def diff(l):
                s = l[a] == l[b]; return w[s].mean() - w[~s].mean(), w[s].mean(), w[~s].mean(), s.sum(), (~s).sum()
            obs, ms, md, ns, nd = diff(lab)
            perm = np.array([diff(rng.permutation(lab))[0] for _ in range(n_perm)])
            p = (np.sum(np.abs(perm) >= abs(obs)) + 1) / (n_perm + 1)
            rows.append(dict(model=label, chapter=c, choice=dim, n_pairs_same=ns, n_pairs_different=nd,
                             mean_same=ms, mean_different=md, difference=obs,
                             difference_in_null_sd=obs / perm.std(ddof=1), perm_p_two_sided=p))
    cr = pd.DataFrame(rows); cr["p_holm_12_tests"] = holm(cr.perm_p_two_sided)
    return pd.DataFrame(desc), cr


def summary(desc, cr, title):
    lines = [title]
    for c in (1, 2, 3, 4):
        d = desc[desc.chapter == c].set_index("comparison")
        w = d.loc["stories within chapter (pairs)"]
        lines.append(f"Chapter {c}: within-chapter pairs mean {w['mean']:.3f} (5-95% {w['p05']:.3f}-{w['p95']:.3f}); "
                     f"other chapters {d.loc['stories vs stories of other chapters (reference)','mean']:.3f}; "
                     f"vs didactic lesson {d.loc['stories vs didactic lesson of the same chapter','mean']:.3f}")
        for _, r in cr[cr.chapter == c].iterrows():
            lines.append(f"   same vs different {r.choice}: {r.mean_same:.3f} vs {r.mean_different:.3f} "
                         f"(diff {r.difference:+.3f}, permutation p = {r.perm_p_two_sided:.4f}, Holm p = {r.p_holm_12_tests:.4f})")
    return "\n".join(lines) + "\n"
