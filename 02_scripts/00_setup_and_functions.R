# =============================================================================
# ScrollWise analysis - 00 setup and helper functions
# Chu Jia, Department of Computational Linguistics, University of Zurich
#
# This file is sourced by every other script. It
#   1. checks that the working directory is the project folder,
#   2. installs/loads the two small packages used (readxl, writexl),
#   3. defines all helper functions used in the analysis.
# These helper statistics use base R; the mixed model also uses lme4.
# Record R and package versions when reproducing the analyses.
# =============================================================================

if (!file.exists("ScrollWise_analysis.Rproj")) {
  stop("Please open ScrollWise_analysis.Rproj in RStudio (or setwd() to the ",
       "project folder) before running the scripts.")
}

for (pkg in c("readxl", "writexl")) {
  if (!requireNamespace(pkg, quietly = TRUE)) install.packages(pkg)
}
suppressPackageStartupMessages({
  library(readxl)
  library(writexl)
})

options(stringsAsFactors = FALSE, scipen = 999)
set.seed(20261105)

# ---- paths -------------------------------------------------------------------
RAW  <- "01_raw_data"
DER  <- "03_derived_data"
COD  <- "04_manual_coding"
TAB  <- file.path("05_output", "tables")
FIG  <- file.path("05_output", "figures")
for (d in c(DER, COD, TAB, FIG)) dir.create(d, showWarnings = FALSE, recursive = TRUE)

# ---- reading helpers ---------------------------------------------------------
read_limesurvey <- function(file) {
  read.csv(file, fileEncoding = "UTF-8-BOM", check.names = FALSE,
           colClasses = "character", na.strings = "")
}
read_mc <- function(dir, name) {
  read.csv(file.path(dir, name), sep = ";", quote = "\"", encoding = "UTF-8",
           check.names = FALSE, colClasses = "character", na.strings = "")
}
clean_pid <- function(x) tolower(trimws(ifelse(is.na(x), "", x)))
ms_to_time <- function(x) as.POSIXct(as.numeric(x) / 1000, origin = "1970-01-01", tz = "UTC")

# Check that a column header starts with the expected text (protects the
# position-based renaming against a different export layout).
expect_header <- function(df, pos, start) {
  h <- names(df)[pos]
  if (!startsWith(h, start)) stop("Column ", pos, " is '", substr(h, 1, 60),
                                  "', expected it to start with '", start, "'.")
}

# ---- response scales (answer texts exactly as in the LimeSurvey export) ------
SCALE_FA  <- c("Strongly disagree" = 1, "Disagree" = 2,
               "Neither agree nor disagree" = 3, "Agree" = 4, "Strongly agree" = 5)
SCALE_7   <- c("Strongly disagree" = 1, "Disagree" = 2, "Somewhat disagree" = 3,
               "Neither agree nor disagree" = 4, "Somewhat agree" = 5,
               "Agree" = 6, "Strongly agree" = 7)
SCALE_TS  <- c("1 – Not at all" = 1, "2" = 2, "3" = 3, "4" = 4, "5" = 5,
               "6" = 6, "7 – Very much" = 7)
SCALE_ATI <- c("Completely disagree" = 1, "Largely disagree" = 2,
               "Slightly disagree" = 3, "Slightly agree" = 4,
               "Largely agree" = 5, "Completely agree" = 6)

recode_scale <- function(x, scale) {
  out <- unname(scale[x])
  bad <- !is.na(x) & is.na(out)
  if (any(bad)) stop("Unknown answer label(s): ", paste(unique(x[bad]), collapse = " | "))
  as.numeric(out)
}

