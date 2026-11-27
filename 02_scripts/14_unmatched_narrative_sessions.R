# =============================================================================
# ScrollWise - 14 why completed Narrative app sessions are not in the analysis sample
# Read-only check: runs the import and matching part of script 01 (up to the analysis sample) in a
# separate environment, writes nothing except 05_output/tables/14_unmatched_narrative_sessions.csv.
# No Prolific IDs are written (only the app ID prefix and the app completion code).
# =============================================================================
ex <- parse(file.path("02_scripts", "01_import_and_match.R"), keep.source = TRUE)
lines <- vapply(attr(ex, "srcref"), function(s) s[1], integer(1))
stop_line <- grep("^# ---- 5\\. Exclusions", readLines(file.path("02_scripts", "01_import_and_match.R")))
env <- new.env()
for (i in which(lines < stop_line)) eval(ex[[i]], envir = env)
env$prol <- read.csv(file.path(RAW, "prolific_demographic_export.csv"), check.names = FALSE, colClasses = "character", na.strings = "")
env$prol$pid <- clean_pid(env$prol[["Participant id"]])
with(env, {
  un <- app[app$condition == "narrative" & app$completed & !(app$mc_id %in% analysis$mc_id), ]
  p1_sub <- p1[!p1$is_test & !is.na(p1$p1_submitdate), ]
  out <- do.call(rbind, lapply(seq_len(nrow(un)), function(i) {
    a <- un[i, ]
    p2_any <- p2[p2$code == a$code & a$code != "", ]                  # Part 2 records with this app code
    near <- p2_ok$code[nchar(p2_ok$code) == 6 & nchar(a$code) == 6 &
                       vapply(p2_ok$code, function(z) sum(strsplit(z, "")[[1]] != strsplit(a$code, "")[[1]]) == 1, logical(1))]
    near_ids <- p2_ok$pid[p2_ok$code %in% near]
    pro_ids <- prol$pid[trimws(prol[["Completion code"]]) %in% a$code]   # code entered on Prolific
    pid <- if (nrow(p2_any)) p2_any$pid[1] else if (length(near_ids)) near_ids[1] else if (length(pro_ids)) pro_ids[1] else NA
    data.frame(
      app_id_prefix = substr(a$mc_id, 1, 8), app_code = a$code,
      part2_record_with_this_code = nrow(p2_any) > 0,
      part2_with_this_code_submitted = any(!is.na(p2_any$p2_submitdate)),
      part2_code_one_digit_off = length(near) > 0,
      code_entered_on_prolific = length(pro_ids) > 0,
      linked_via = if (nrow(p2_any)) "Part 2 code" else if (length(near_ids)) "Part 2 code (one digit off)" else if (length(pro_ids)) "Prolific completion code" else "not linked",
      linked_part1_any_record = if (is.na(pid)) NA else pid %in% p1$pid[!p1$is_test],
      linked_part1_submitted = if (is.na(pid)) NA else pid %in% p1_sub$pid,
      linked_part1_eligible = if (is.na(pid)) NA else pid %in% p1_ok$pid,
      linked_part2_submitted = if (is.na(pid)) NA else pid %in% p2_ok$pid)
  }))
  out <- out[order(out$app_code), ]
  write.csv(out, file.path(TAB, "14_unmatched_narrative_sessions.csv"), row.names = FALSE)
  print(out)
  cat("Completed Narrative sessions not in the analysis sample:", nrow(un), "\n")
})
