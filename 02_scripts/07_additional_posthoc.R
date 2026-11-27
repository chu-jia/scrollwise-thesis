# =============================================================================
# ScrollWise analysis - 07 additional post hoc analyses (NOT PREREGISTERED)
#
#   1. Bayes factors (JZS, Rouder et al. 2009) for FA and the exploratory
#      questionnaire outcomes: two-sided BF10 with Cauchy prior scales
#      r = sqrt(2)/2 (default), 1 and sqrt(2); one-sided BF+0 (narrative > didactic)
#   2. ANCOVA sensitivity analysis: outcome ~ condition + ATI + age,
#      plus a test of the condition x covariate interactions
#   3. Second-coder reliability of the story key content coding:
#      creates a blinded sheet for a second coder (stratified random sample of
#      20 chapters per chapter number) and computes agreement once it is filled.
#   4. Qualitative coding of the Part 2 comments: counts per code and condition
#   5. Internal consistency of the four comprehension items (KR-20) and the
#      Spearman correlation between focused attention and comprehension
#   6. Item-level mixed logistic model of comprehension: correct ~ condition + item
#      + (1 | participant), and a likelihood-ratio test of condition x item
#
# Input : 03_derived_data/scrollwise_analysis_data.rds
#         03_derived_data/story_chapters_key.csv
#         04_manual_coding/story_key_content_coding_sheet - manual (v2).xlsx
#         04_manual_coding/story_second_coder_sheet.xlsx  (filled in by the 2nd coder)
#         04_manual_coding/comments_coding_sheet.xlsx      (codes checked by the researcher)
# Output: 05_output/tables/07_*.csv (incl. 07_comprehension_reliability_and_FA.csv,
#         07_comprehension_item_glmm.csv), 05_output/tables/07_summary.txt
# The script only uses ASCII characters; Chinese file/column names are written
# as \u escapes.
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
d <- readRDS(file.path(DER, "scrollwise_analysis_data.rds"))
d$cond <- factor(d$condition, levels = c("didactic", "narrative"))  # coefficient = narrative - didactic
isN <- d$condition == "narrative"; isD <- d$condition == "didactic"
summ <- character(0)
say <- function(...) { s <- paste0(...); summ <<- c(summ, s); cat(s, "\n") }
f2 <- function(x) sprintf("%.2f", x); f3 <- function(x) sprintf("%.3f", x)
outcomes <- c(FA = "Focused attention", PP = "Perceived personalisation", ENJ = "Perceived enjoyment",
              INT = "Intention to use again", TS = "Narrative transportation")

# ---- 1. Bayes factors ----------------------------------------------------------------
# BF10 = integral of the noncentral-t likelihood over a Cauchy(0, r) prior on delta,
# divided by the central-t likelihood (Student t statistic, as in BayesFactor::ttestBF).
jzs_bf <- function(x, y, r, side = c("two", "plus")) {
  side <- match.arg(side)
  n1 <- length(x); n2 <- length(y); nu <- n1 + n2 - 2
  t <- unname(t.test(x, y, var.equal = TRUE)$statistic)
  ne <- sqrt(n1 * n2 / (n1 + n2))
  f <- function(dl) dt(t, nu, ncp = dl * ne) * dcauchy(dl, 0, r)
  num <- if (side == "two") {
    integrate(f, -Inf, 0, rel.tol = 1e-10)$value + integrate(f, 0, Inf, rel.tol = 1e-10)$value
  } else {
    2 * integrate(f, 0, Inf, rel.tol = 1e-10)$value
  }
  c(t = t, bf = num / dt(t, nu))
}
bf <- do.call(rbind, lapply(names(outcomes), function(v) {
  x <- d[[v]][isN]; y <- d[[v]][isD]
  a <- jzs_bf(x, y, sqrt(2) / 2); b <- jzs_bf(x, y, 1); c <- jzs_bf(x, y, sqrt(2))
  p <- jzs_bf(x, y, sqrt(2) / 2, "plus")
  data.frame(outcome = outcomes[[v]], variable = v, student_t = a[["t"]],
             BF10_r0.707 = a[["bf"]], BF01_r0.707 = 1 / a[["bf"]],
             BF10_r1 = b[["bf"]], BF10_r1.414 = c[["bf"]],
             BFplus0_r0.707 = p[["bf"]], BF0plus_r0.707 = 1 / p[["bf"]])
}))
write.csv(bf, file.path(TAB, "07_bayes_factors.csv"), row.names = FALSE)
say("BAYES FACTORS (JZS, Cauchy prior on delta; Student t)")
for (i in seq_len(nrow(bf))) with(bf[i, ], say(variable, ": t = ", f2(student_t),
  "; BF10 (r=.707) = ", f3(BF10_r0.707), " (BF01 = ", f2(BF01_r0.707), "); BF10 r=1: ", f3(BF10_r1),
  "; r=1.414: ", f3(BF10_r1.414), "; one-sided BF+0 (r=.707) = ", f3(BFplus0_r0.707), " (BF0+ = ", f2(BF0plus_r0.707), ")"))