# ---- statistics ----------------------------------------------------------------
# Hedges' g (pooled SD) with a 95% CI from the noncentral t distribution
# (same approach as effectsize::hedges_g). x = narrative, y = didactic.
hedges_g <- function(x, y, conf = 0.95) {
  n1 <- length(x); n2 <- length(y); df <- n1 + n2 - 2
  sp <- sqrt(((n1 - 1) * var(x) + (n2 - 1) * var(y)) / df)
  d  <- (mean(x) - mean(y)) / sp
  J  <- 1 - 3 / (4 * df - 1)
  k  <- sqrt(1 / n1 + 1 / n2)
  t  <- d / k
  a  <- (1 - conf) / 2
  f  <- function(ncp, p) pt(t, df, ncp) - p
  lo <- uniroot(f, c(t - 20, t + 20), p = 1 - a, tol = 1e-10)$root
  hi <- uniroot(f, c(t - 20, t + 20), p = a,     tol = 1e-10)$root
  c(g = d * J, g_low = lo * k * J, g_high = hi * k * J)
}

# Welch t test + raw mean difference + Hedges' g + Mann-Whitney U.
# Returns one row. Direction: narrative minus didactic.
compare_groups <- function(data, var, label) {
  x <- data[[var]][data$condition == "narrative"]
  y <- data[[var]][data$condition == "didactic"]
  x <- x[!is.na(x)]; y <- y[!is.na(y)]
  tt <- t.test(x, y, var.equal = FALSE, conf.level = 0.95)
  g  <- hedges_g(x, y)
  mw <- wilcox.test(x, y, exact = FALSE, correct = TRUE)
  data.frame(
    outcome = label, variable = var,
    n_narrative = length(x), mean_narrative = mean(x), sd_narrative = sd(x),
    n_didactic = length(y), mean_didactic = mean(y), sd_didactic = sd(y),
    mean_diff = unname(tt$estimate[1] - tt$estimate[2]),
    diff_ci95_low = tt$conf.int[1], diff_ci95_high = tt$conf.int[2],
    welch_t = unname(tt$statistic), welch_df = unname(tt$parameter), welch_p = tt$p.value,
    hedges_g = g[["g"]], g_ci95_low = g[["g_low"]], g_ci95_high = g[["g_high"]],
    mwu_W = unname(mw$statistic), mwu_p = mw$p.value
  )
}

# Equivalence test (TOST, Welch) with bounds +/- bound and alpha = .05.
tost_welch <- function(x, y, bound = 0.4, alpha = 0.05) {
  nx <- length(x); ny <- length(y)
  vx <- var(x) / nx; vy <- var(y) / ny
  se <- sqrt(vx + vy)
  df <- (vx + vy)^2 / (vx^2 / (nx - 1) + vy^2 / (ny - 1))
  diff <- mean(x) - mean(y)
  t_low  <- (diff + bound) / se
  t_high <- (diff - bound) / se
  p_low  <- pt(t_low,  df, lower.tail = FALSE)
  p_high <- pt(t_high, df, lower.tail = TRUE)
  ci90 <- t.test(x, y, var.equal = FALSE, conf.level = 1 - 2 * alpha)$conf.int
  data.frame(bound = bound, mean_diff = diff, se = se, df = df,
             t_lower = t_low, p_lower = p_low, t_upper = t_high, p_upper = p_high,
             ci90_low = ci90[1], ci90_high = ci90[2],
             equivalent = (p_low < alpha & p_high < alpha) &
                          (ci90[1] > -bound & ci90[2] < bound))
}

# McDonald's omega (total) from a one-factor maximum-likelihood model
# (factanal on the item correlations): omega = (sum lambda)^2 /
# ((sum lambda)^2 + sum uniqueness). Cronbach's alpha is added for reference.
omega_total <- function(items) {
  items <- items[stats::complete.cases(items), , drop = FALSE]
  fa <- factanal(covmat = cor(items), factors = 1, n.obs = nrow(items))
  l  <- as.numeric(fa$loadings)
  if (mean(l) < 0) l <- -l
  u  <- as.numeric(fa$uniquenesses)
  k  <- ncol(items)
  alpha <- k / (k - 1) * (1 - sum(apply(items, 2, var)) / var(rowSums(items)))
  c(omega = sum(l)^2 / (sum(l)^2 + sum(u)), alpha = alpha, n = nrow(items), k = k)
}

fmt_p <- function(p) ifelse(p < .001, "< .001", sub("^0", "", sprintf("%.3f", p)))
