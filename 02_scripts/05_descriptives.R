# =============================================================================
# ScrollWise analysis - 05 descriptive results (preregistration:
#   "Manipulation check" and "Other variables (descriptive)")
#
# Input : 03_derived_data/scrollwise_analysis_data.rds
#         04_manual_coding/story_key_content_coding_sheet - final consensus.xlsx (consensus coding, script 13; original independent codes in "manual (v2)")
# Output: 05_output/tables/05_*.csv
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
d <- readRDS(file.path(DER, "scrollwise_analysis_data.rds"))
d$condition <- factor(d$condition, levels = c("narrative", "didactic"))

by_cond <- function(var) {
  f <- function(z) c(n = sum(!is.na(z)), mean = mean(z, na.rm = TRUE), sd = sd(z, na.rm = TRUE),
                     median = median(z, na.rm = TRUE), min = min(z, na.rm = TRUE), max = max(z, na.rm = TRUE))
  r <- rbind(total = f(d[[var]]), narrative = f(d[[var]][d$condition == "narrative"]),
             didactic = f(d[[var]][d$condition == "didactic"]))
  data.frame(variable = var, group = rownames(r), r, row.names = NULL)
}
count_by_cond <- function(var) {
  t <- table(value = d[[var]], condition = d$condition, useNA = "ifany")
  out <- as.data.frame.matrix(t)
  out$total <- rowSums(out)
  out$pct_narrative <- 100 * out$narrative / sum(out$narrative)
  out$pct_didactic  <- 100 * out$didactic  / sum(out$didactic)
  out$pct_total     <- 100 * out$total     / sum(out$total)
  data.frame(variable = var, value = rownames(out), out, row.names = NULL)
}

# ---- sample description -------------------------------------------------------------
write.csv(rbind(by_cond("age"), by_cond("ATI")), file.path(TAB, "05_sample_age_ATI.csv"), row.names = FALSE)
write.csv(rbind(count_by_cond("gender"), count_by_cond("phone"), count_by_cond("pilot")),
          file.path(TAB, "05_sample_gender_phone_pilot.csv"), row.names = FALSE)

# ---- all outcome means by condition ---------------------------------------------------
write.csv(do.call(rbind, lapply(c("FA", "PP", "ENJ", "INT", "TS"), by_cond)),
          file.path(TAB, "05_outcomes_descriptives.csv"), row.names = FALSE)

# ---- manipulation check ----------------------------------------------------------------
write.csv(count_by_cond("manipulation_check"), file.path(TAB, "05_manipulation_check.csv"), row.names = FALSE)

# ---- comprehension questions ------------------------------------------------------------
comp <- do.call(rbind, lapply(1:4, function(q) {
  v <- paste0("comp_q", q, "_correct")
  data.frame(question = q,
             pct_correct_narrative = 100 * mean(d[[v]][d$condition == "narrative"]),
             pct_correct_didactic  = 100 * mean(d[[v]][d$condition == "didactic"]),
             pct_correct_total     = 100 * mean(d[[v]]))
}))
write.csv(comp, file.path(TAB, "05_comprehension_by_question.csv"), row.names = FALSE)
write.csv(by_cond("comp_total_correct"), file.path(TAB, "05_comprehension_total.csv"), row.names = FALSE)

# ---- story choices (narrative only) -------------------------------------------------------
nar <- d[d$condition == "narrative", ]
choices <- do.call(rbind, lapply(c("protagonist", "genre", "role", "analogy_domain"), function(v) {
  t <- table(nar[[v]])
  data.frame(choice = v, value = names(t), n = as.integer(t), pct = 100 * as.integer(t) / sum(t))
}))
write.csv(choices, file.path(TAB, "05_story_choices_narrative.csv"), row.names = FALSE)

# ---- time spent ---------------------------------------------------------------------------
write.csv(rbind(by_cond("p1_duration_min"), by_cond("app_duration_min"), by_cond("p2_duration_min")),
          file.path(TAB, "05_time_spent_minutes.csv"), row.names = FALSE)

# ---- key content in the generated stories ------------------------------------------------
story_file <- file.path(COD, "story_key_content_coding_sheet - final consensus.xlsx")
st <- as.data.frame(read_excel(story_file, sheet = "coding"))
if (anyNA(st$key_content_stated)) {
  warning("Story coding sheet not complete (", sum(is.na(st$key_content_stated)),
          " chapters not coded) - key content table skipped.")
} else {
  kc <- do.call(rbind, lapply(list(all = st, analysis_sample = st[st$in_analysis_sample, ]), function(s) {
    t <- aggregate(key_content_stated ~ chapter, data = s, FUN = function(z) c(n = length(z), stated = sum(z)))
    data.frame(chapter = t$chapter, n = t$key_content_stated[, "n"], stated = t$key_content_stated[, "stated"])
  }))
  kc$set <- sub("\\..*", "", rownames(kc)); rownames(kc) <- NULL
  kc$pct_stated <- 100 * kc$stated / kc$n
  write.csv(kc, file.path(TAB, "05_story_key_content.csv"), row.names = FALSE)
}

# ---- comments (for qualitative description only) -----------------------------------------
cm <- d[!is.na(d$comment) & trimws(d$comment) != "", c("study_id", "condition", "comment")]
write.csv(cm, file.path(DER, "part2_comments_CHECK_FOR_IDENTIFYING_INFO.csv"), row.names = FALSE)
message("Done: 05_descriptives.R")
