# =============================================================================
# ScrollWise analysis - 06 post hoc analyses and further numbers for the report
#
# NOT PREREGISTERED. These analyses were decided after the preregistered
# results were known. They are exploratory.
#
#   1. Comprehension by condition: per question (chi-square or Fisher),
#      difference in proportions with Newcombe hybrid-score 95% CI,
#      number of correct answers (Mann-Whitney U)
#   2. Interval between the server time stamp at which each chapter/lesson was sent and "Continue"
#      (words per minute), bootstrap CI of the difference of medians,
#      Spearman correlation with the number of correct answers
#   3. Clicks on the optional video (chapter 2)
#   4. Primary analysis without the pilot participants
#   5. Holm-adjusted p values for the group comparisons 1-3 (sensitivity)
#   6. Power of the achieved sample for the SESOI and sample size for d = 0.2
#   7. Element-level key content coding and key content vs. comprehension
#
# Input : 03_derived_data/scrollwise_analysis_data_with_chat_coding.rds
#         03_derived_data/KEY_prolific_to_study_id_DO_NOT_SHARE.csv
#         03_derived_data/story_chapters_key.csv
#         01_raw_data/mobilecoach_analytics_export.zip (dialogue messages)
#         04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx (consensus coding, script 13; original independent codes in "manual (v2)")
# Output: 05_output/tables/06_*.csv, 05_output/tables/06_posthoc_summary.txt
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
d <- readRDS(file.path(DER, "scrollwise_analysis_data_with_chat_coding.rds"))
key <- read.csv(file.path(DER, "KEY_prolific_to_study_id_DO_NOT_SHARE.csv"), colClasses = "character")
d$mc_id <- key$mc_id[match(d$study_id, key$study_id)]
stopifnot(!anyNA(d$mc_id))
isN <- d$condition == "narrative"; isD <- d$condition == "didactic"
nN <- sum(isN); nD <- sum(isD)
summ <- character(0)
say <- function(...) { s <- paste0(...); summ <<- c(summ, s); cat(s, "\n") }

# ---- helpers -------------------------------------------------------------------
wilson <- function(x, n, z = qnorm(0.975)) {
  p <- x / n
  centre <- p + z^2 / (2 * n)
  half <- z * sqrt(p * (1 - p) / n + z^2 / (4 * n^2))
  c((centre - half) / (1 + z^2 / n), (centre + half) / (1 + z^2 / n))
}
# Newcombe (1998) hybrid score interval for p1 - p2 (method 10)
newcombe_diff <- function(x1, n1, x2, n2) {
  p1 <- x1 / n1; p2 <- x2 / n2; w1 <- wilson(x1, n1); w2 <- wilson(x2, n2)
  dd <- p1 - p2
  c(diff = dd,
    low  = dd - sqrt((p1 - w1[1])^2 + (w2[2] - p2)^2),
    high = dd + sqrt((w1[2] - p1)^2 + (p2 - w2[1])^2))
}
binary_compare <- function(v, label) {
  tab <- table(factor(d$condition, levels = c("narrative", "didactic")), factor(v, levels = c(0, 1)))
  ch <- suppressWarnings(chisq.test(tab, correct = FALSE))
  fi <- fisher.test(tab)
  use_fisher <- min(ch$expected) < 5
  nd <- newcombe_diff(tab["narrative", "1"], nN, tab["didactic", "1"], nD)
  data.frame(comparison = label,
             x_narrative = tab["narrative", "1"], n_narrative = nN, pct_narrative = 100 * tab["narrative", "1"] / nN,
             x_didactic = tab["didactic", "1"], n_didactic = nD, pct_didactic = 100 * tab["didactic", "1"] / nD,
             diff_pct_points = 100 * nd[["diff"]], diff_ci95_low = 100 * nd[["low"]], diff_ci95_high = 100 * nd[["high"]],
             chi2 = unname(ch$statistic), chi2_p = ch$p.value, min_expected = min(ch$expected),
             fisher_p = fi$p.value, test_used = ifelse(use_fisher, "Fisher", "chi-square"),
             p = ifelse(use_fisher, fi$p.value, ch$p.value))
}
mwu_row <- function(x, y, label) {
  mw <- wilcox.test(x, y, exact = FALSE, correct = TRUE)
  data.frame(comparison = label, median_narrative = median(x), median_didactic = median(y),
             mean_narrative = mean(x), sd_narrative = sd(x), mean_didactic = mean(y), sd_didactic = sd(y),
             W = unname(mw$statistic), p = mw$p.value,
             r_rb = 2 * unname(mw$statistic) / (length(x) * length(y)) - 1)
}

