# =============================================================================
# ScrollWise analysis - 08 key content of the generated chapters and outcomes
#
# NOT PREREGISTERED. Exploratory analyses requested by the supervisor
# (V. Vallesi, e-mail of 9 November 2026) after the main results were known.
# These analyses read the final consensus coding workbook specified below.
#
#   0. Check: every Narrative participant of the analysis sample has exactly
#      one coded chapter 1-4; number of complete chapters per participant (0-4)
#   1. Chapter level (Narrative): is a comprehension question more often answered
#      correctly when the preceding chapter contained all required elements?
#      Logistic mixed model: correct ~ complete + chapter + (1 | participant)
#   2. Number of complete chapters (0-4) as predictor of the questionnaire
#      outcomes (Narrative), with descriptive statistics per level
#   3. Descriptive comparison: Narrative participants by number of complete
#      chapters (incl. all four complete) and the Didactic condition
#   4. Descriptive: story choices by completeness of chapter 1 and number of
#      complete chapters (no tests)
#
# Input : 03_derived_data/scrollwise_analysis_data.rds
#         03_derived_data/story_chapters_key.csv
#         04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx (consensus coding, script 13; original independent codes in "manual (v2)")
# Output: 05_output/tables/08_*.csv, 05_output/tables/08_summary.txt
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
if (!requireNamespace("lme4", quietly = TRUE)) install.packages("lme4")
suppressPackageStartupMessages(library(lme4))

d  <- readRDS(file.path(DER, "scrollwise_analysis_data.rds"))
st <- as.data.frame(read_excel(file.path(COD, "story_key_content_coding_sheet - final consensus.xlsx"), sheet = "coding"))
ck <- read.csv(file.path(DER, "story_chapters_key.csv"), colClasses = "character")
summ <- character(0)
say <- function(...) { s <- paste0(...); summ <<- c(summ, s); cat(s, "\n") }
f2 <- function(x) sprintf("%.2f", x); f3 <- function(x) sprintf("%.3f", x)
outcomes <- c(FA = "Focused attention (1-5)", PP = "Perceived personalisation (1-7)", ENJ = "Perceived enjoyment (1-7)",
              INT = "Intention to use again (1-7)", TS = "Narrative transportation (1-7)",
              comp_total_correct = "Correct comprehension answers (0-4)")

# ---- 0. long data and checks ------------------------------------------------------------
st$study_id <- ck$study_id[match(st$chapter_id, ck$chapter_id)]
stopifnot(!anyNA(st$key_content_stated), all(st$key_content_stated %in% c(0, 1)))
nar <- d[d$condition == "narrative", ]
lc <- st[!is.na(st$study_id) & st$study_id != "", c("study_id", "chapter", "chapter_id", "key_content_stated")]
tab_check <- table(factor(lc$study_id, levels = nar$study_id), lc$chapter)
if (any(tab_check != 1)) stop("Not every Narrative participant has exactly one coded chapter 1-4.")
if (!all(lc$study_id %in% nar$study_id)) stop("Coded chapters linked to participants outside the Narrative analysis sample.")
lc$correct <- mapply(function(id, ch) d[[paste0("comp_q", ch, "_correct")]][d$study_id == id], lc$study_id, lc$chapter)
lc$complete <- as.integer(lc$key_content_stated)
lc$chapter_f <- factor(lc$chapter)
say("POST HOC, requested by the supervisor on 9 Nov 2026; final consensus coding after discussion with the second coder (script 13, 12 Nov 2026).")
say("Check passed: ", nrow(nar), " Narrative participants, each with exactly one coded chapter 1-4 (", nrow(lc), " chapters).")

ncomp <- tapply(lc$complete, lc$study_id, sum)
nar$n_complete <- as.integer(ncomp[nar$study_id])
nar$ch1_complete <- lc$complete[lc$chapter == 1][match(nar$study_id, lc$study_id[lc$chapter == 1])]
dist <- as.data.frame(table(n_complete = factor(nar$n_complete, levels = 0:4)))
names(dist)[2] <- "participants"
write.csv(dist, file.path(TAB, "08_n_complete_distribution.csv"), row.names = FALSE)
say("Number of complete chapters per Narrative participant: ",
    paste(paste0(dist$n_complete, ": ", dist$participants), collapse = ", "),
    " (total complete chapters = ", sum(nar$n_complete), ")")