# ---- 2. ANCOVA -------------------------------------------------------------------------
anc <- do.call(rbind, lapply(names(outcomes), function(v) {
  m  <- lm(as.formula(paste(v, "~ cond + ATI + age")), data = d)
  mi <- lm(as.formula(paste(v, "~ cond * ATI + cond * age")), data = d)
  cf <- summary(m)$coefficients; ci <- confint(m)
  it <- anova(m, mi)
  sp <- sqrt(((sum(isN) - 1) * var(d[[v]][isN]) + (sum(isD) - 1) * var(d[[v]][isD])) / (nrow(d) - 2))
  # diagnostics: residual normality, Koenker-Breusch-Pagan test, Cook's distance, HC3 robust SE
  e <- resid(m); X <- model.matrix(m); h <- hatvalues(m); cd <- cooks.distance(m)
  u <- e^2; bp_stat <- nobs(m) * summary(lm(u ~ X[, -1]))$r.squared
  XtXi <- solve(crossprod(X)); V3 <- XtXi %*% crossprod(X * (e / (1 - h))) %*% XtXi
  se3 <- sqrt(V3["condnarrative", "condnarrative"])
  p3 <- 2 * pt(abs(coef(m)[["condnarrative"]] / se3), m$df.residual, lower.tail = FALSE)
  ci_i <- confint(mi); cf_i <- coef(mi)
  data.frame(outcome = outcomes[[v]], variable = v, n = nobs(m),
             adj_diff = cf["condnarrative", "Estimate"], ci95_low = ci["condnarrative", 1], ci95_high = ci["condnarrative", 2],
             t = cf["condnarrative", "t value"], df = m$df.residual, p = cf["condnarrative", "Pr(>|t|)"],
             adj_diff_in_pooled_sd = cf["condnarrative", "Estimate"] / sp,
             b_ATI = cf["ATI", "Estimate"], p_ATI = cf["ATI", "Pr(>|t|)"],
             b_age = cf["age", "Estimate"], p_age = cf["age", "Pr(>|t|)"],
             r2 = summary(m)$r.squared,
             interaction_F = it$F[2], interaction_df1 = it$Df[2], interaction_df2 = it$Res.Df[2], interaction_p = it[["Pr(>F)"]][2],
             b_cond_x_ATI = cf_i[["condnarrative:ATI"]], ci_cond_x_ATI_low = ci_i["condnarrative:ATI", 1], ci_cond_x_ATI_high = ci_i["condnarrative:ATI", 2],
             b_cond_x_age = cf_i[["condnarrative:age"]], ci_cond_x_age_low = ci_i["condnarrative:age", 1], ci_cond_x_age_high = ci_i["condnarrative:age", 2],
             shapiro_resid_p = shapiro.test(e)$p.value,
             breusch_pagan_koenker = bp_stat, breusch_pagan_p = pchisq(bp_stat, ncol(X) - 1, lower.tail = FALSE),
             max_cooks_d = max(cd), n_cooks_d_above_4_over_n = sum(cd > 4 / nobs(m)),
             hc3_se = se3, hc3_p = p3)
}))
write.csv(anc, file.path(TAB, "07_ancova.csv"), row.names = FALSE)
say("ANCOVA: outcome ~ condition + ATI + age (narrative - didactic, adjusted)")
for (i in seq_len(nrow(anc))) with(anc[i, ], say(variable, ": adj. diff = ", f2(adj_diff), " [", f2(ci95_low), ", ", f2(ci95_high),
  "], t(", df, ") = ", f2(t), ", p = ", fmt_p(p), "; d(adj) = ", f2(adj_diff_in_pooled_sd), "; ATI b = ", f2(b_ATI), " (p = ", fmt_p(p_ATI),
  "), age b = ", f3(b_age), " (p = ", fmt_p(p_age), "); R2 = ", f3(r2),
  "; condition x covariate interactions F(", interaction_df1, ", ", interaction_df2, ") = ", f2(interaction_F), ", p = ", fmt_p(interaction_p),
  "; cond x ATI b = ", f2(b_cond_x_ATI), " [", f2(ci_cond_x_ATI_low), ", ", f2(ci_cond_x_ATI_high), "], cond x age b = ", f3(b_cond_x_age),
  " [", f3(ci_cond_x_age_low), ", ", f3(ci_cond_x_age_high), "]; residuals Shapiro p = ", fmt_p(shapiro_resid_p),
  "; Breusch-Pagan (Koenker) = ", f2(breusch_pagan_koenker), ", p = ", fmt_p(breusch_pagan_p), "; max Cook's D = ", f3(max_cooks_d),
  " (", n_cooks_d_above_4_over_n, " cases > 4/n); HC3 p = ", fmt_p(hc3_p)))