# ---- 1. comprehension ------------------------------------------------------------
comp <- do.call(rbind, lapply(1:4, function(q) binary_compare(d[[paste0("comp_q", q, "_correct")]], paste0("comprehension Q", q))))
comp_total <- mwu_row(d$comp_total_correct[isN], d$comp_total_correct[isD], "number of correct answers (0-4)")

# ---- 2. interval between sending and "Continue" -------------------------------------
mc_dir <- file.path(tempdir(), "mobilecoach_06")
unzip(file.path(RAW, "mobilecoach_analytics_export.zip"), files = "dialog-messages-list.csv", exdir = mc_dir)
dlg <- read_mc(mc_dir, "dialog-messages-list.csv")
dlg <- dlg[dlg[["Participant ID"]] %in% d$mc_id, ]
dlg$Order <- as.integer(dlg$Order)
dlg$Message[is.na(dlg$Message)] <- ""
count_words <- function(s) { s <- trimws(s); if (s == "") 0L else length(strsplit(s, "\\s+")[[1]]) }
per_person <- do.call(rbind, lapply(split(dlg, dlg[["Participant ID"]]), function(g) {
  g <- g[order(g$Order), ]
  heads <- grep("^Chapter [0-9] of 4", g$Message)
  if (length(heads) != 4) stop("Participant ", g[["Participant ID"]][1], ": ", length(heads), " chapter headers")
  i <- heads + 2   # the chapter or lesson text is the second message after the header
  sec <- sum((as.numeric(g[["Answer Received Timestamp"]][i]) - as.numeric(g[["Sent Timestamp"]][i])) / 1000)
  words <- sum(vapply(g$Message[i], count_words, integer(1)))
  v <- grep("Want a quick video break", g$Message, fixed = TRUE)
  video <- if (length(v)) as.integer(identical(g[["Answer Received"]][v[1]], "1")) else NA_integer_
  data.frame(mc_id = g[["Participant ID"]][1], sec = sec, words = words, video = video)
}))
d <- merge(d, per_person, by = "mc_id", all.x = TRUE, sort = FALSE)
d <- d[order(d$study_id), ]
isN <- d$condition == "narrative"; isD <- d$condition == "didactic"
stopifnot(!anyNA(d$sec), !anyNA(d$video))
d$wpm <- d$words / (d$sec / 60)

wpm <- mwu_row(d$wpm[isN], d$wpm[isD], "words per minute (4 texts)")
sec <- mwu_row(d$sec[isN], d$sec[isD], "seconds on the 4 texts")
set.seed(20261106)
bs <- replicate(5000, median(sample(d$wpm[isN], replace = TRUE)) - median(sample(d$wpm[isD], replace = TRUE)))
reading <- data.frame(
  median_words_narrative = median(d$words[isN]), median_words_didactic = median(d$words[isD]),
  median_sec_narrative = median(d$sec[isN]), median_sec_didactic = median(d$sec[isD]),
  wpm_q1_narrative = unname(quantile(d$wpm[isN], .25)), wpm_q3_narrative = unname(quantile(d$wpm[isN], .75)),
  wpm_q1_didactic = unname(quantile(d$wpm[isD], .25)), wpm_q3_didactic = unname(quantile(d$wpm[isD], .75)),
  diff_of_medians = median(d$wpm[isN]) - median(d$wpm[isD]),
  boot_ci95_low = unname(quantile(bs, .025)), boot_ci95_high = unname(quantile(bs, .975)), boot_reps = 5000,
  over600_narrative = sum(d$wpm[isN] > 600), over600_didactic = sum(d$wpm[isD] > 600))
sp <- function(x, y) { ct <- suppressWarnings(cor.test(x, y, method = "spearman", exact = FALSE)); c(rho = unname(ct$estimate), p = ct$p.value) }
spear <- rbind(all = sp(d$wpm, d$comp_total_correct),
               narrative = sp(d$wpm[isN], d$comp_total_correct[isN]),
               didactic = sp(d$wpm[isD], d$comp_total_correct[isD]))
spear <- data.frame(group = rownames(spear), spear, row.names = NULL)

# ---- 3. optional video -------------------------------------------------------------
video <- binary_compare(d$video, "clicked the optional video link")

