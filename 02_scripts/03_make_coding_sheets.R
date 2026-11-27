# =============================================================================
# ScrollWise analysis - 03 create the two manual coding sheets
#
# 1. Valid turns in the optional chat (preregistration: "Valid turns in the
#    optional chat"). One row per chat entry, in random order, WITHOUT the
#    condition and without the study ID, so that the coder is blind where
#    possible. The link entry_id -> study_id is stored separately.
# 2. Required key content in the generated story chapters (preregistration:
#    "Key content in the generated stories"). One row per generated chapter.
#
# Output (04_manual_coding):
#   chat_turns_coding_sheet.xlsx          -> to be filled in by the researcher
#   story_key_content_coding_sheet - manual (v2).xlsx -> final manual coding (not overwritten)
# Output (03_derived_data):
#   chat_entries_key.csv                  entry_id -> study_id (do not open
#                                         before the coding is finished)
# IMPORTANT: the script does not overwrite sheets that already exist, so the
# coding work cannot be lost by re-running it.
# =============================================================================

source(file.path("02_scripts", "00_setup_and_functions.R"))
a   <- readRDS(file.path(DER, "matched_identifiable.rds"))

# ---- 1. chat entries -------------------------------------------------------------
chat_file <- file.path(COD, "chat_turns_coding_sheet.xlsx")
entries <- do.call(rbind, lapply(1:10, function(i) {
  txt <- a[[paste0("chat_entry_", i)]]
  data.frame(study_id = a$study_id, entry_no = i, entry_text = txt)
}))
entries <- entries[!is.na(entries$entry_text) & entries$entry_text != "0", ]
entries <- entries[sample(nrow(entries)), ]
entries$entry_id <- sprintf("E%03d", seq_len(nrow(entries)))

if (!file.exists(chat_file)) {
  sheet <- data.frame(
    entry_id   = entries$entry_id,
    entry_text = entries$entry_text,
    valid_turn = NA_integer_,   # 1 = valid turn, 0 = not valid
    unclear    = NA_integer_,   # 1 = unclear, discuss with second researcher
    note       = NA_character_)
  rules <- data.frame(coding_rules = c(
    "Code every row: valid_turn = 1 or 0.",
    "Valid turn (1): a question or comment about the session content or the app.",
    "Not valid (0): only an acknowledgement (e.g. 'ok', 'thanks'), single characters, random strings or empty input.",
    "If unsure, set unclear = 1 and discuss the case with a second researcher until consensus; then enter the final code in valid_turn.",
    "Do not look up the condition of a participant while coding.",
    "Source: ScrollWise preregistration, section 'Data exclusion and data handling'."))
  write_xlsx(list(coding = sheet, rules = rules), chat_file)
  write.csv(entries[, c("entry_id", "study_id", "entry_no")],
            file.path(DER, "chat_entries_key.csv"), row.names = FALSE)
  message("Created ", chat_file, " (", nrow(sheet), " chat entries)")
} else {
  message(chat_file, " already exists - not overwritten.")
}

# ---- 2. story chapters -------------------------------------------------------------
story_file <- file.path(COD, "story_key_content_coding_sheet - manual (v2).xlsx")
mc_dir <- file.path(tempdir(), "mobilecoach")
if (!dir.exists(mc_dir)) unzip(file.path(RAW, "mobilecoach_analytics_export.zip"), exdir = mc_dir)
llm <- read_mc(mc_dir, "llm-call-logs-list.csv")
llm <- llm[startsWith(llm$Prompt, "Write ONE short story chapter") &
           as.numeric(llm$Timestamp) >= as.numeric(as.POSIXct("2026-11-03", tz = "UTC")) * 1000, ]
llm$chapter <- as.integer(sub("(?s).*CHAPTER Chapter (\\d) of 4.*", "\\1", llm$Prompt, perl = TRUE))
llm$required_key_content <- sub(
  "(?s).*REQUIRED KEY CONTENT \\([^)]*\\): (.*?) RULES.*", "\\1", llm$Prompt, perl = TRUE)
llm$study_id <- a$study_id[match(llm[["Participant ID"]], a$mc_id)]
llm$in_analysis_sample <- !is.na(llm$study_id)
llm$words <- lengths(strsplit(trimws(llm$Result), "\\s+"))
llm <- llm[order(llm$chapter, llm$Timestamp), ]

if (!file.exists(story_file)) {
  sheet <- data.frame(
    chapter_id = sprintf("C%03d", seq_len(nrow(llm))),
    chapter = llm$chapter,
    in_analysis_sample = llm$in_analysis_sample,
    required_key_content = llm$required_key_content,
    story_text = llm$Result,
    words = llm$words,
    key_content_stated = NA_integer_,  # 1 = stated clearly, 0 = not stated / only implied
    note = NA_character_)
  rules <- data.frame(coding_rules = c(
    "For each generated chapter, decide whether the REQUIRED KEY CONTENT is stated clearly in plain words (1) or not / only implied (0).",
    "All parts of the required key content must be stated for a 1. Use 'note' to record which part is missing.",
    "Unclear cases: discuss with a second researcher and record the decision in 'note'.",
    "Source: ScrollWise preregistration, section 'Other variables (descriptive)'."))
  write_xlsx(list(coding = sheet, rules = rules), story_file)
  message("Created ", story_file, " (", nrow(sheet), " chapters)")
} else {
  message(story_file, " already exists - not overwritten.")
}

# Mapping from chapter_id to participant (kept outside the coding sheet)
write.csv(data.frame(chapter_id = sprintf("C%03d", seq_len(nrow(llm))),
                     mc_id = llm[["Participant ID"]], study_id = llm$study_id),
          file.path(DER, "story_chapters_key.csv"), row.names = FALSE)
message("Done: 03_make_coding_sheets.R")