pattern <- aggregate(complete ~ chapter, data = lc, FUN = function(z) c(complete = sum(z), n = length(z)))
pat <- data.frame(chapter = pattern$chapter, complete = pattern$complete[, "complete"], n = pattern$complete[, "n"])
say("Complete chapters by chapter: ", paste(paste0("ch", pat$chapter, " ", pat$complete, "/", pat$n), collapse = ", "))
combos <- as.data.frame(table(apply(sapply(1:4, function(ch) lc$complete[lc$chapter == ch][match(nar$study_id, lc$study_id[lc$chapter == ch])]), 1, paste, collapse = "")))
names(combos) <- c("pattern_ch1_ch2_ch3_ch4", "participants")
write.csv(combos, file.path(TAB, "08_completeness_patterns.csv"), row.names = FALSE)
say("Completeness patterns (ch1 ch2 ch3 ch4): ", paste(paste0(combos[[1]], " = ", combos[[2]]), collapse = "; "))

# ---- 1. chapter level ----------------------------------------------------------------------
desc1 <- do.call(rbind, lapply(1:4, function(ch) do.call(rbind, lapply(c(1, 0), function(k) {
  s <- lc[lc$chapter == ch & lc$complete == k, ]
  data.frame(chapter = ch, complete = k, n = nrow(s), correct = sum(s$correct),
             pct_correct = if (nrow(s)) 100 * mean(s$correct) else NA)
}))))
write.csv(desc1, file.path(TAB, "08_chapter_level_descriptives.csv"), row.names = FALSE)
for (i in seq_len(nrow(desc1))) with(desc1[i, ], say("  ch", chapter, ifelse(complete == 1, " complete:   ", " incomplete: "),
  correct, "/", n, if (n > 0) paste0(" (", sprintf("%.1f", pct_correct), "%)") else ""))

warn <- character(0)
m1 <- withCallingHandlers(
  glmer(correct ~ complete + chapter_f + (1 | study_id), data = lc, family = binomial,
        control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))),
  warning = function(w) { warn <<- c(warn, conditionMessage(w)); invokeRestart("muffleWarning") })
m0 <- glmer(correct ~ chapter_f + (1 | study_id), data = lc, family = binomial,
            control = glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5)))
cf <- summary(m1)$coefficients
ci_w <- confint(m1, parm = "beta_", method = "Wald")
lrt <- anova(m0, m1)
re_var <- as.data.frame(VarCorr(m1))$vcov[1]
conv <- m1@optinfo$conv$lme4$messages
sing <- isSingular(m1)
glmm <- data.frame(term = rownames(cf), estimate_logit = cf[, "Estimate"], se = cf[, "Std. Error"], z = cf[, "z value"],
                   p = cf[, "Pr(>|z|)"], OR = exp(cf[, "Estimate"]),
                   OR_ci95_low = exp(ci_w[rownames(cf), 1]), OR_ci95_high = exp(ci_w[rownames(cf), 2]), row.names = NULL)
write.csv(glmm, file.path(TAB, "08_glmm_chapter_level.csv"), row.names = FALSE)
diag1 <- data.frame(n_chapters = nrow(lc), n_participants = length(unique(lc$study_id)),
                    random_intercept_variance = re_var, singular_fit = sing,
                    convergence_messages = paste(c(conv, warn), collapse = " | "),
                    LRT_chisq = lrt$Chisq[2], LRT_df = lrt$Df[2], LRT_p = lrt[["Pr(>Chisq)"]][2])
write.csv(diag1, file.path(TAB, "08_glmm_diagnostics.csv"), row.names = FALSE)
r <- glmm[glmm$term == "complete", ]
say("GLMM correct ~ complete + chapter + (1 | participant): OR(complete) = ", f2(r$OR), " [", f2(r$OR_ci95_low), ", ", f2(r$OR_ci95_high),
    "] (Wald), z = ", f2(r$z), ", p = ", fmt_p(r$p), "; LRT chi2(1) = ", f2(diag1$LRT_chisq), ", p = ", fmt_p(diag1$LRT_p))
say("  random intercept variance = ", f3(re_var), "; singular fit = ", sing,
    "; convergence/warnings: ", ifelse(nzchar(diag1$convergence_messages), diag1$convergence_messages, "none"))
say("  Chapter 3 has no incomplete chapter, so it offers no within-chapter contrast for completeness (it still enters the joint model through the chapter effect); smaller cell in chapter 2: ", min(table(lc$complete[lc$chapter == 2])), ", chapter 4: ", min(table(lc$complete[lc$chapter == 4])), " chapters.")

