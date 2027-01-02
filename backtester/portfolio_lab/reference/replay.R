# Daily replay for many stocks. Run from the W2Guide01 folder:
#   Rscript reference/replay.R prices.csv weights.csv 0.001 0
# The last two numbers are the fee rate and the slippage rate.
fail <- function(...) { message("Error: ", ...); quit(status = 1) }

args <- commandArgs(trailingOnly = TRUE)
if (!(length(args) %in% c(2, 4))) fail("usage: replay.R prices.csv weights.csv [fee slippage]")
fee <- if (length(args) == 4) as.numeric(args[3]) else 0.001
slip <- if (length(args) == 4) as.numeric(args[4]) else 0
if (!(fee >= 0 && fee < 1 && slip >= 0 && slip < 1)) fail("fee and slippage must be between 0 and 1")

read <- function(path) read.csv(path, colClasses = "character", na.strings = NULL,
                                 fileEncoding = "UTF-8-BOM")
p <- read(args[1])
w <- read(args[2])
if (nrow(p) == 0) fail("no rows in ", args[1])
p$open <- as.numeric(p$open)
p$close <- as.numeric(p$close)
bad <- which(!(is.finite(p$open) & p$open > 0 & is.finite(p$close) & p$close > 0))
if (length(bad)) fail("bad price on ", p$date[bad[1]], " for ", p$ticker[bad[1]])
dup <- duplicated(p[, c("date", "ticker")])
if (any(dup)) fail("duplicate row in ", args[1], ": ", p$date[dup][1], " ", p$ticker[dup][1])
dup <- duplicated(w[, c("date", "ticker")])
if (any(dup)) fail("duplicate row in ", args[2], ": ", w$date[dup][1], " ", w$ticker[dup][1])
if (!all(w$date %in% p$date)) fail("weights.csv has a date with no prices: ", setdiff(w$date, p$date)[1])

stocks <- sort(unique(p$ticker[p$date == min(p$date)]), method = "radix")
cash <- 1000
held <- rep(0, length(stocks))
pending <- NULL   # target shares decided last night, filled at today's open

for (day in sort(unique(p$date))) {
  rows <- p[p$date == day, ]
  if (!identical(sort(rows$ticker, method = "radix"), stocks))
    fail(day, " should have exactly one price row for each of ", paste(stocks, collapse = ", "))
  rows <- rows[match(stocks, rows$ticker), ]

  # Sells first so their cash can pay for the buys. Tickers in A-Z order.
  if (!is.null(pending)) for (s in c(-1, 1)) for (i in seq_along(stocks)) {
    q <- pending[i] - held[i]
    if (s * q <= 0) next
    fill <- rows$open[i] * (1 + s * slip)
    # Buy only what the cash can pay for, fee included.
    if (s > 0) q <- min(q, floor(cash / (fill * (1 + fee)) + 1e-10))
    if (q == 0) next
    cost <- abs(q) * fill * fee
    cash <- cash - q * fill - cost
    held[i] <- held[i] + q
    cat(sprintf("FILL %s %s %d %.4f %.4f\n", day, stocks[i], q, fill, cost))
  }

  equity <- cash + sum(held * rows$close)
  cat(sprintf("DAY %s %.4f %.4f\n", day, cash, equity))

  pending <- NULL
  v <- w[w$date == day, ]
  if (nrow(v) > 0) {
    if (!identical(sort(v$ticker, method = "radix"), stocks))
      fail("weights on ", day, " must list every ticker exactly once")
    target <- as.numeric(v$target_weight[match(stocks, v$ticker)])
    if (any(target < 0)) fail("negative weight on ", day)
    if (sum(target) > 1 + 1e-10) fail("weights on ", day, " add up to more than 1")
    # All targets use the same equity, valued at today's close.
    pending <- floor(equity * target / rows$close + 1e-10)
  }
}
