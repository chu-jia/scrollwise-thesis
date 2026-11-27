# =============================================================================
# ScrollWise analysis - 02 score the questionnaires and build the
#                       pseudonymised analysis dataset
#
# Input : 03_derived_data/matched_identifiable.rds (from script 01)
# Output: 03_derived_data/scrollwise_analysis_data.csv  (no Prolific IDs,
#                                                        no codes, no nicknames)
#         03_derived_data/scrollwise_analysis_data.rds
#         05_output/tables/02_reliability.csv
#         05_output/tables/02_codebook.csv
# Scoring follows the preregistration (Measures):
#   FA  : 3 items, 1-5, mean          (primary outcome)
#   PP, ENJ, INT : 3 items, 1-7, mean
#   TS  : 4 items, 1-7, mean
#   ATI : 9 items, 1-6, items 3, 6 and 8 reverse-scored, mean
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
a <- readRDS(file.path(DER, "matched_identifiable.rds"))

items <- list(
  FA  = c("FA1", "FA2", "FA3"),
  PP  = c("PP1", "PP2", "PP3"),
  TS  = c("TS1", "TS2", "TS3", "TS4"),
  ENJ = c("ENJ1", "ENJ2", "ENJ3"),
  INT = c("INT1", "INT2", "INT3"),
  ATI = paste0("ATI", 1:9)
)
scales <- list(FA = SCALE_FA, PP = SCALE_7, TS = SCALE_TS, ENJ = SCALE_7,
               INT = SCALE_7, ATI = SCALE_ATI)

for (s in names(items)) for (it in items[[s]]) a[[it]] <- recode_scale(a[[it]], scales[[s]])
for (it in c("ATI3", "ATI6", "ATI8")) a[[paste0(it, "_r")]] <- 7 - a[[it]]
ati_items <- c("ATI1", "ATI2", "ATI3_r", "ATI4", "ATI5", "ATI6_r", "ATI7", "ATI8_r", "ATI9")

a$FA  <- rowMeans(a[, items$FA])
a$PP  <- rowMeans(a[, items$PP])
a$TS  <- rowMeans(a[, items$TS])
a$ENJ <- rowMeans(a[, items$ENJ])
a$INT <- rowMeans(a[, items$INT])
a$ATI <- rowMeans(a[, ati_items])
stopifnot(!anyNA(a[, c("FA", "PP", "TS", "ENJ", "INT", "ATI")]))

a$age    <- as.numeric(a$AGE)
a$gender <- a$GENDER
a$phone  <- a$PHONE
a$manipulation_check <- c(
  "I mostly followed a personalised story about a character based on my choices." = "story",
  "I mostly received general coaching lessons, without a personalised story character." = "lessons",
  "Not sure." = "not sure")[a$MANIP]
a$comp_total_correct <- a$comp_q1_correct + a$comp_q2_correct + a$comp_q3_correct + a$comp_q4_correct
a$p1_duration_min <- as.numeric(a$p1_total_time_s) / 60
a$p2_duration_min <- as.numeric(a$p2_total_time_s) / 60
a$comment <- a$COMMENT   # free text; check for identifying information before sharing

# ---- reliability ------------------------------------------------------------------
rel <- do.call(rbind, lapply(names(items), function(s) {
  its <- if (s == "ATI") ati_items else items[[s]]
  r <- omega_total(a[, its])
  data.frame(scale = s, items = length(its), n = r[["n"]],
             mcdonald_omega = r[["omega"]], cronbach_alpha = r[["alpha"]])
}))
write.csv(rel, file.path(TAB, "02_reliability.csv"), row.names = FALSE)
print(rel)

# ---- pseudonymised analysis dataset -------------------------------------------------
keep <- c("study_id", "condition", "pilot",
          "age", "gender", "phone", "platform", ati_items, "ATI",
          items$FA, "FA", items$PP, "PP", items$TS, "TS", items$ENJ, "ENJ", items$INT, "INT",
          "manipulation_check",
          paste0("comp_q", 1:4, "_correct"), "comp_total_correct",
          "chat_entered", "chat_turns_auto",
          "protagonist", "genre", "role", "analogy_domain",
          "app_duration_min", "p1_duration_min", "p2_duration_min", "comment")
out <- a[, keep]
saveRDS(out, file.path(DER, "scrollwise_analysis_data.rds"))
write.csv(out, file.path(DER, "scrollwise_analysis_data.csv"), row.names = FALSE, fileEncoding = "UTF-8")

codebook <- data.frame(variable = keep, description = c(
  "Pseudonymous study ID (SW001...), ordered by app session start",
  "Condition assigned by the app (narrative / didactic)",
  "TRUE = pilot participant (3 November 2026, before 15:00 UTC)",
  "Age in years (Part 1)", "Gender (Part 1)", "Smartphone type (Part 1)",
  "Platform recorded by the app (ios / android)",
  paste0("ATI item ", 1:9, ifelse(1:9 %in% c(3, 6, 8), " (reverse-scored)", ""), ", 1-6"),
  "ATI score, mean of 9 items (1-6)",
  paste0("Focused attention item ", 1:3, ", 1-5"), "Focused attention, mean (1-5), PRIMARY OUTCOME",
  paste0("Perceived personalisation item ", 1:3, ", 1-7"), "Perceived personalisation, mean (1-7)",
  paste0("Narrative transportation item ", 1:4, ", 1-7"), "Narrative transportation, mean (1-7)",
  paste0("Perceived enjoyment item ", 1:3, ", 1-7"), "Perceived enjoyment, mean (1-7)",
  paste0("Intention to use again item ", 1:3, ", 1-7"), "Intention to use again, mean (1-7)",
  "Manipulation check: story / lessons / not sure",
  paste0("Comprehension question ", 1:4, " correct (1) or not (0)"), "Number of correct comprehension answers (0-4)",
  "Entered the optional chat (1 = yes, 0 = no)",
  "Number of chat entries counted automatically by the app (0-10)",
  "Narrative only: main character", "Narrative only: story genre",
  "Narrative only: character arc / role", "Narrative only: everyday area for comparisons",
  "App session duration in minutes (session start to end of session)",
  "Part 1 total time in minutes (LimeSurvey timing)", "Part 2 total time in minutes (LimeSurvey timing)",
  "Optional comment in Part 2 (free text)"))
write.csv(codebook, file.path(TAB, "02_codebook.csv"), row.names = FALSE)
message("Done: 02_score_and_build_dataset.R  (n = ", nrow(out), ")")
