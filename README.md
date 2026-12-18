# 36-Year CBOE VIX vs. S&P 500 Forward Returns (1990–2026)

![When Fear Peaks, Returns Surge — 36 Years of VIX vs. S&P 500](vix_fear_forward_returns_1990_2026.png)

Reproducible 36-year empirical backtest across **9,301 aligned trading days (`1990-01-02` – `2026-12-11`; `9,049` days with complete 1-year forward return windows)** analyzing how closing CBOE VIX regimes and trailing 1-year relative VIX percentiles ("Market Mood") relate to forward 1-month, 3-month, 6-month, and 1-year S&P 500 price returns.

- **Full Interactive Study & Methodology:** [StocksRankings — 36-Year VIX vs. S&P 500 Study](https://stocksrankings.com/blog/what-is-vix)
- **Live Market Mood & VIX Regime Tracker:** [StocksRankings Market Mood](https://stocksrankings.com/mood)
- **Embeddable Live Market Mood Widget:** [StocksRankings Embed](https://stocksrankings.com/embed)
- **Kaggle Mirror:** [CBOE VIX vs. S&P 500 Forward Returns (1990–2026)](https://www.kaggle.com/datasets/stocksrankings/cboe-vix-vs-s-and-p-500-forward-returns-1990-2026)

---

## Key Empirical Findings

1. **Peak Market Fear Has Historically Preceded the Strongest 1-Year S&P 500 Returns:**
   - **VIX 40+** (`208` days): **+32.95%** average 1-year forward return (**96.2%** positive; median **+30.77%**).
   - **VIX 30–40** (`526` days): **+18.08%** average 1-year forward return (**84.0%** positive; median **+20.58%**).
   - Compare that to calm markets (**VIX 12–15**, `2,133` days): **+11.45%** average 1-year return (**88.9%** positive).
2. **Important Nuance — Mild Volatility (`VIX 20–25`) Is Not Yet Capitulation:**
   - Across `1,801` trading days when VIX closed between 20 and 25, 1-year forward returns averaged **+5.05%** (**66.9%** positive), as VIX 20–25 frequently appears during the early phases of deeper drawdowns before true capitulation arrives above VIX 30.
3. **De-Clustered Event Study (`30-Day Cooldown`):**
   - To avoid over-counting multi-month crashes (such as 2008 or 2020) as dozens of separate observations, `vix_distinct_episodes.csv` and `vix_40_plus_episodes.csv` isolate distinct volatility episodes separated by at least 30 trading days.

---

## Files Included

| File | Description |
| :--- | :--- |
| `vix_fear_forward_returns_1990_2026.png` | High-resolution summary chart (2400×1360) |
| `vix_regime_forward_returns.csv` | Forward 1M / 3M / 6M / 1Y S&P 500 returns across 7 absolute VIX regimes (`<12` through `40+`) |
| `mood_quintile_forward_returns.csv` | Forward returns across 5 trailing-252-day relative VIX percentile ("Market Mood") buckets |
| `vix_distinct_episodes.csv` | De-clustered distinct episode analysis (30-trading-day cooldown) for VIX ≥ 25, ≥ 30, and ≥ 40 |
| `vix_40_plus_episodes.csv` | Individual historical dates and forward returns for all 19 distinct VIX ≥ 40 panic episodes |
| `vix_mood_backtest.py` | Zero-dependency Python 3 script to reproduce the full backtest and FRED cross-check from scratch |

## Reproducing the Backtest

```bash
python3 vix_mood_backtest.py
```

### Data Sources & Verification
- **CBOE VIX:** Official CBOE daily historical close series (`VIX_History.csv`, 1990–2026).
- **S&P 500 Price Index (`^GSPC`):** Daily price returns (excluding dividends), cross-verified against official FRED `SP500` over `2,514` overlapping trading days (`2016–2026`; max absolute discrepancy `0.119%`).

## License & Citation
Released under **CC BY 4.0**. If you cite this study, dataset, or chart, please attribute:
> Source: [StocksRankings.com — 36-Year VIX vs. S&P 500 Historical Study](https://stocksrankings.com/blog/what-is-vix)
