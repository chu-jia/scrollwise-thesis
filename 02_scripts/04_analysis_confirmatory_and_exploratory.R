# =============================================================================
# ScrollWise analysis - 04 preregistered analyses
#
# Input : 03_derived_data/scrollwise_analysis_data.rds   (script 02)
#         04_manual_coding/chat_turns_coding_sheet.xlsx   (filled in by hand)
#         03_derived_data/chat_entries_key.csv            (script 03)
# Output: 05_output/tables/04_*.csv, 05_output/figures/*.png
#
# Primary (H1, two-sided): Welch t test on FA, narrative vs didactic,
#   mean difference + 95% CI, Hedges' g + 95% CI, Mann-Whitney U (sensitivity),
#   TOST with bounds +/- 0.4 FA points if the Welch test is not significant.
# Exploratory: PP, ENJ, INT, TS (Welch, mean difference, Hedges' g),
#   chat turns (Mann-Whitney U), entering the chat (chi-square / Fisher).
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
d <- readRDS(file.path(DER, "scrollwise_analysis_data.rds"))
d$condition <- factor(d$condition, levels = c("narrative", "didactic"))
cat("Analysis sample:", nrow(d), "\n"); print(table(d$condition))

# ---- 1. Primary outcome: focused attention ----------------------------------------
primary <- compare_groups(d, "FA", "Focused attention (UES-SF FA, 1-5)")
write.csv(primary, file.path(TAB, "04_primary_FA_welch.csv"), row.names = FALSE)

x <- d$FA[d$condition == "narrative"]; y <- d$FA[d$condition == "didactic"]
tost <- tost_welch(x, y, bound = 0.4, alpha = 0.05)
tost$run_because_welch_not_significant <- primary$welch_p >= .05
write.csv(tost, file.path(TAB, "04_primary_FA_tost.csv"), row.names = FALSE)

decision <- if (primary$welch_p < .05 && primary$mean_diff > 0) {
  "H1 supported: significant difference, FA higher in the narrative condition."
} else if (primary$welch_p < .05 && primary$mean_diff < 0) {
  "H1 not supported: significant difference, but FA higher in the didactic condition."
} else if (tost$equivalent) {
  "H1 not supported: no significant difference, and the groups are equivalent within +/- 0.4 FA points."
} else {
  "Inconclusive: neither a significant difference nor equivalence within +/- 0.4 FA points."
}
writeLines(c(
  "PRIMARY ANALYSIS (H1)",
  sprintf("Narrative: M = %.2f, SD = %.2f, n = %d", primary$mean_narrative, primary$sd_narrative, primary$n_narrative),
  sprintf("Didactic : M = %.2f, SD = %.2f, n = %d", primary$mean_didactic, primary$sd_didactic, primary$n_didactic),
  sprintf("Mean difference (narrative - didactic) = %.2f, 95%% CI [%.2f, %.2f]",
          primary$mean_diff, primary$diff_ci95_low, primary$diff_ci95_high),
  sprintf("Welch t(%.1f) = %.2f, p = %s", primary$welch_df, primary$welch_t, fmt_p(primary$welch_p)),
  sprintf("Hedges' g = %.2f, 95%% CI [%.2f, %.2f]", primary$hedges_g, primary$g_ci95_low, primary$g_ci95_high),
  sprintf("Mann-Whitney U: W = %.1f, p = %s", primary$mwu_W, fmt_p(primary$mwu_p)),
  sprintf("TOST (+/- 0.4): 90%% CI [%.2f, %.2f], p_lower = %s, p_upper = %s, equivalent = %s",
          tost$ci90_low, tost$ci90_high, fmt_p(tost$p_lower), fmt_p(tost$p_upper), tost$equivalent),
  paste("Decision rule (preregistration):", decision)),
  file.path(TAB, "04_primary_summary.txt"))
cat(readLines(file.path(TAB, "04_primary_summary.txt")), sep = "\n")

# ---- 2. Exploratory questionnaire outcomes -----------------------------------------
secondary <- rbind(
  compare_groups(d, "PP",  "Perceived personalisation (1-7)"),
  compare_groups(d, "ENJ", "Perceived enjoyment (1-7)"),
  compare_groups(d, "INT", "Intention to use again (1-7)"),
  compare_groups(d, "TS",  "Narrative transportation, adapted TS-SF (1-7)"))
write.csv(secondary, file.path(TAB, "04_exploratory_questionnaires.csv"), row.names = FALSE)
print(secondary[, c("outcome", "mean_narrative", "mean_didactic", "mean_diff", "welch_p", "hedges_g")])

