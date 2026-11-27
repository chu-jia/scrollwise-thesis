# =============================================================================
# ScrollWise analysis - 01 import, clean and match the three data sources
#
# Input  (01_raw_data, never modified):
#   limesurvey_part1_197999_responses.csv   LimeSurvey Part 1 (all responses)
#   limesurvey_part2_538823_responses.csv   LimeSurvey Part 2 (all responses)
#   mobilecoach_analytics_export.zip        MobileCoach analytics export
#   prolific_demographic_export.csv         Prolific submissions + demographics
# Output (03_derived_data):
#   KEY_prolific_to_study_id_DO_NOT_SHARE.csv   link Prolific ID <-> study ID
#   matched_identifiable.rds                    full matched data (contains IDs)
#   app_sessions.rds                            all app sessions (no Prolific IDs)
# Output (05_output/tables):
#   01_flow_counts.csv, 01_exclusions_by_reason.csv,
#   01_randomised_not_analysed_by_condition.csv, 01_data_checks.txt
#
# Rules: preregistration (OSF), section "Data exclusion and data handling".
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
log_lines <- c()
note <- function(...) { msg <- paste0(...); message(msg); log_lines <<- c(log_lines, msg) }

# ---- 1. LimeSurvey Part 1 -------------------------------------------------------
p1_raw <- read_limesurvey(file.path(RAW, "limesurvey_part1_197999_responses.csv"))
expect_header(p1_raw, 1,  "Response ID")
expect_header(p1_raw, 2,  "Date submitted")
expect_header(p1_raw, 9,  "Study information")
expect_header(p1_raw, 11, "Do you agree to take part")
expect_header(p1_raw, 12, "Please enter your Prolific ID")
expect_header(p1_raw, 13, "How old are you")
expect_header(p1_raw, 14, "What is your gender")
expect_header(p1_raw, 15, "Which smartphone")
expect_header(p1_raw, 16, "In the following questionnaire")
expect_header(p1_raw, 26, "Total time")
p1 <- p1_raw
names(p1)[1:26] <- c("p1_response_id", "p1_submitdate", "p1_lastpage", "p1_language",
                     "p1_seed", "p1_startdate", "p1_datestamp", "p1_quota",
                     "INFO", "CONSENTTXT", "CONSENT", "PROLIFICID", "AGE", "GENDER",
                     "PHONE", paste0("ATI", 1:9), "START", "p1_total_time_s")
p1$pid <- clean_pid(p1$PROLIFICID)
p1$p1_response_id <- as.integer(p1$p1_response_id)
note("Part 1: ", nrow(p1), " records, ", sum(!is.na(p1$p1_submitdate)), " submitted.")

# Internal test records (created before the pilot on 3 November 2026).
p1$is_test <- !is.na(p1$p1_startdate) & p1$p1_startdate < "2026-11-03"
note("Part 1 internal test records removed: ", sum(p1$is_test),
     " (response IDs ", paste(p1$p1_response_id[p1$is_test], collapse = ", "), ").")

p1_complete <- p1[!p1$is_test & !is.na(p1$p1_submitdate), ]
p1_complete$consent_yes <- p1_complete$CONSENT %in% "Yes, I agree to take part"
p1_complete$eligible_phone <- p1_complete$PHONE %in% c("iPhone (iOS)", "Android")
note("Part 1 submitted, consent not given: ", sum(!p1_complete$consent_yes))
note("Part 1 submitted with consent but no iPhone/Android: ",
     sum(p1_complete$consent_yes & !p1_complete$eligible_phone))
p1_ok <- p1_complete[p1_complete$consent_yes & p1_complete$eligible_phone & p1_complete$pid != "", ]

# Duplicates: keep the first complete submission (earliest submit date; if two
# submit dates are identical, the lower response ID).
p1_ok <- p1_ok[order(p1_ok$pid, p1_ok$p1_submitdate, p1_ok$p1_response_id), ]
dup1 <- duplicated(p1_ok$pid)
note("Part 1 duplicate complete submissions dropped (later ones): ", sum(dup1),
     " (", length(unique(p1_ok$pid[dup1])), " Prolific IDs).")
p1_ok <- p1_ok[!dup1, ]
note("Part 1 eligible, consenting, complete, unique Prolific IDs: ", nrow(p1_ok))

