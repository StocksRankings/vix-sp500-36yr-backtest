"""
Reproducible 36-Year VIX & Market Mood vs. S&P 500 Backtest (1990-2026)
Sources:
  - CBOE Official Daily VIX CSV: https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv
  - S&P 500 Daily Price Index (^GSPC): Yahoo Finance chart API (cross-checked against FRED official SP500 CSV 2016-2026)

Outputs:
  - reports/vix_market_mood_backtest_1990_2026.json (full reproducible verification artifact)
"""

import csv
import io
import json
import math
import os
import ssl
import statistics
import urllib.request
from datetime import datetime, timezone

ctx = ssl._create_unverified_context()
H = {"User-Agent": "StocksRankings-Research/1.0 (hello@stocksrankings.com)"}


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, context=ctx, timeout=25) as resp:
        return resp.read().decode("utf-8", "ignore")


def pearson(xs, ys):
    m = len(xs)
    if m < 3:
        return None
    mx, my = sum(xs) / m, sum(ys) / m
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(num / (dx * dy), 4) if dx > 0 and dy > 0 else None


def summarize_returns(vals):
    if not vals:
        return None
    return {
        "n": len(vals),
        "avg_pct": round(sum(vals) / len(vals), 2),
        "median_pct": round(statistics.median(vals), 2),
        "win_rate_pct": round(sum(1 for v in vals if v > 0) / len(vals) * 100.0, 1),
        "min_pct": round(min(vals), 2),
        "max_pct": round(max(vals), 2),
    }