# ---- 2. number of complete chapters and questionnaire outcomes (Narrative) --------------------
desc2 <- do.call(rbind, lapply(names(outcomes), function(v) do.call(rbind, lapply(sort(unique(nar$n_complete)), function(k) {
  z <- nar[[v]][nar$n_complete == k]
  data.frame(outcome = outcomes[[v]], variable = v, n_complete = k, n = length(z), mean = mean(z),
             sd = if (length(z) > 1) sd(z) else NA, median = median(z), min = min(z), max = max(z))
}))))
write.csv(desc2, file.path(TAB, "08_outcomes_by_n_complete_descriptives.csv"), row.names = FALSE)
reg2 <- do.call(rbind, lapply(names(outcomes), function(v) {
  m <- lm(as.formula(paste(v, "~ n_complete")), data = nar)
  cf <- summary(m)$coefficients; ci <- confint(m)
  data.frame(outcome = outcomes[[v]], variable = v, n = nobs(m), b_per_complete_chapter = cf["n_complete", "Estimate"],
             ci95_low = ci["n_complete", 1], ci95_high = ci["n_complete", 2], t = cf["n_complete", "t value"],
             df = m$df.residual, p = cf["n_complete", "Pr(>|t|)"], r2 = summary(m)$r.squared,
             spearman_rho = unname(suppressWarnings(cor.test(nar[[v]], nar$n_complete, method = "spearman", exact = FALSE))$estimate))
}))
write.csv(reg2, file.path(TAB, "08_outcomes_by_n_complete_regression.csv"), row.names = FALSE)
say("Linear regressions within Narrative (outcome ~ number of complete chapters, n = ", nrow(nar), "):")
for (i in seq_len(nrow(reg2))) with(reg2[i, ], say("  ", variable, ": b = ", f2(b_per_complete_chapter), " [", f2(ci95_low), ", ", f2(ci95_high),
  "], t(", df, ") = ", f2(t), ", p = ", fmt_p(p), ", R2 = ", f3(r2), ", Spearman rho = ", f2(spearman_rho)))

# ---- 3. descriptive comparison with the Didactic condition ----------------------------------
did <- d[d$condition == "didactic", ]
grp <- list("Didactic (all)" = did, "Narrative (all)" = nar)
for (k in sort(unique(nar$n_complete))) grp[[paste0("Narrative, ", k, " complete")]] <- nar[nar$n_complete == k, ]
desc3 <- do.call(rbind, lapply(names(grp), function(g) do.call(rbind, lapply(names(outcomes), function(v) {
  z <- grp[[g]][[v]]
  data.frame(group = g, n = length(z), variable = v, mean = mean(z), sd = if (length(z) > 1) sd(z) else NA)
}))))
wide3 <- reshape(desc3, idvar = c("group", "n"), timevar = "variable", direction = "wide")
write.csv(wide3, file.path(TAB, "08_descriptive_groups_vs_didactic.csv"), row.names = FALSE)
say("Descriptive means (SD) by group (no tests; small groups):")
for (g in names(grp)) {
  z <- desc3[desc3$group == g, ]
  say("  ", g, " (n = ", z$n[1], "): ", paste(paste0(z$variable, " ", f2(z$mean), ifelse(is.na(z$sd), "", paste0(" (", f2(z$sd), ")"))), collapse = "; "))
}

# ---- 4. story choices and completeness (descriptive) ---------------------------------------------
ch_tab <- do.call(rbind, lapply(c("protagonist", "genre", "role", "analogy_domain"), function(v) {
  do.call(rbind, lapply(sort(unique(nar[[v]])), function(lv) {
    s <- nar[nar[[v]] == lv, ]
    data.frame(choice = v, option = lv, n = nrow(s), ch1_complete = sum(s$ch1_complete),
               pct_ch1_complete = 100 * mean(s$ch1_complete), mean_n_complete = mean(s$n_complete))
  }))
}))
write.csv(ch_tab, file.path(TAB, "08_story_choices_by_completeness.csv"), row.names = FALSE)
say("Story choices and completeness (descriptive): see 08_story_choices_by_completeness.csv")
for (i in seq_len(nrow(ch_tab))) with(ch_tab[i, ], say("  ", choice, " = ", option, ": n = ", n, ", chapter 1 complete ", ch1_complete, "/", n,
  ", mean complete chapters ", f2(mean_n_complete)))

writeLines(summ, file.path(TAB, "08_summary.txt"))
writeLines(capture.output(sessionInfo()), file.path(TAB, "08_sessionInfo.txt"))
message("Done: 08_key_content_exploratory.R")