# ---- 2. LimeSurvey Part 2 -------------------------------------------------------
p2_raw <- read_limesurvey(file.path(RAW, "limesurvey_part2_538823_responses.csv"))
expect_header(p2_raw, 9,  "Please enter your Prolific ID")
expect_header(p2_raw, 10, "Please enter the 6-digit completion code")
expect_header(p2_raw, 11, "How much do you agree with the following statements? [I lost myself")
expect_header(p2_raw, 15, "Please indicate how much you agree with the following statements about the ScrollWise coach")
expect_header(p2_raw, 18, "Please think about the text you read")
expect_header(p2_raw, 22, "Which description best matches")
expect_header(p2_raw, 23, "Please indicate how much you agree with the following statements. [I found")
expect_header(p2_raw, 26, "Imagine ScrollWise were available")
expect_header(p2_raw, 29, "Is there anything else")
expect_header(p2_raw, 30, "Total time")
p2 <- p2_raw
names(p2)[1:30] <- c("p2_response_id", "p2_submitdate", "p2_lastpage", "p2_language",
                     "p2_seed", "p2_startdate", "p2_datestamp", "p2_quota",
                     "PROLIFICID2", "CODE", "FA1", "FA2", "FA3", "FAMEAN_limesurvey",
                     "PP1", "PP2", "PP3", "TS1", "TS2", "TS3", "TS4", "MANIP",
                     "ENJ1", "ENJ2", "ENJ3", "INT1", "INT2", "INT3", "COMMENT",
                     "p2_total_time_s")
p2$pid  <- clean_pid(p2$PROLIFICID2)
p2$code <- trimws(ifelse(is.na(p2$CODE), "", p2$CODE))
p2$p2_response_id <- as.integer(p2$p2_response_id)
note("Part 2: ", nrow(p2), " records, ", sum(!is.na(p2$p2_submitdate)), " submitted.")
p2_ok <- p2[!is.na(p2$p2_submitdate) & p2$pid != "", ]
p2_ok <- p2_ok[order(p2_ok$pid, p2_ok$p2_submitdate, p2_ok$p2_response_id), ]
dup2 <- duplicated(p2_ok$pid)
note("Part 2 duplicate complete submissions dropped: ", sum(dup2))
p2_ok <- p2_ok[!dup2, ]

# ---- 3. MobileCoach ---------------------------------------------------------------
mc_dir <- file.path(tempdir(), "mobilecoach")
unzip(file.path(RAW, "mobilecoach_analytics_export.zip"), exdir = mc_dir)
mc_var  <- read_mc(mc_dir, "variables-table.csv")
mc_info <- read_mc(mc_dir, "basic-participant-information-table.csv")
app <- data.frame(
  mc_id            = mc_var[["Participant ID"]],
  condition        = mc_var[["$arm"]],
  code             = trimws(mc_var[["$completionCode"]]),
  completed        = mc_var[["$interventionCompleted"]] == "true",
  session_start    = ms_to_time(mc_var[["$sessionStartTs"]]),
  chat_start       = ms_to_time(mc_var[["$chatStartTs"]]),
  session_end      = ms_to_time(mc_var[["$chatEndTs"]]),
  comp_q1_correct  = as.integer(mc_var[["$lockMC02"]]),
  comp_q2_correct  = as.integer(mc_var[["$lockMC03"]]),
  comp_q3_correct  = as.integer(mc_var[["$lockMC06"]]),
  comp_q4_correct  = as.integer(mc_var[["$lockMC08"]]),
  chat_entered     = as.integer(mc_var[["$optContinue"]]),
  chat_turns_auto  = as.integer(mc_var[["$optTurns"]]),
  protagonist      = mc_var[["$protagonistName"]],
  genre            = mc_var[["$genrePref"]],
  role             = mc_var[["$narrativeRole"]],
  analogy_domain   = mc_var[["$analogyDomain"]],
  platform         = mc_var[["$platform"]]
)
for (i in 1:10) app[[paste0("chat_entry_", i)]] <- mc_var[[paste0("$optQuestion", i)]]
app$code[app$code == "0" | is.na(app$code)] <- ""
app$app_duration_min <- ifelse(app$completed,
  as.numeric(difftime(app$session_end, app$session_start, units = "mins")), NA)
note("App: ", nrow(app), " sessions (", sum(app$condition == "narrative"), " narrative, ",
     sum(app$condition == "didactic"), " didactic), ", sum(app$completed), " completed.")
dup_code <- unique(app$code[app$code != "" & duplicated(app$code)])
note("App: completion codes shown to more than one session: ", length(dup_code))
if (length(dup_code) > 0) stop("Duplicate app codes found - apply the preregistered timestamp rule by hand.")

# ---- 4. Matching ------------------------------------------------------------------
m <- merge(p2_ok, p1_ok, by = "pid", all.x = TRUE, suffixes = c("", ".p1"))
m$has_p1 <- !is.na(m$p1_response_id)
m$code_matches_app <- m$code %in% app$code[app$code != ""]
# A code entered by more than one Prolific ID needs the timestamp rule.
code_tab <- table(m$code[m$code_matches_app])
if (any(code_tab > 1)) stop("A completion code was entered by more than one Prolific ID: ",
                            paste(names(code_tab)[code_tab > 1], collapse = ", "))
