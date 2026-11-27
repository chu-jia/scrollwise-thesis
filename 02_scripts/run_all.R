# =============================================================================
# ScrollWise analysis - run the R pipeline (01-08; other scripts run separately)
# Open ScrollWise_analysis.Rproj in RStudio, then run:  source("02_scripts/run_all.R")
# =============================================================================
scripts <- c("01_import_and_match.R",
             "02_score_and_build_dataset.R",
             "03_make_coding_sheets.R",
             "04_analysis_confirmatory_and_exploratory.R",
             "05_descriptives.R",
             "06_posthoc_and_report_numbers.R",
             "07_additional_posthoc.R",
             "08_key_content_exploratory.R")
for (s in scripts) {
  cat("\n==========", s, "==========\n")
  source(file.path("02_scripts", s), echo = FALSE)
}
writeLines(capture.output(sessionInfo()), file.path("05_output", "R_sessionInfo.txt"))
cat("\nAll scripts finished. Results are in 05_output/.\n")