# ---- 3. second-coder reliability ----------------------------------------------------------
agree_stats <- function(a, b) {
  ok <- !is.na(a) & !is.na(b); a <- a[ok]; b <- b[ok]; n <- length(a)
  po <- mean(a == b); p1a <- mean(a == 1); p1b <- mean(b == 1)
  pe <- p1a * p1b + (1 - p1a) * (1 - p1b)
  kappa <- if (pe < 1) (po - pe) / (1 - pe) else NA_real_
  pi1 <- (p1a + p1b) / 2; pe_ac1 <- 2 * pi1 * (1 - pi1)
  c(n = n, both_1 = sum(a == 1 & b == 1), both_0 = sum(a == 0 & b == 0),
    a1_b0 = sum(a == 1 & b == 0), a0_b1 = sum(a == 0 & b == 1),
    percent_agreement = 100 * po, cohen_kappa = kappa, PABAK = 2 * po - 1,
    gwet_AC1 = (po - pe_ac1) / (1 - pe_ac1))
}
st <- as.data.frame(read_excel(file.path(COD, "story_key_content_coding_sheet - manual (v2).xlsx"), sheet = "coding"))
el_col <- grep("^elements_final", names(st), value = TRUE)
parse_el <- function(s) { kv <- strsplit(strsplit(s, ";\\s*")[[1]], "="); setNames(vapply(kv, `[`, "", 2), vapply(kv, `[`, "", 1)) }

