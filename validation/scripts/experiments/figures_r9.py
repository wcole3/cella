#!/usr/bin/env python
"""Figures for the Round 9 experiment files, as standalone SVG. Style and
helpers are figures_r7.py's (paper, ink, one accent, legend strip).

  - e65-growth-vs-weather: per fire, the change in growth from one window
    to the next against the change in the wind x VPD index (E65).

Usage: python figures_r9.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e65 as e65  # noqa: E402
import r9_common as r9  # noqa: E402
from figures_r7 import ACCENT, FIG, FIRES, INK, MUTED, PAPER, RULE, SANS, svg, text  # noqa: E402


def e65_figure():
    w, h, pw, ph, left, top, gap_x, gap_y = 720, 430, 190, 130, 56, 64, 36, 56
    col = e65.FEATURES.index("hdw") + 3
    xr, yr = 1.5, 3.0   # half-ranges: ln index ratio, ln growth ratio
    body = [text(32, 28, "Change in growth against change in the wind x VPD index", 13, INK, SANS, weight=600),
            text(32, 44, "one dot per pair of consecutive windows; both axes are natural logs of a ratio "
                         "(0.69 = doubled); rho = rank correlation", 8.5)]
    for i, fire in enumerate(FIRES):
        t = e65.table(fire)
        x0, y0 = left + (i % 3) * (pw + gap_x), top + (i // 3) * (ph + gap_y)
        sx = lambda v: x0 + pw / 2 + max(-xr, min(xr, v)) / xr * pw / 2   # noqa: E731
        sy = lambda v: y0 + ph / 2 - max(-yr, min(yr, v)) / yr * ph / 2   # noqa: E731
        rho = e65.spearmanr(t[:, col], t[:, 1])[0]
        body += [f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="none" stroke="{RULE}" stroke-width="0.8"/>',
                 f'<line x1="{x0}" y1="{sy(0)}" x2="{x0 + pw}" y2="{sy(0)}" stroke="{MUTED}" stroke-width="0.6"/>',
                 f'<line x1="{sx(0)}" y1="{y0}" x2="{sx(0)}" y2="{y0 + ph}" stroke="{MUTED}" stroke-width="0.6"/>',
                 text(x0, y0 - 6, r9.name(fire), 9.5, INK, SANS, weight=600),
                 text(x0 + pw, y0 - 6, f"rho {rho:+.2f}, {len(t)} pairs", 8, anchor="end"),
                 text(x0 - 4, sy(yr) + 3, f"+{yr:g}", 7.5, anchor="end"), text(x0 - 4, sy(0) + 3, "0", 7.5, anchor="end"),
                 text(x0 - 4, sy(-yr) + 3, f"-{yr:g}", 7.5, anchor="end"),
                 text(x0, y0 + ph + 11, f"-{xr:g}", 7.5), text(sx(0), y0 + ph + 11, "0", 7.5, anchor="middle"),
                 text(x0 + pw, y0 + ph + 11, f"+{xr:g}", 7.5, anchor="end")]
        body += [f'<circle cx="{sx(r[col]):.1f}" cy="{sy(r[1]):.1f}" r="3" fill="{ACCENT}" stroke="{PAPER}" '
                 f'stroke-width="1"/>' for r in t]
    body += [text(left + 1.5 * pw + gap_x, h - 14, "change in the index: ln(later window / earlier window)", 8.5,
                  anchor="middle"),
             text(14, top + ph + gap_y / 2, "change in growth", 8.5, anchor="middle",
                  extra=f'transform="rotate(-90 14 {top + ph + gap_y / 2})"')]
    out = svg("e65", "Change in growth against change in the wind x VPD index, six fires",
              "Six scatter panels, one per fire. Each dot is a pair of consecutive observation windows: across, the "
              "log ratio of the wind times vapour pressure deficit index; up, the log ratio of the fire's growth. "
              "No panel shows growth rising with the index.", w, h, "\n".join(body))
    (FIG / "e65-growth-vs-weather.svg").write_text(out)
    print(f"wrote {FIG / 'e65-growth-vs-weather.svg'}")


if __name__ == "__main__":
    e65_figure()
