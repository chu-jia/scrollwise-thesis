"""ScrollWise - 22 participant-level figures of the thesis.

fig_fa.pdf            focused attention by condition (Chapter 5)
fig_secondary.pdf     personalisation, enjoyment, intention to use, transportation by condition (Appendix D)
fig_comprehension.pdf share of correct answers per question by condition (not shown in the thesis)
fig_reading.pdf       tokens per minute over the four texts by condition (Chapter 5)
Boxes show median and quartiles, whiskers 1.5 IQR, white diamonds the mean, dots the participants.
The progression rate is computed with the same rule as scripts 06 and 18 (tokens of the four texts divided
by the time between the server time stamp at which each text was sent and the click on "Continue").
Usage: python 02_scripts/22_participant_figures.py <project folder>
Uses 03_derived_data/study_id_mc_id_map.csv (created by script 18).
"""
import sys, os, io, re, zipfile
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = sys.argv[1] if len(sys.argv) > 1 else "."
out = os.path.join(root, "05_output", "figures"); os.makedirs(out, exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans"})
COND = ["narrative", "didactic"]; LAB = ["Narrative", "Didactic"]
FILL = {"narrative": "#b9cbe2", "didactic": "#f1d6b8"}
BAR = {"narrative": "#3b6ea8", "didactic": "#c8873a"}

d = pd.read_csv(os.path.join(root, "03_derived_data", "scrollwise_analysis_data.csv"))
assert len(d) == 147
rng = np.random.default_rng(20261124)   # jitter of the dots only


def boxes(ax, col, ylabel=None, ylim=None):
    data = [d.loc[d.condition == c, col].dropna().values for c in COND]
    bp = ax.boxplot(data, widths=0.5, patch_artist=True, showfliers=False,
                    medianprops=dict(color="#e07b00", linewidth=1.5))
    for patch, c in zip(bp["boxes"], COND):
        patch.set_facecolor(FILL[c]); patch.set_edgecolor("#555555")
    for i, v in enumerate(data, start=1):
        ax.scatter(i + rng.uniform(-0.15, 0.15, len(v)), v, s=6, color="#333333", alpha=0.6, zorder=3)
        ax.scatter(i, v.mean(), marker="D", s=30, color="white", edgecolor="black", zorder=4)
    ax.set_xticks([1, 2]); ax.set_xticklabels(LAB)
    if ylabel: ax.set_ylabel(ylabel)
    if ylim: ax.set_ylim(*ylim)
    for s in ["right", "top"]: ax.spines[s].set_visible(False)


# ---- fig_fa ------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(4.2, 3.8))
boxes(ax, "FA", "Score (1-5)", (0.8, 5.2)); ax.set_title("Focused attention (UES-SF FA)")
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_fa.pdf")); plt.close(fig)

# ---- fig_secondary -----------------------------------------------------------------------
fig, axs = plt.subplots(1, 4, figsize=(9, 3.2), sharey=True)
for ax, (col, title) in zip(axs, [("PP", "Personalisation"), ("ENJ", "Enjoyment"),
                                  ("INT", "Intention to use"), ("TS", "Transportation")]):
    boxes(ax, col, None, (0.8, 7.2)); ax.set_title(title)
axs[0].set_ylabel("Score (1-7)")
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_secondary.pdf")); plt.close(fig)

# ---- fig_comprehension -------------------------------------------------------------------
Q = ["Q1 intentional\ncheck", "Q2 evening\nscrolling", "Q3 clear\nsmall step", "Q4 cues"]
fig, ax = plt.subplots(figsize=(6, 3.2))
x = np.arange(4)
for j, c in enumerate(COND):
    pc = [100 * d.loc[d.condition == c, f"comp_q{i}_correct"].mean() for i in range(1, 5)]
    ax.bar(x + (j - 0.5) * 0.38, pc, width=0.38, color=BAR[c], label=LAB[j])
ax.set_xticks(x); ax.set_xticklabels(Q); ax.set_ylim(0, 100); ax.set_ylabel("% correct")
ax.legend(frameon=False, loc="upper left")
for s in ["right", "top"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_comprehension.pdf")); plt.close(fig)

# ---- fig_reading: progression rate (same rule as scripts 06 and 18) ----------------------
z = zipfile.ZipFile(os.path.join(root, "01_raw_data", "mobilecoach_analytics_export.zip"))
dlg = pd.read_csv(io.BytesIO(z.read("dialog-messages-list.csv")), sep=";", dtype=str, keep_default_na=False)
k = pd.read_csv(os.path.join(root, "03_derived_data", "study_id_mc_id_map.csv"), dtype=str)
a = d.merge(k, on="study_id")
assert len(a) == 147
dlg = dlg[dlg["Participant ID"].isin(a.mc_id)].copy(); dlg["Order"] = dlg["Order"].astype(int)
rows = []
for pid, g in dlg.groupby("Participant ID"):
    g = g.sort_values("Order").reset_index(drop=True)
    heads = [i for i, m in enumerate(g.Message) if re.match(r"^Chapter [0-9] of 4", m)]
    assert len(heads) == 4
    idx = [h + 2 for h in heads]
    sec = sum((float(g.loc[i, "Answer Received Timestamp"]) - float(g.loc[i, "Sent Timestamp"])) / 1000 for i in idx)
    words = sum(len(g.loc[i, "Message"].split()) for i in idx)
    rows.append((pid, words / (sec / 60)))
d = a.merge(pd.DataFrame(rows, columns=["mc_id", "rate"]), on="mc_id")
assert len(d) == 147
fig, ax = plt.subplots(figsize=(3.2, 2.9))
boxes(ax, "rate", "Tokens / minute"); ax.set_title("Tokens per minute (4 texts)", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_reading.pdf")); plt.close(fig)
print("written: fig_fa, fig_secondary, fig_comprehension, fig_reading in 05_output/figures")
for c in COND:
    print(c, "median tokens/min", round(d.loc[d.condition == c, "rate"].median(), 1))