sc_file <- file.path(COD, "story_second_coder_sheet.xlsx")
sc_key  <- file.path(DER, "story_second_coder_key.csv")
returned_file <- file.path(COD, "ScrollWise_second_coder_sheet_VV.xlsx")  # returned by V. Vallesi on 9 Nov 2026, kept unchanged
if (!file.exists(sc_file) && !file.exists(returned_file)) {
  set.seed(20261107)
  pick <- unlist(lapply(1:4, function(ch) { ids <- st$chapter_id[st$chapter == ch]; sample(ids, 20) }))
  s <- st[match(pick, st$chapter_id), ]
  s$sc_id <- sprintf("S%02d", seq_len(nrow(s)))
  sheet <- data.frame(sc_id = s$sc_id, chapter = s$chapter, required_key_content = s$required_key_content,
                      story_text = s$story_text, A = NA_character_, B = NA_character_, C = NA_character_,
                      D = NA_character_, E = ifelse(s$chapter == 1, NA_character_, "n/a"),
                      key_content_stated = NA_integer_, note = NA_character_)
  rules <- data.frame(rule = c(
    "Code every element A-E as 1 (expressed in the text), 0 (missing, or only related content) or ? (unsure). Element E exists only in chapter 1.",
    "key_content_stated = 1 only if every element of the chapter is 1; 0 if any element is 0.",
    "Wording does not matter: synonyms, paraphrases, concrete examples and points spread over several sentences are accepted.",
    "Related content is not the required point. Do not fill in missing reasoning. Where the prompt lists alternatives with 'or', one is enough. A reversed or wrong statement counts as missing. Story quality does not change the code.",
    "Do not look at the researcher's coding sheet while coding.",
    "Ch1: (A) one trusted source; (B) a clear reason for the check; (C) a set stopping point (timer, minutes, one-article limit); (D) the character saves or notes one useful ACTION from the reading (action, actionable insight, step, task, tip, or information explicitly kept 'to act on') and then stops; if the action is clearly taken from the reading within a check that has a set stopping point, the end may be given by that stopping point. Not (D): only reading, finding or saving information or an article; only 'considering' a next action; an unrelated activity such as tea or a walk; just closing the app. (E) repeated or constant checking, or reading until the worry eases, keeps the worry going.",
    "Ch2: (A) night filter, silent mode and timer as help or precautions; (B) upsetting or exciting content keeps the mind alert, awake or wired; (C) an explicit link to sleep (sleep, falling asleep, drifting off, winding down for sleep, lying awake); a racing heart alone is not enough; (D) the time limit is set and the content still has this effect.",
    "Ch3: (A) an exact time; (B) where the phone goes (out of reach); (C) a specific replacement activity; (D) the story makes clear that the specific arrangement reduces guessing, last-minute decisions or difficulty in tired moments. A sentence rejecting vague plans is not required, but listing A-C alone is not enough.",
    "Ch4: (A) seeing the app icon or a push alert triggers automatic or unthinking opening; (B) the app is moved off the home screen; (C) nonessential push alerts are turned off; (D) a comparison: this targets the habit more directly than following calmer accounts OR only tracking screen time (one alternative is enough). Saying the change targets the habit 'directly' is not a comparison; a comparison with willpower is not the required comparison."))
  write_xlsx(list(coding = sheet, rules = rules), sc_file)
  write.csv(data.frame(sc_id = s$sc_id, chapter_id = s$chapter_id), sc_key, row.names = FALSE)
  message("Created ", sc_file, " (", nrow(sheet), " chapters) - give it to the second coder.")
}
# The returned sheet of the second coder (if present) is used; otherwise the blank sheet.
# Element codes: "1", "0" or "?". The second coder's chapter code is derived from the
# elements in the same way as for the researcher: 0 if any element is 0, 1 if all
# elements are 1, "?" if no element is 0 but at least one is "?", NA if not coded.
# "?" is counted and reported separately; agreement statistics use the chapters/elements
# that both coders coded as 0 or 1 (agreement before discussion).
second_coder_agreement <- function(sc, st, key) {
  sc$chapter_id <- key$chapter_id[match(sc$sc_id, key$sc_id)]
  if (anyNA(sc$chapter_id)) stop("Some sc_id values are not in the second-coder key file.")
  ref <- st[match(sc$chapter_id, st$chapter_id), ]
  els <- c("A", "B", "C", "D", "E")
  need <- function(ch) if (ch == "1") els else els[1:4]
  clean <- function(x) { x <- trimws(as.character(x)); x[x %in% c("", "n/a", "NA")] <- NA; sub("\\.0+$", "", x) }
  for (e in els) sc[[e]] <- clean(sc[[e]])
  bad <- unlist(lapply(els, function(e) setdiff(unique(na.omit(sc[[e]])), c("0", "1", "?"))))
  if (length(bad)) stop("Unexpected codes in the second-coder sheet: ", paste(unique(bad), collapse = ", "))
  sc$code2 <- vapply(seq_len(nrow(sc)), function(i) {
    v <- unlist(sc[i, need(as.character(sc$chapter[i]))])
    if (any(v == "0", na.rm = TRUE)) "0" else if (all(v == "1", na.rm = FALSE) && !anyNA(v)) "1"
    else if (any(v == "?", na.rm = TRUE)) "?" else NA_character_
  }, character(1))
  ra <- t(vapply(ref[[el_col]], function(z) { v <- parse_el(z); unname(v[els]) }, character(5)))
  colnames(ra) <- els
  as01 <- function(x) suppressWarnings(as.integer(ifelse(x %in% c("0", "1"), x, NA)))
  rows <- list(data.frame(level = "chapter (all)", t(agree_stats(as01(ref$key_content_stated), as01(sc$code2)))))
  for (ch in 1:4) {
    w <- as.character(sc$chapter) == as.character(ch)
    rows[[length(rows) + 1]] <- data.frame(level = paste0("chapter ", ch),
      t(agree_stats(as01(ref$key_content_stated[w]), as01(sc$code2[w]))))
  }
  for (e in els) rows[[length(rows) + 1]] <- data.frame(level = paste0("element ", e), t(agree_stats(as01(ra[, e]), as01(sc[[e]]))))
  rel <- do.call(rbind, rows)
  counts <- data.frame(
    chapters_in_sheet = nrow(sc), chapters_coded_0_or_1 = sum(sc$code2 %in% c("0", "1")),
    chapters_unresolved = sum(sc$code2 %in% "?", na.rm = TRUE), chapters_not_coded = sum(is.na(sc$code2)),
    elements_unresolved = sum(unlist(lapply(els, function(e) sum(sc[[e]] %in% "?")))),
    core_chapters_coded = sum(sc$code2 %in% c("0", "1", "?") & sc$priority %in% "core"))
  comp <- data.frame(sc_id = sc$sc_id, chapter_id = sc$chapter_id, chapter = sc$chapter,
                     priority = if ("priority" %in% names(sc)) sc$priority else NA,
                     researcher = as.character(ref$key_content_stated), second_coder = sc$code2,
                     researcher_elements = ref[[el_col]],
                     second_coder_elements = apply(sc[, els], 1, function(v) paste(paste0(els, "=", ifelse(is.na(v), "-", v)), collapse = "; ")),
                     second_coder_note = if ("note" %in% names(sc)) sc$note else NA)
  comp$status <- ifelse(is.na(comp$second_coder), "not coded",
                 ifelse(comp$second_coder == "?", "unresolved (second coder)",
                 ifelse(comp$second_coder == comp$researcher, "agree", "disagree")))
  list(rel = rel, counts = counts, comparison = comp)
}
sc_use <- if (file.exists(returned_file)) returned_file else sc_file
sc <- as.data.frame(read_excel(sc_use, sheet = "coding", col_types = "text"))
sc_key_df <- read.csv(sc_key, colClasses = "character")
filled <- any(!is.na(unlist(sc[, intersect(c("A", "B", "C", "D"), names(sc))])))
if (!filled) {
  say("SECOND CODER: sheet not filled in yet (", sc_use, ") - agreement not computed.")
} else {
  res <- second_coder_agreement(sc, st, sc_key_df)
  write.csv(res$rel, file.path(TAB, "07_second_coder_agreement.csv"), row.names = FALSE)
  write.csv(res$counts, file.path(TAB, "07_second_coder_counts.csv"), row.names = FALSE)
  write.csv(res$comparison, file.path(TAB, "07_second_coder_comparison_for_discussion.csv"), row.names = FALSE)
  with(res$counts, say("SECOND CODER (", basename(sc_use), "): ", chapters_coded_0_or_1, " of ", chapters_in_sheet,
    " chapters coded 0/1, ", chapters_unresolved, " unresolved (?), ", chapters_not_coded, " not coded; ", elements_unresolved, " element codes '?'"))
  say("Agreement before discussion (researcher vs second coder; only chapters/elements coded 0 or 1 by both):")
  for (i in seq_len(nrow(res$rel))) with(res$rel[i, ], say("  ", level, ": n = ", n, ", agreement = ", sprintf("%.1f", percent_agreement),
    "%, kappa = ", f2(cohen_kappa), ", PABAK = ", f2(PABAK), ", AC1 = ", f2(gwet_AC1),
    " (both 1: ", both_1, ", both 0: ", both_0, ", researcher 1/second 0: ", a1_b0, ", researcher 0/second 1: ", a0_b1, ")"))
}