analysis <- merge(m[m$has_p1 & m$code_matches_app, ], app, by = "code")
analysis <- analysis[order(analysis$session_start), ]
note("Analysis sample (Part 1 + app + Part 2, exact code match): ", nrow(analysis),
     " (", sum(analysis$condition == "narrative"), " narrative, ",
     sum(analysis$condition == "didactic"), " didactic).")

# Part 2 must start after the end of the app session (plausibility check only).
analysis$p2_after_app <- as.POSIXct(analysis$p2_startdate, tz = "UTC") >= analysis$session_end
note("Plausibility: Part 2 started after the app session ended for ",
     sum(analysis$p2_after_app, na.rm = TRUE), " of ", nrow(analysis), " participants.",
     " (LimeSurvey time stamps are assumed to be UTC.)")

# ---- 5. Exclusions by reason (Prolific submissions) --------------------------------
prol <- read.csv(file.path(RAW, "prolific_demographic_export.csv"), check.names = FALSE,
                 colClasses = "character", na.strings = "")
prol$pid <- clean_pid(prol[["Participant id"]])
completed_prolific <- prol[prol$Status %in% c("APPROVED", "REJECTED", "AWAITING REVIEW"), ]
reason <- function(id) {
  if (id %in% analysis$pid) return("included")
  in_p1 <- id %in% p1_ok$pid; in_p2 <- id %in% p2_ok$pid
  any_p1 <- id %in% p1$pid
  if (!any_p1 && !(id %in% p2$pid)) return("no Part 1 or Part 2 record")
  if (!in_p1) return("Part 1 not submitted")
  if (!in_p2) return("Part 2 missing or not submitted")
  return("completion code does not match an app record")
}
completed_prolific$reason <- vapply(completed_prolific$pid, reason, "")
excl <- as.data.frame(table(reason = completed_prolific$reason), responseName = "n")
write.csv(excl, file.path(TAB, "01_exclusions_by_reason.csv"), row.names = FALSE)
note("Prolific submissions with status approved/rejected: ", nrow(completed_prolific))
for (i in seq_len(nrow(excl))) note("  ", excl$reason[i], ": ", excl$n[i])

# Randomised in the app but not in the analysis sample, per condition
not_an <- app[!(app$mc_id %in% analysis$mc_id), ]
rnd <- as.data.frame(table(condition = not_an$condition, completed_app = not_an$completed),
                     responseName = "n")
write.csv(rnd, file.path(TAB, "01_randomised_not_analysed_by_condition.csv"), row.names = FALSE)
note("Randomised in the app but not analysed: ", nrow(not_an), " (",
     sum(not_an$condition == "narrative"), " narrative, ",
     sum(not_an$condition == "didactic"), " didactic).")

flow <- data.frame(step = c(
  "Part 1 records (all)", "Part 1 internal test records",
  "Part 1 submitted (excluding tests)", "  of which consent given",
  "  of which eligible (iPhone/Android)", "Part 1 unique Prolific IDs (first complete submission)",
  "App sessions started (randomised)", "App sessions completed",
  "Part 2 records (all)", "Part 2 submitted (unique Prolific IDs)",
  "Analysis sample", "  narrative", "  didactic"),
  n = c(nrow(p1), sum(p1$is_test), nrow(p1_complete), sum(p1_complete$consent_yes),
        sum(p1_complete$consent_yes & p1_complete$eligible_phone), nrow(p1_ok),
        nrow(app), sum(app$completed), nrow(p2), nrow(p2_ok), nrow(analysis),
        sum(analysis$condition == "narrative"), sum(analysis$condition == "didactic")))
write.csv(flow, file.path(TAB, "01_flow_counts.csv"), row.names = FALSE)

# ---- 6. Pseudonymisation ------------------------------------------------------------
analysis$study_id <- sprintf("SW%03d", seq_len(nrow(analysis)))
analysis$pilot <- analysis$session_start < as.POSIXct("2026-11-03 15:00:00", tz = "UTC")
key <- analysis[, c("study_id", "pid", "code", "mc_id")]
write.csv(key, file.path(DER, "KEY_prolific_to_study_id_DO_NOT_SHARE.csv"), row.names = FALSE)
saveRDS(analysis, file.path(DER, "matched_identifiable.rds"))
saveRDS(app, file.path(DER, "app_sessions.rds"))
writeLines(log_lines, file.path(TAB, "01_data_checks.txt"))
note("Done: 01_import_and_match.R")
