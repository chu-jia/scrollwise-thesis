"""ScrollWise - additional report figures.

All numbers are read from the R output tables (05_output/tables), so the figures
show exactly the values produced by the R pipeline. Run after run_all.R:
    python 02_scripts/report_figures.py <project folder> <output folder>
"""
import sys, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

proj = sys.argv[1] if len(sys.argv) > 1 else "."
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(proj, "05_output", "figures")
os.makedirs(out, exist_ok=True)
tab = os.path.join(proj, "05_output", "tables")
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans"})

# ---- 1. forest plot of Hedges' g ------------------------------------------------
fa = pd.read_csv(os.path.join(tab, "04_primary_FA_welch.csv"))
ex = pd.read_csv(os.path.join(tab, "04_exploratory_questionnaires.csv"))
pw = pd.read_csv(os.path.join(tab, "06_power.csv"))
sesoi_d = float(pw.loc[pw.scenario.str.startswith("SESOI 0.4 points with observed"), "d"].iloc[0])
labels = {"FA": "Focused attention (primary)", "PP": "Perceived personalisation", "ENJ": "Perceived enjoyment",
          "INT": "Intention to use again", "TS": "Narrative transportation"}
rows = pd.concat([fa, ex], ignore_index=True)
rows = rows.set_index("variable").loc[["FA", "PP", "ENJ", "INT", "TS"]].reset_index()
fig, ax = plt.subplots(figsize=(6.4, 3.0))
y = list(range(len(rows)))[::-1]
for yi, r in zip(y, rows.itertuples()):
    ax.plot([r.g_ci95_low, r.g_ci95_high], [yi, yi], color="black", lw=1.4)
    ax.plot(r.hedges_g, yi, "s", color="#3b6ea8" if r.variable == "FA" else "#777777", ms=7)
    ax.text(0.98, yi, f"{r.hedges_g:.2f} [{r.g_ci95_low:.2f}, {r.g_ci95_high:.2f}]",
            transform=ax.get_yaxis_transform(), ha="left", va="center", fontsize=8.5)
ax.axvline(0, color="black", lw=0.8)
ax.axvline(sesoi_d, color="#b04040", lw=1, ls="--")
ax.text(sesoi_d, len(rows) - 0.35, f"SESOI for FA\n(0.4 points, g = {sesoi_d:.2f})", color="#b04040",
        fontsize=8, ha="center", va="bottom")
ax.set_yticks(y); ax.set_yticklabels(rows.variable.map(labels))
ax.set_xlabel("Hedges' g (Narrative − Didactic) with 95% CI")
ax.set_xlim(-0.4, 0.8); ax.set_ylim(-0.6, len(rows) + 0.5)
fig.tight_layout(); fig.subplots_adjust(right=0.78)
fig.savefig(os.path.join(out, "fig_forest.pdf")); plt.close(fig)

# ---- 2. equivalence test plot -----------------------------------------------------
to = pd.read_csv(os.path.join(tab, "04_primary_FA_tost.csv")).iloc[0]
w = fa.iloc[0]
fig, ax = plt.subplots(figsize=(6.4, 1.9))
b = float(to.bound)
ax.axvspan(-b, b, color="#dfe9f5", zorder=0)
ax.axvline(-b, color="#3b6ea8", lw=1, ls="--"); ax.axvline(b, color="#3b6ea8", lw=1, ls="--")
ax.axvline(0, color="black", lw=0.8)
ax.plot([w.diff_ci95_low, w.diff_ci95_high], [0.6, 0.6], color="black", lw=1.2)
ax.plot([to.ci90_low, to.ci90_high], [0.3, 0.3], color="black", lw=3.2)
ax.plot(w.mean_diff, 0.6, "o", color="black", ms=5); ax.plot(to.mean_diff, 0.3, "o", color="black", ms=6)
ax.text(w.diff_ci95_high + 0.02, 0.6, f"95% CI [{w.diff_ci95_low:.2f}, {w.diff_ci95_high:.2f}]", va="center", fontsize=8.5)
ax.text(to.ci90_high + 0.02, 0.3, f"90% CI [{to.ci90_low:.2f}, {to.ci90_high:.2f}]", va="center", fontsize=8.5)
ax.text(0, 0.92, f"equivalence bounds ±{b:.1f} points", ha="center", fontsize=8.5, color="#3b6ea8")
ax.set_ylim(0, 1.05); ax.set_yticks([]); ax.set_xlim(-0.7, 1.0)
ax.set_xlabel("Difference in focused attention, Narrative − Didactic (points, 1–5 scale)")
for s in ["left", "right", "top"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_equivalence.pdf")); plt.close(fig)

# ---- 3. element-level key content --------------------------------------------------
el = pd.read_csv(os.path.join(tab, "06_key_content_elements.csv"))
el = el[el["set"] == "analysis_sample"]   # the 292 chapters of the analysis sample (73 per chapter number)
assert len(el) == 17 and (el.n_chapters == 73).all()
names = {(1, "A"): "A trusted source", (1, "B"): "B clear reason", (1, "C"): "C stopping point",
         (1, "D"): "D useful action, then stop", (1, "E"): "E checking keeps worry going",
         (2, "A"): "A filter, silent mode, timer", (2, "B"): "B content keeps mind alert",
         (2, "C"): "C link to sleep", (2, "D"): "D even with a time limit",
         (3, "A"): "A exact time", (3, "B"): "B phone out of reach", (3, "C"): "C replacement activity",
         (3, "D"): "D easier when tired",
         (4, "A"): "A cue triggers automatic opening", (4, "B"): "B off the home screen",
         (4, "C"): "C nonessential alerts off", (4, "D"): "D comparison (calmer accounts / screen time)"}
el = el.sort_values(["chapter", "element"]).reset_index(drop=True)
fig, ax = plt.subplots(figsize=(6.4, 5.2))
ypos, yl, cols, ycur = [], [], [], 0
pal = {1: "#3b6ea8", 2: "#c8873a", 3: "#6b8e6b", 4: "#8a5a9e"}
for ch in [1, 2, 3, 4]:
    for r in el[el.chapter == ch].itertuples():
        ypos.append(ycur); yl.append(f"Ch. {ch}  " + names[(ch, r.element)]); cols.append(pal[ch])
        ax.barh(ycur, 100 * r.stated / r.n_chapters, color=pal[ch], height=0.7)
        ax.text(100 * r.stated / r.n_chapters + 1, ycur, f"{r.stated}/{r.n_chapters}", va="center", fontsize=8)
        ycur -= 1
    ycur -= 0.6
ax.set_yticks(ypos); ax.set_yticklabels(yl, fontsize=8.5)
ax.set_xlim(0, 112); ax.set_xlabel(f"% of the {int(el.n_chapters.iloc[0])} chapters per chapter number")
for s in ["right", "top"]: ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(out, "fig_elements.pdf")); plt.close(fig)
print("Figures written to", out)
