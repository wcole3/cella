#!/usr/bin/env python
"""After E78 (not pre-registered): the weather's gain fire by fire.

E78's gate failed: the weather's Brier gain is not concentrated in the days the fire's history leaves open. Its
fire-by-fire line said the gain falls as the history-only AUC rises (rank correlation -0.68). Here that line as a
table: the 28 test fires with ten days and both outcomes, in thirds by history-only AUC; and both fits'
calibration on the campaign's six (mean forecast probability against the share of days that grew).

Usage: python diag_r9_e78_by_fire.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e78 as e78  # noqa: E402

if __name__ == "__main__":
    fires, p_hist, p_wx = e78.fits()
    index = {f["key"]: f for f in json.loads((e73.DATA / "index.json").read_text())["fires"]}
    rows = []
    for key, (year, t) in fires.items():
        y = t[:, 1] >= e73.GROWS if len(t) else np.array([])
        if year in e73.TEST_YEARS and len(t) >= 10 and y.any() and not y.all():
            ph, pw = p_hist(t), p_wx(t)
            rows.append((e73.auc(ph, y), e73.auc(pw, y) - e73.auc(ph, y),
                         ((ph - y) ** 2).mean() - ((pw - y) ** 2).mean(), len(t), index[key]["final_km2"], y.mean()))
    rows = np.array(sorted(rows))
    print(f"\n{len(rows)} test fires with ten days and both outcomes, in thirds by the history-only AUC\n")
    print("| History-only AUC | Fires | Median days | Median final area, km2 | Share of days that grew "
          "| Weather's AUC gain, median | Weather's Brier gain, median | Fires the weather helps (AUC) |")
    print("|---|---|---|---|---|---|---|---|")
    for part in np.array_split(rows, 3):
        print(f"| {part[0, 0]:.2f} to {part[-1, 0]:.2f} | {len(part)} | {np.median(part[:, 3]):.0f} "
              f"| {np.median(part[:, 4]):.0f} | {part[:, 5].mean():.0%} | {np.median(part[:, 1]):+.3f} "
              f"| {np.median(part[:, 2]):+.4f} | {(part[:, 1] > 0).sum()} of {len(part)} |")
    six = [f for f in index.values() if f.get("campaign_fire")]
    print("\nThe campaign's six on FEDS's record: what each fit forecasts against what happened\n")
    print("| Fire | Days | Share that grew | Mean forecast, history | Mean forecast, history + weather "
          "| Brier, history | Brier, history + weather |")
    print("|---|---|---|---|---|---|---|")
    allt = []
    for f in sorted(six, key=lambda f: f["campaign_name"]):
        t = e73.fire_days(f)
        allt.append(t)
        y = t[:, 1] >= e73.GROWS
        ph, pw = p_hist(t), p_wx(t)
        print(f"| {f['campaign_name'].split('_')[0]} | {len(t)} | {y.mean():.0%} | {ph.mean():.0%} | {pw.mean():.0%} "
              f"| {((ph - y) ** 2).mean():.3f} | {((pw - y) ** 2).mean():.3f} |")
    t = np.vstack(allt)
    y = t[:, 1] >= e73.GROWS
    ph, pw = p_hist(t), p_wx(t)
    print(f"| All six | {len(t)} | {y.mean():.0%} | {ph.mean():.0%} | {pw.mean():.0%} "
          f"| {((ph - y) ** 2).mean():.3f} | {((pw - y) ** 2).mean():.3f} |")