# ---- 4. without pilot ---------------------------------------------------------------
nopilot <- compare_groups(d[!d$pilot, ], "FA", "Focused attention, without pilot")

# ---- 5. Holm sensitivity --------------------------------------------------------------
fam <- rbind(comp[, c("comparison", "p")], comp_total[, c("comparison", "p")],
             wpm[, c("comparison", "p")], video[, c("comparison", "p")])
fam$p_holm <- p.adjust(fam$p, method = "holm")

# ---- 6. power ---------------------------------------------------------------------------
xN <- d$FA[isN]; xD <- d$FA[isD]
sd_pooled <- sqrt(((nN - 1) * var(xN) + (nD - 1) * var(xD)) / (nN + nD - 2))
power_two_groups <- function(dz, n1, n2, alpha = .05) {
  df <- n1 + n2 - 2; ncp <- dz / sqrt(1 / n1 + 1 / n2); cr <- qt(1 - alpha / 2, df)
  pt(cr, df, ncp, lower.tail = FALSE) + pt(-cr, df, ncp)
}
power <- data.frame(
  scenario = c("SESOI 0.4 points with observed pooled SD", "SESOI 0.4 points with planned SD 0.8", "d = 0.2"),
  d = c(0.4 / sd_pooled, 0.5, 0.2),
  power_achieved_n = c(power_two_groups(0.4 / sd_pooled, nN, nD), power_two_groups(0.5, nN, nD), power_two_groups(0.2, nN, nD)),
  n_per_group_for_80pct = c(ceiling(power.t.test(delta = 0.4 / sd_pooled, power = .8)$n),
                            ceiling(power.t.test(delta = 0.5, power = .8)$n),
                            ceiling(power.t.test(delta = 0.2, power = .8)$n)))

# ---- 7. key content: elements and comprehension -------------------------------------------
st <- as.data.frame(read_excel(file.path(COD, "story_key_content_coding_sheet - final consensus.xlsx"), sheet = "coding"))
el_col <- grep("^elements_final", names(st), value = TRUE)
stopifnot(length(el_col) == 1, !anyNA(st$key_content_stated))
el <- lapply(strsplit(st[[el_col]], ";\\s*"), function(z) { kv <- strsplit(z, "="); setNames(vapply(kv, `[`, "", 2), vapply(kv, `[`, "", 1)) })
# primary: the 292 chapters of the 73 Narrative participants in the analysis sample; all 312 for comparison
elements <- do.call(rbind, lapply(c("analysis_sample", "all"), function(set) do.call(rbind, lapply(1:4, function(ch) {
  keep <- st$chapter == ch & (set == "all" | st$in_analysis_sample)
  e <- el[keep]; ks <- names(e[[1]])
  data.frame(set = set, chapter = ch, element = ks, n_chapters = length(e),
             stated = vapply(ks, function(k) sum(vapply(e, function(z) z[[k]] == "1", logical(1))), integer(1)),
             unresolved = vapply(ks, function(k) sum(vapply(e, function(z) z[[k]] == "?", logical(1))), integer(1)),
             row.names = NULL)
}))))
stopifnot(all(elements$n_chapters[elements$set == "analysis_sample"] == 73), all(elements$n_chapters[elements$set == "all"] == 78))
ck <- read.csv(file.path(DER, "story_chapters_key.csv"), colClasses = "character")
st$study_id <- ck$study_id[match(st$chapter_id, ck$chapter_id)]
ss <- st[!is.na(st$study_id) & st$study_id != "", ]
ss$correct <- mapply(function(id, ch) d[[paste0("comp_q", ch, "_correct")]][d$study_id == id], ss$study_id, ss$chapter)
kc_comp <- do.call(rbind, lapply(1:4, function(ch) do.call(rbind, lapply(c(1, 0), function(k) {
  s <- ss[ss$chapter == ch & ss$key_content_stated == k, ]
  data.frame(chapter = ch, key_content_complete = k, n = nrow(s), correct = sum(s$correct))
}))))