def run_backtest():
    # 1) Official CBOE VIX History
    vix_csv = fetch_text("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv")
    vix_by_date = {}
    for row in csv.DictReader(io.StringIO(vix_csv)):
        dt_raw = (row.get("DATE") or "").strip()
        cl_raw = (row.get("CLOSE") or "").strip()
        if dt_raw and cl_raw:
            try:
                dt = datetime.strptime(dt_raw, "%m/%d/%Y").strftime("%Y-%m-%d")
                vix_by_date[dt] = float(cl_raw)
            except ValueError:
                pass

    # 2) S&P 500 Daily Close (^GSPC)
    y_url = "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?period1=631152000&period2=1900000000&interval=1d"
    y_data = json.loads(fetch_text(y_url))
    res = y_data["chart"]["result"][0]
    spx_by_date = {}
    for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]):
        if c is not None:
            dt = datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")
            spx_by_date[dt] = float(c)

    # 3) Independent Cross-Check of S&P 500 closes against Official FRED SP500 CSV
    fred_csv = fetch_text("https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500")
    fred_by_date = {}
    for row in csv.DictReader(io.StringIO(fred_csv)):
        dt = (row.get("observation_date") or row.get("DATE") or "").strip()
        val = (row.get("SP500") or "").strip()
        if dt and val and val != ".":
            try:
                fred_by_date[dt] = float(val)
            except ValueError:
                pass

    overlap_fred = sorted(set(spx_by_date.keys()) & set(fred_by_date.keys()))
    max_abs_diff_pct = 0.0
    mismatches_gt_01pct = 0
    for d in overlap_fred:
        diff_pct = abs(spx_by_date[d] - fred_by_date[d]) / fred_by_date[d] * 100.0
        if diff_pct > max_abs_diff_pct:
            max_abs_diff_pct = diff_pct
        if diff_pct > 0.1:
            mismatches_gt_01pct += 1

    # Align common trading dates
    dates = sorted(set(vix_by_date.keys()) & set(spx_by_date.keys()))
    vix = [vix_by_date[d] for d in dates]
    spx = [spx_by_date[d] for d in dates]
    n = len(dates)

    # Same-day correlations
    dvix_pct = [(vix[i] / vix[i - 1] - 1.0) for i in range(1, n)]
    dvix_pts = [(vix[i] - vix[i - 1]) for i in range(1, n)]
    dspx_pct = [(spx[i] / spx[i - 1] - 1.0) for i in range(1, n)]
    opp_days = sum(1 for a, b in zip(dvix_pts, dspx_pct) if (a > 0 and b < 0) or (a < 0 and b > 0))

    # Rolling 252-trading-day VIX percentile (inclusive rank)
    mood_252 = [None] * n
    pct_252 = [None] * n
    for i in range(251, n):
        win = vix[i - 251 : i + 1]
        cur = vix[i]
        p = sum(1 for x in win if x <= cur) / len(win)
        pct_252[i] = p
        mood_252[i] = (1.0 - p) * 100.0

    # Forward S&P 500 price returns (excluding dividends)
    horizons = [5, 21, 63, 126, 252]
    fwd = {h: [((spx[i + h] / spx[i] - 1.0) * 100.0) if i + h < n else None for i in range(n)] for h in horizons}

    # Predictive correlations
    pred_corr = {}
    for h in horizons:
        idxs = list(range(251, n - h))
        pred_corr[f"{h}d"] = {
            "vix_vs_fwd_spx": pearson([vix[i] for i in idxs], [fwd[h][i] for i in idxs]),
            "mood_vs_fwd_spx": pearson([mood_252[i] for i in idxs], [fwd[h][i] for i in idxs]),
        }

    # Daily-observation Absolute VIX regimes
    vix_regimes = [
        ("VIX < 12", 0, 12),
        ("VIX 12-15", 12, 15),
        ("VIX 15-20", 15, 20),
        ("VIX 20-25", 20, 25),
        ("VIX 25-30", 25, 30),
        ("VIX 30-40", 30, 40),
        ("VIX 40+", 40, 999),
    ]
    daily_vix_table = []
    for label, lo, hi in vix_regimes:
        idxs = [i for i in range(0, n - 252) if lo <= vix[i] < hi]
        daily_vix_table.append({
            "regime": label,
            "days": len(idxs),
            "1m_21d": summarize_returns([fwd[21][i] for i in idxs]),
            "3m_63d": summarize_returns([fwd[63][i] for i in idxs]),
            "6m_126d": summarize_returns([fwd[126][i] for i in idxs]),
            "1y_252d": summarize_returns([fwd[252][i] for i in idxs]),
        })

    # Daily-observation Mood Score buckets (standard 20-pt bands)
    mood_bands = [
        ("Extreme Fear (0-20)", 0, 20),
        ("Fear (20-40)", 20, 40),
        ("Neutral (40-60)", 40, 60),
        ("Greed (60-80)", 60, 80),
        ("Extreme Greed (80-100)", 80, 100.01),
    ]
    daily_mood_table = []
    for label, lo, hi in mood_bands:
        idxs = [i for i in range(251, n - 252) if lo <= mood_252[i] < hi]
        daily_mood_table.append({
            "bucket": label,
            "days": len(idxs),
            "1m_21d": summarize_returns([fwd[21][i] for i in idxs]),
            "3m_63d": summarize_returns([fwd[63][i] for i in idxs]),
            "6m_126d": summarize_returns([fwd[126][i] for i in idxs]),
            "1y_252d": summarize_returns([fwd[252][i] for i in idxs]),
        })

    # All-days baseline (1991-2025 with full 1Y forward window)
    base_idxs = list(range(251, n - 252))
    baseline = {
        "days": len(base_idxs),
        "1m_21d": summarize_returns([fwd[21][i] for i in base_idxs]),
        "3m_63d": summarize_returns([fwd[63][i] for i in base_idxs]),
        "6m_126d": summarize_returns([fwd[126][i] for i in base_idxs]),
        "1y_252d": summarize_returns([fwd[252][i] for i in base_idxs]),
    }

    # Distinct non-overlapping episode analysis (30-trading-day cooldown AND 63-trading-day cooldown)
    episode_defs = [
        ("VIX >= 25 (30d cooldown)", 30, lambda i: vix[i] >= 25),
        ("VIX >= 30 (30d cooldown)", 30, lambda i: vix[i] >= 30),
        ("VIX >= 40 (30d cooldown)", 30, lambda i: vix[i] >= 40),
        ("VIX >= 30 (63d cooldown)", 63, lambda i: vix[i] >= 30),
        ("VIX >= 40 (63d cooldown)", 63, lambda i: vix[i] >= 40),
        ("Mood <= 20 Extreme Fear (30d cooldown)", 30, lambda i: mood_252[i] <= 20),
        ("Mood <= 15 Extreme Fear (30d cooldown)", 30, lambda i: mood_252[i] <= 15),
    ]
    episodes_summary = []
    vix40_episode_dates = []
    for label, cooldown, cond in episode_defs:
        ev = []
        last_i = -9999
        for i in range(251, n - 252):
            if cond(i) and (i - last_i) >= cooldown:
                ev.append(i)
                last_i = i
        if label == "VIX >= 40 (30d cooldown)":
            vix40_episode_dates = [
                {
                    "date": dates[i],
                    "vix": round(vix[i], 2),
                    "spx": round(spx[i], 2),
                    "fwd_3m_pct": round(fwd[63][i], 2),
                    "fwd_6m_pct": round(fwd[126][i], 2),
                    "fwd_1y_pct": round(fwd[252][i], 2),
                }
                for i in ev
            ]
        episodes_summary.append({
            "signal": label,
            "episodes": len(ev),
            "1m_21d": summarize_returns([fwd[21][i] for i in ev]),
            "3m_63d": summarize_returns([fwd[63][i] for i in ev]),
            "6m_126d": summarize_returns([fwd[126][i] for i in ev]),
            "1y_252d": summarize_returns([fwd[252][i] for i in ev]),
        })

    # Regime-specific worst drawdown check (sub-period stability: 1990-2007 vs 2008-2025)
    split_periods = {}
    for pname, d_start, d_end in [("1990-2007", "1990-01-01", "2007-12-31"), ("2008-2025", "2008-01-01", "2025-12-31")]:
        p_idxs_30 = [i for i in range(0, n - 252) if d_start <= dates[i] <= d_end and vix[i] >= 30]
        p_idxs_20_25 = [i for i in range(0, n - 252) if d_start <= dates[i] <= d_end and 20 <= vix[i] < 25]
        p_idxs_low = [i for i in range(0, n - 252) if d_start <= dates[i] <= d_end and vix[i] < 15]
        split_periods[pname] = {
            "vix_lt_15_1y": summarize_returns([fwd[252][i] for i in p_idxs_low]),
            "vix_20_25_1y": summarize_returns([fwd[252][i] for i in p_idxs_20_25]),
            "vix_ge_30_1y": summarize_returns([fwd[252][i] for i in p_idxs_30]),
        }

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "vix": "CBOE Official Daily VIX CSV (cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv)",
            "spx": "S&P 500 Price Index (^GSPC), cross-verified against Official FRED SP500 CSV",
        },
        "data_verification": {
            "aligned_trading_days": n,
            "date_start": dates[0],
            "date_end": dates[-1],
            "latest_vix": round(vix[-1], 2),
            "latest_spx": round(spx[-1], 2),
            "fred_cross_check_days": len(overlap_fred),
            "fred_max_diff_pct": round(max_abs_diff_pct, 5),
            "fred_mismatches_gt_0_1pct": mismatches_gt_01pct,
        },
        "contemporaneous_correlation": {
            "daily_vix_pct_vs_spx_ret": pearson(dvix_pct, dspx_pct),
            "daily_vix_pts_vs_spx_ret": pearson(dvix_pts, dspx_pct),
            "opposite_direction_days": opp_days,
            "total_return_days": len(dspx_pct),
            "opposite_direction_pct": round(opp_days / len(dspx_pct) * 100.0, 2),
        },
        "predictive_correlation": pred_corr,
        "all_days_baseline": baseline,
        "daily_vix_regimes": daily_vix_table,
        "daily_mood_buckets_20pt": daily_mood_table,
        "distinct_episodes": episodes_summary,
        "vix_40_plus_episodes_detail": vix40_episode_dates,
        "subperiod_stability_check": split_periods,
    }

    out_path = "vix_market_mood_backtest_1990_2026.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=== VERIFICATION SUMMARY ===")
    print(f"Aligned Days: {n} ({dates[0]} .. {dates[-1]})")
    print(f"FRED Official SP500 Cross-Check: {len(overlap_fred)} overlapping days | Max Diff = {max_abs_diff_pct:.5f}% | Mismatches >0.1%: {mismatches_gt_01pct}")
    print(f"Same-Day Corr (pts): {report['contemporaneous_correlation']['daily_vix_pts_vs_spx_ret']} | Opposite days: {report['contemporaneous_correlation']['opposite_direction_pct']}%")
    print("\n=== SUB-PERIOD STABILITY (1990-2007 vs 2008-2025, 1Y Forward SPX) ===")
    for pname, pvals in split_periods.items():
        print(f"  {pname}: VIX<15={pvals['vix_lt_15_1y']['avg_pct']:+.2f}% (win {pvals['vix_lt_15_1y']['win_rate_pct']}%) | VIX 20-25={pvals['vix_20_25_1y']['avg_pct']:+.2f}% (win {pvals['vix_20_25_1y']['win_rate_pct']}%) | VIX>=30={pvals['vix_ge_30_1y']['avg_pct']:+.2f}% (win {pvals['vix_ge_30_1y']['win_rate_pct']}%)")
    print(f"\n=== ALL {len(vix40_episode_dates)} DISTINCT VIX >= 40 EPISODES (30-TRADING-DAY COOLDOWN) ===")
    for e in vix40_episode_dates:
        print(f"  {e['date']} | VIX={e['vix']:5.2f} | SPX={e['spx']:7.2f} | 3M: {e['fwd_3m_pct']:+6.2f}% | 6M: {e['fwd_6m_pct']:+6.2f}% | 1Y: {e['fwd_1y_pct']:+6.2f}%")
    print(f"\nSaved full audited report to: {out_path}")


if __name__ == "__main__":
    run_backtest()
