# ScrollWise — analysis code and outputs

Analysis code and result outputs for my Master's thesis (Chu Jia, Department of
Computational Linguistics, University of Zurich; supervised by Prof. Dr. Tobias
Kowatsch and Dr. Vanessa Vallesi). The study is a single-session randomised
comparison of personalised narrative and didactic chatbot coaching. The analysis
sample is 147 participants (73 Narrative, 74 Didactic); the main text sample is
the 292 generated story chapters.

## Contents

- `02_scripts/` — the R pipeline (`run_all.R`, scripts 01–08) and the Python
  scripts for the text analyses and the later checks (09–22 and
  `report_figures.py`), plus a separate Python cross-check
  (`python_crosscheck/`).
- `05_output/` — the tables and figures the scripts produce: primary and
  exploratory outcomes, comprehension, reliability, manipulation check, the post
  hoc analyses, similarity, classification and mediation, together with the saved
  embeddings and classifier predictions and the R session information
  (`08_sessionInfo.txt`).
- `00_docs/` — `F_genai.tex` (the generative-AI declaration, Appendix F of the
  thesis).
- `LICENSE`, `requirements.txt`.

## Environment

- **R 4.4.1** (base R plus `readxl`, `writexl`, and `lme4` for the mixed models of
  scripts 07 and 08), Windows 11 (`05_output/tables/08_sessionInfo.txt`). Entry point:
  `source("02_scripts/run_all.R")`, which runs scripts 01–08.
- **Python 3.11.5** — see `requirements.txt` (sentence-transformers 6.2.0,
  torch 2.15.0, CPU).
- Figures (`22_participant_figures.py`, `report_figures.py`): Anaconda Python with
  matplotlib 3.8.0 on the same Windows 11 machine.
- **Ollama** `qwen2.5:7b` (quantisation Q4_K_M) for the classifier; embedding
  models all-MiniLM-L6-v2 (max 256 tokens) and bge-small-en-v1.5 (max 512 tokens).
- Seeds: 20261105, 20261106 and 20261107 (R scripts), 20261110 (permutation tests and classifier), 20261112 (script 16), 20261120 (mediation bootstrap, 5000 resamples).

The Python text analyses run after the R pipeline. All scripts read the private
data folders (`01_raw_data/`, `03_derived_data/`, `04_manual_coding/`), which are
not part of this repository (see Data availability), so they cannot be run from
this repository alone. The outputs in `05_output/` are provided for inspection.
With the private folders in place, the order is:

```bash
python 02_scripts/09_make_discussion_sheet.py
python 02_scripts/13_make_final_coding.py
python 02_scripts/10_lexical_similarity.py
python 02_scripts/11_semantic_similarity.py
python 02_scripts/12b_llm_preference_classification_v2.py
python 02_scripts/15_make_summary_workbook.py
python 02_scripts/16_participant_continuity_and_text_features.py
python 02_scripts/17_classifier_human_validation.py
python 02_scripts/18_progression_sensitivity_mediation.py .
python 02_scripts/19_wording_overlap.py
python 02_scripts/20_coach_name_check.py .
python 02_scripts/21_pilot_and_straightlining.py
python 02_scripts/22_participant_figures.py .
python 02_scripts/report_figures.py .
```

Scripts 20 and 21 write the numbers on the coach name, the pilot participants and
the uniformly lowest answers (`05_output/tables/20_*`, `21_*`). Script 22 and
`report_figures.py` draw the figures in `05_output/figures/`. Script 18 writes `05_output/tables/18_progression_sensitivity_mediation.csv` and
`.txt` (post hoc analyses 13 to 15). It uses `03_derived_data/study_id_mc_id_map.csv`,
a study ID to app ID table without Prolific IDs, which it creates once from the
identifiable key, so it still runs after that key has been deleted.

Scripts 09 and 13 build the coding workbooks that some later scripts depend on, so
run them in order. Scripts 06 and 08 read the final consensus coding that script 13
writes, and script 13 needs the discussion sheet returned by the second coder, so the
coding files were produced in this order: R scripts 01–07, script 09, discussion with
the second coder, script 13, then R scripts 06–08 and the Python scripts. Script 14
(R) lists the Narrative sessions that are not in the analysis sample, is run
separately with `source("02_scripts/14_unmatched_narrative_sessions.R")` and must run
before script 15. Script 12 is the initial classifier and sampling step; the
revised classification is 12b.

## Data availability

The raw exports, the Prolific↔study-ID key, the matched data and the manual-coding
workbooks are not included here, because they contain Prolific IDs, demographic
data and participant-written text. After the link between Prolific IDs and study
IDs has been deleted and the free-text entries have been checked for identifying
information, the anonymised analysis data will be stored on a University of Zurich
server. Whether these data can be shared publicly, for example on OSF, depends on
the consent form, the ethics approval and the remaining risk of re-identification,
and will be checked before any data are shared (thesis, Appendix E.3). The
preregistration (https://osf.io/4va2k) and the project (https://osf.io/zagqb) are
on OSF, embargoed until 31 December 2027.

Three outputs of the scripts are also not included, because they contain app codes,
story texts or the second coder's written comments:
`07_second_coder_comparison_for_discussion.csv` (script 07),
`14_unmatched_narrative_sessions.csv` (script 14) and the sheets "1 Sample" and
"4 Coding changes" of `ScrollWise_stimulus_checks_summary_2026-11-12.xlsx`
(script 15). Their summaries are reported in the thesis. In script 15 the five app
codes are replaced by placeholders. The further outputs of script 12b
(`12b_controls.csv`, `12b_llm_classification_summary.txt`,
`12b_llm_classification_confusion.xlsx`) and of the initial classifier (script 12)
are not included either. The accuracies and confusion matrices of 12b are in
`12b_llm_classification_accuracy.csv` and in sheets 7–9 of the stimulus-checks workbook.

The story texts are not included. `12b_llm_classification_raw_schema.csv` contains
the classifier's raw answers, which include short cue phrases (a few words each)
that the model gave from the chapters as reasons for its labels.

## Licence

- Code (`02_scripts/`): MIT — see `LICENSE`.
- Output tables and figures (`05_output/`): CC BY 4.0.