# Reference only: AI assessments of the key content (Claude, ChatGPT), made after the researcher's first
# coding and with the same rules, i.e. before two rules were clarified in the discussion with the second
# coder. The comparison is with the researcher's ORIGINAL codes (manual v2, before the discussion), which
# used the same rules. Used as a check, not as codes; NOT a reliability estimate.
ai_file <- list.files(COD, pattern = "\u4e2d\u6587\u7ffb\u8bd1\\.xlsx$", recursive = TRUE, full.names = TRUE)
ai_file <- ai_file[!grepl("\u526f\u672c", ai_file)]
if (length(ai_file) == 1) {
  ai <- as.data.frame(read_excel(ai_file, sheet = 1))
  id_col <- names(ai)[1]
  cl_col <- grep("^Claude AI", names(ai), value = TRUE)
  gp_col <- grep("^ChatGPT\u6253\u5206$", names(ai), value = TRUE)
  m <- match(st$chapter_id, ai[[id_col]])
  aiag <- rbind(
    data.frame(comparison = "researcher original vs Claude assessment (rules before the discussion)", t(agree_stats(st$key_content_stated, as.integer(ai[[cl_col]][m])))),
    data.frame(comparison = "researcher original vs ChatGPT assessment (rules before the discussion)", t(agree_stats(st$key_content_stated, as.integer(ai[[gp_col]][m])))),
    data.frame(comparison = "Claude vs ChatGPT assessments (rules before the discussion)", t(agree_stats(as.integer(ai[[cl_col]][m]), as.integer(ai[[gp_col]][m])))))
  write.csv(aiag, file.path(TAB, "07_ai_assessment_agreement_REFERENCE_ONLY.csv"), row.names = FALSE)
  say("REFERENCE ONLY (not a reliability estimate): agreement with the AI assessments made after the researcher's first coding")
  for (i in seq_len(nrow(aiag))) with(aiag[i, ], say(comparison, ": n = ", n, ", agreement = ", sprintf("%.1f", percent_agreement),
    "%, kappa = ", f2(cohen_kappa)))
}