# ---- write -------------------------------------------------------------------------------
write.csv(comp, file.path(TAB, "06_comprehension_by_question.csv"), row.names = FALSE)
write.csv(rbind(comp_total, sec, wpm), file.path(TAB, "06_mannwhitney_posthoc.csv"), row.names = FALSE)
write.csv(reading, file.path(TAB, "06_reading_interval.csv"), row.names = FALSE)
write.csv(spear, file.path(TAB, "06_reading_vs_comprehension_spearman.csv"), row.names = FALSE)
write.csv(video, file.path(TAB, "06_video.csv"), row.names = FALSE)
write.csv(nopilot, file.path(TAB, "06_primary_without_pilot.csv"), row.names = FALSE)
write.csv(fam, file.path(TAB, "06_holm_posthoc.csv"), row.names = FALSE)
write.csv(power, file.path(TAB, "06_power.csv"), row.names = FALSE)
write.csv(elements, file.path(TAB, "06_key_content_elements.csv"), row.names = FALSE)
write.csv(kc_comp, file.path(TAB, "06_key_content_vs_comprehension.csv"), row.names = FALSE)

f2 <- function(x) sprintf("%.2f", x); f1 <- function(x) sprintf("%.1f", x)
say("POST HOC (not preregistered)")
for (i in seq_len(nrow(comp))) with(comp[i, ], say(comparison, ": ", x_narrative, "/", n_narrative, " vs ", x_didactic, "/", n_didactic,
  "; diff ", f1(diff_pct_points), " pp [", f1(diff_ci95_low), ", ", f1(diff_ci95_high), "]; ", test_used, " p = ", fmt_p(p),
  " (chi2 = ", f2(chi2), ", Fisher p = ", fmt_p(fisher_p), ")"))
with(comp_total, say("Correct answers: M ", f2(mean_narrative), " vs ", f2(mean_didactic), "; W = ", W, ", p = ", fmt_p(p), ", r_rb = ", f2(r_rb)))
with(reading, say("Words: median ", median_words_narrative, " vs ", median_words_didactic, "; seconds: ", f1(median_sec_narrative), " vs ", f1(median_sec_didactic)))
with(wpm, say("WPM: median ", f1(median_narrative), " vs ", f1(median_didactic), "; W = ", W, ", p = ", fmt_p(p), ", r_rb = ", f2(r_rb)))
with(reading, say("WPM IQR N [", f1(wpm_q1_narrative), ", ", f1(wpm_q3_narrative), "], D [", f1(wpm_q1_didactic), ", ", f1(wpm_q3_didactic),
  "]; diff of medians ", f1(diff_of_medians), " bootstrap 95% CI [", f1(boot_ci95_low), ", ", f1(boot_ci95_high), "]; >600 wpm: ",
  over600_narrative, " vs ", over600_didactic))
for (i in seq_len(nrow(spear))) with(spear[i, ], say("Spearman wpm vs correct, ", group, ": rho = ", f2(rho), ", p = ", fmt_p(p)))
with(video, say("Video: ", x_narrative, " vs ", x_didactic, "; diff ", f1(diff_pct_points), " pp [", f1(diff_ci95_low), ", ", f1(diff_ci95_high),
  "]; chi2 = ", f2(chi2), ", p = ", fmt_p(p)))
with(nopilot, say("Without pilot: n = ", n_narrative, "/", n_didactic, ", diff = ", f2(mean_diff), " [", f2(diff_ci95_low), ", ", f2(diff_ci95_high),
  "], t(", f1(welch_df), ") = ", f2(welch_t), ", p = ", fmt_p(welch_p), ", g = ", f2(hedges_g)))
for (i in seq_len(nrow(fam))) with(fam[i, ], say("Holm: ", comparison, ": p = ", fmt_p(p), ", p_holm = ", fmt_p(p_holm)))
say("Pooled SD of FA = ", sprintf("%.3f", sd_pooled))
for (i in seq_len(nrow(power))) with(power[i, ], say("Power: ", scenario, ": d = ", sprintf("%.3f", d), ", power with ", nN, "/", nD, " = ",
  sprintf("%.3f", power_achieved_n), ", n per group for 80% = ", n_per_group_for_80pct))
for (i in seq_len(nrow(elements))) with(elements[i, ], say("Ch", chapter, " element ", element, ": ", stated, "/", n_chapters, " (unresolved ", unresolved, ")"))
for (i in seq_len(nrow(kc_comp))) with(kc_comp[i, ], say("Ch", chapter, " key content ", ifelse(key_content_complete == 1, "complete", "incomplete"),
  ": ", correct, "/", n, " correct"))
writeLines(summ, file.path(TAB, "06_posthoc_summary.txt"))
message("Done: 06_posthoc_and_report_numbers.R")