# ---- 3. Optional chat ---------------------------------------------------------------
# Entering the chat
tab_enter <- table(d$condition, factor(d$chat_entered, levels = c(1, 0), labels = c("entered", "skipped")))
expected  <- suppressWarnings(chisq.test(tab_enter, correct = FALSE)$expected)
enter_test <- if (any(expected < 5)) {
  ft <- fisher.test(tab_enter)
  data.frame(test = "Fisher's exact test", statistic = NA, df = NA, p = ft$p.value,
             odds_ratio = unname(ft$estimate))
} else {
  ct <- chisq.test(tab_enter, correct = FALSE)
  data.frame(test = "Pearson chi-square (no continuity correction)",
             statistic = unname(ct$statistic), df = unname(ct$parameter), p = ct$p.value,
             odds_ratio = NA)
}
enter_desc <- data.frame(condition = rownames(tab_enter), entered = tab_enter[, "entered"],
                         n = rowSums(tab_enter),
                         proportion_entered = tab_enter[, "entered"] / rowSums(tab_enter))
write.csv(enter_desc, file.path(TAB, "04_chat_entered_descriptives.csv"), row.names = FALSE)
write.csv(enter_test, file.path(TAB, "04_chat_entered_test.csv"), row.names = FALSE)

# Number of valid turns (manual coding)
chat_file <- file.path(COD, "chat_turns_coding_sheet.xlsx")
coding <- as.data.frame(read_excel(chat_file, sheet = "coding"))
if (anyNA(coding$valid_turn)) {
  warning("The chat coding sheet is not complete (", sum(is.na(coding$valid_turn)),
          " rows without valid_turn). The analysis of valid turns is skipped; ",
          "only the automatic count is reported (PROVISIONAL).")
  d$chat_turns_valid <- NA
} else {
  key <- read.csv(file.path(DER, "chat_entries_key.csv"))
  coding <- merge(coding, key, by = "entry_id")
  valid_per_person <- tapply(coding$valid_turn, coding$study_id, sum)
  d$chat_turns_valid <- 0
  idx <- match(names(valid_per_person), d$study_id)
  d$chat_turns_valid[idx] <- as.numeric(valid_per_person)
}
turn_rows <- list()
for (v in c("chat_turns_valid", "chat_turns_auto")) {
  if (all(is.na(d[[v]]))) next
  xx <- d[[v]][d$condition == "narrative"]; yy <- d[[v]][d$condition == "didactic"]
  mw <- wilcox.test(xx, yy, exact = FALSE, correct = TRUE)
  turn_rows[[v]] <- data.frame(variable = v,
    mean_narrative = mean(xx), median_narrative = median(xx), sum_narrative = sum(xx),
    mean_didactic = mean(yy), median_didactic = median(yy), sum_didactic = sum(yy),
    mwu_W = unname(mw$statistic), mwu_p = mw$p.value,
    analysis_status = ifelse(v == "chat_turns_valid", "preregistered (valid turns)",
                             "reported for comparison (automatic count)"))
}
write.csv(do.call(rbind, turn_rows), file.path(TAB, "04_chat_turns.csv"), row.names = FALSE)
saveRDS(d, file.path(DER, "scrollwise_analysis_data_with_chat_coding.rds"))

# ---- 4. Figures ---------------------------------------------------------------------
png(file.path(FIG, "fig1_focused_attention_by_condition.png"), width = 1600, height = 1400, res = 220)
par(mar = c(4, 4.5, 2, 1))
boxplot(FA ~ condition, data = d, ylim = c(1, 5), outline = FALSE, col = c("#cfe0f2", "#f2e2cf"),
        ylab = "Focused attention (1-5)", xlab = "", names = c("Narrative", "Didactic"), las = 1)
stripchart(FA ~ condition, data = d, vertical = TRUE, method = "jitter", jitter = 0.15,
           pch = 16, col = adjustcolor("grey20", 0.45), add = TRUE)
points(1:2, tapply(d$FA, d$condition, mean), pch = 23, bg = "white", cex = 1.6)
dev.off()

png(file.path(FIG, "fig2_exploratory_outcomes_by_condition.png"), width = 2400, height = 1400, res = 220)
par(mfrow = c(1, 4), mar = c(4, 4, 3, 1))
for (v in c("PP", "ENJ", "INT", "TS")) {
  boxplot(d[[v]] ~ d$condition, ylim = c(1, 7), outline = FALSE, col = c("#cfe0f2", "#f2e2cf"),
          main = v, ylab = "Score (1-7)", xlab = "", names = c("Narr.", "Did."), las = 1)
  stripchart(d[[v]] ~ d$condition, vertical = TRUE, method = "jitter", jitter = 0.15,
             pch = 16, col = adjustcolor("grey20", 0.4), add = TRUE)
}
dev.off()
message("Done: 04_analysis_confirmatory_and_exploratory.R")