# ---- 4. comments --------------------------------------------------------------------------
cm_file <- file.path(COD, "comments_coding_sheet.xlsx")
if (file.exists(cm_file)) {
  cm <- as.data.frame(read_excel(cm_file, sheet = "coding"))
  cb <- as.data.frame(read_excel(cm_file, sheet = "codebook"))
  codes <- strsplit(ifelse(is.na(cm$codes), "", cm$codes), ";\\s*")
  long <- data.frame(study_id = rep(cm$study_id, lengths(codes)), condition = rep(cm$condition, lengths(codes)),
                     code = unlist(codes))
  long <- long[long$code != "", ]
  bad <- setdiff(unique(long$code), cb$code)
  if (length(bad)) stop("Codes not in the codebook: ", paste(bad, collapse = ", "))
  nN <- sum(isN); nD <- sum(isD)
  ccount <- do.call(rbind, lapply(cb$code, function(k) {
    w <- long[long$code == k, ]
    data.frame(code = k, label = cb$label[cb$code == k],
               narrative = length(unique(w$study_id[w$condition == "narrative"])),
               didactic = length(unique(w$study_id[w$condition == "didactic"])),
               total = length(unique(w$study_id)))
  }))
  substantive <- cm$study_id[!is.na(cm$codes) & cm$codes != "" & cm$codes != "NONE"]
  write.csv(ccount, file.path(TAB, "07_comment_codes.csv"), row.names = FALSE)
  say("COMMENTS: ", sum(!is.na(cm$comment) & trimws(cm$comment) != ""), " non-empty, ", length(substantive),
      " with content (", sum(cm$condition[cm$study_id %in% substantive] == "narrative"), " narrative, ",
      sum(cm$condition[cm$study_id %in% substantive] == "didactic"), " didactic); participants per code:")
  for (i in seq_len(nrow(ccount))) with(ccount[i, ], say("  ", code, " (", label, "): N ", narrative, ", D ", didactic, ", total ", total))
} else {
  say("COMMENTS: coding sheet not found (", cm_file, ").")
}

# ---- 5. Comprehension items: KR-20 and relation to focused attention ----------------
qv <- paste0("comp_q", 1:4, "_correct")
kr20 <- function(x) {
  x <- x[stats::complete.cases(x), , drop = FALSE]; k <- ncol(x); p <- colMeans(x)
  k / (k - 1) * (1 - sum(p * (1 - p)) / stats::var(rowSums(x)))
}
spear <- function(a, b) {
  ct <- suppressWarnings(stats::cor.test(a, b, method = "spearman", exact = FALSE))
  c(rho = unname(ct$estimate), p = ct$p.value, n = sum(stats::complete.cases(a, b)))
}
compsum <- rowSums(d[, qv])
rel <- data.frame(
  group = c("all", "narrative", "didactic"),
  n = c(nrow(d), sum(isN), sum(isD)),
  kr20 = c(kr20(d[, qv]), kr20(d[isN, qv]), kr20(d[isD, qv])),
  rho_FA_comprehension = NA_real_, p_rho = NA_real_)
for (i in 1:3) {
  w <- switch(rel$group[i], all = rep(TRUE, nrow(d)), narrative = isN, didactic = isD)
  r <- spear(d$FA[w], compsum[w]); rel$rho_FA_comprehension[i] <- r["rho"]; rel$p_rho[i] <- r["p"]
}
write.csv(rel, file.path(TAB, "07_comprehension_reliability_and_FA.csv"), row.names = FALSE)
ic <- stats::cor(d[, qv], use = "pairwise.complete.obs")
say("COMPREHENSION ITEMS (post hoc): KR-20 all = ", f2(rel$kr20[1]), ", narrative = ", f2(rel$kr20[2]),
    ", didactic = ", f2(rel$kr20[3]))
say("  inter-item correlations (phi): ", paste(apply(which(upper.tri(ic), arr.ind = TRUE), 1, function(ij)
    paste0("Q", ij[1], "-Q", ij[2], " ", f2(ic[ij[1], ij[2]]))), collapse = "; "))
say("  FA vs number correct (Spearman): all rho = ", f3(rel$rho_FA_comprehension[1]), " (p = ", f3(rel$p_rho[1]),
    "), narrative rho = ", f3(rel$rho_FA_comprehension[2]), " (p = ", f3(rel$p_rho[2]),
    "), didactic rho = ", f3(rel$rho_FA_comprehension[3]), " (p = ", f3(rel$p_rho[3]), ")")

# ---- 6. Item-level mixed logistic model of comprehension (post hoc) ---------------
if (!requireNamespace("lme4", quietly = TRUE)) install.packages("lme4")
suppressPackageStartupMessages(library(lme4))
il <- do.call(rbind, lapply(1:4, function(q) data.frame(study_id = d$study_id, cond = d$cond,
                                                        item = factor(paste0("Q", q)),
                                                        correct = d[[paste0("comp_q", q, "_correct")]])))
il <- il[!is.na(il$correct), ]
gc <- glmerControl(optimizer = "bobyqa", optCtrl = list(maxfun = 2e5))
gm1 <- glmer(correct ~ cond + item + (1 | study_id), data = il, family = binomial, control = gc)
gm0 <- glmer(correct ~ item + (1 | study_id), data = il, family = binomial, control = gc)
gm2 <- glmer(correct ~ cond * item + (1 | study_id), data = il, family = binomial, control = gc)
lr_c <- anova(gm0, gm1); lr_i <- anova(gm1, gm2)
b <- fixef(gm1)["condnarrative"]; ciw <- confint(gm1, parm = "condnarrative", method = "Wald")
pz <- summary(gm1)$coefficients["condnarrative", "Pr(>|z|)"]
glmm_items <- data.frame(
  n_responses = nrow(il), n_participants = length(unique(il$study_id)),
  OR_narrative = exp(b), OR_lo = exp(ciw[1]), OR_hi = exp(ciw[2]), p_wald = pz,
  LRT_condition_chisq = lr_c$Chisq[2], LRT_condition_df = lr_c$Df[2], LRT_condition_p = lr_c$`Pr(>Chisq)`[2],
  LRT_interaction_chisq = lr_i$Chisq[2], LRT_interaction_df = lr_i$Df[2], LRT_interaction_p = lr_i$`Pr(>Chisq)`[2],
  sd_participant = as.data.frame(VarCorr(gm1))$sdcor[1], singular = isSingular(gm1),
  convergence = paste(c(gm1@optinfo$conv$lme4$messages, gm2@optinfo$conv$lme4$messages), collapse = " | "))
write.csv(glmm_items, file.path(TAB, "07_comprehension_item_glmm.csv"), row.names = FALSE)
with(glmm_items, {
  say("COMPREHENSION ITEM-LEVEL GLMM (post hoc): correct ~ condition + item + (1 | participant), ",
      n_responses, " responses of ", n_participants, " participants")
  say("  narrative vs didactic: OR = ", f2(OR_narrative), " [", f2(OR_lo), ", ", f2(OR_hi), "], Wald p = ", f3(p_wald),
      "; LRT chi2(", LRT_condition_df, ") = ", f2(LRT_condition_chisq), ", p = ", f3(LRT_condition_p))
  say("  condition x item: LRT chi2(", LRT_interaction_df, ") = ", f2(LRT_interaction_chisq), ", p = ", f3(LRT_interaction_p),
      "; participant SD = ", f2(sd_participant), ", singular = ", singular,
      ifelse(nchar(convergence) > 0, paste0(", convergence: ", convergence), ", converged"))
})

writeLines(summ, file.path(TAB, "07_summary.txt"))
message("Done: 07_additional_posthoc.R")
