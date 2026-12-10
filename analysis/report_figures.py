#!/usr/bin/env python3
"""Figures used in the final report (final_draft/report_source/figures/), drawn from
the per-run tables written by analyze.py.

    python3 analysis/analyze.py            # writes analysis/out/A_runs.csv, B_runs.csv
    python3 analysis/report_figures.py [--out final_draft/report_source/figures]

loss-goodput.pdf   Part A goodput by injected loss, medians + runs + Mathis reference
competition.pdf    Part B BBR share and P95 excess RTT by queue size

With --tables10 (analyze.py --runs runs_rtt10 --out analysis/out_rtt10 --rtt-ms 10),
loss-goodput.pdf gets a 10 ms panel next to the 50 ms one, and competition.pdf
draws both paths in each panel.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from analyze import mathis_mbps  # noqa: E402

INK, TICK, REF, GRID = "#172F40", "#49606E", "#667D89", "#DCE5EA"
STYLE = {
    "bbr": dict(color="#235A8D", marker="o", ls="-", label="BBRv1"),
    "cubic": dict(color="#A84723", marker="s", ls="--", label="CUBIC"),
    "reno": dict(color="#227561", marker="^", ls="-", label="Reno"),
}
W_IN = 6.25  # 450 pt, the text width used in the report

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.labelcolor": INK, "text.color": INK,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8, "xtick.color": TICK, "ytick.color": TICK,
    "xtick.major.size": 0, "ytick.major.size": 0, "ytick.minor.size": 0,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "legend.frameon": False, "pdf.fonttype": 42, "savefig.bbox": "standard",
})


def runs_and_median(ax, x, values, st, run_alpha, ms_run=4.5):
    """Range of the runs (min to max) as a thin bar behind the median marker.

    The five runs are often nearly identical, so separate run markers hid behind the median
    marker and only showed as a faint halo; a range bar shows the same spread without that.
    """
    v = np.sort(np.asarray(values, float))
    ax.vlines(x, v[0], v[-1], color=st["color"], alpha=run_alpha, lw=1.3, zorder=3)
    return np.median(v)


def loss_goodput(paths, out):
    """paths: list of (rtt_ms, A_runs dataframe); one panel per path."""
    fig, axes = plt.subplots(1, len(paths), figsize=(W_IN, 2.38 if len(paths) == 1 else 2.6),
                             layout="constrained", sharey=True, squeeze=False)
    for k, (ax, (rtt_ms, A)) in enumerate(zip(axes[0], paths)):
        loss_panel(ax, A, rtt_ms, ylabel=k == 0)
        if len(paths) > 1:
            ax.set_title(f"{rtt_ms:g} ms base RTT", fontsize=9, color=INK)
    h, lab = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, handlelength=2.4,
               columnspacing=1.6, borderaxespad=0.2)
    fig.savefig(out / "loss-goodput.pdf", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def loss_panel(ax, A, rtt_ms, ylabel=True):
    losses = sorted(A.loss_pct.unique())
    offs = {"bbr": -0.13, "cubic": 0.0, "reno": 0.13}
    for cc, off in offs.items():
        st = STYLE[cc]
        med = [runs_and_median(ax, i + off, A[(A.cc == cc) & (A.loss_pct == p)].goodput_mbps,
                               st, 0.6) for i, p in enumerate(losses)]
        ax.plot(np.arange(len(losses)) + off, med, color=st["color"], ls=st["ls"], lw=1.7,
                marker=st["marker"], ms=7, zorder=4, label=st["label"])
    nz = [i for i, p in enumerate(losses) if p > 0]
    mathis = [mathis_mbps(losses[i], rtt_ms / 1000) for i in nz]
    ax.plot(nz, mathis, ls=":", color=REF, lw=1.6, zorder=2, label="Mathis reference")
    ax.set_yscale("log")
    ax.set_yticks([2, 5, 10, 20, 50, 100])
    ax.set_yticklabels(["2", "5", "10", "20", "50", "100"])
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_ylim(1.3, 125)
    ax.set_xticks(range(len(losses)))
    ax.set_xticklabels([f"{p:g}%" for p in losses])
    ax.set_xlim(-0.5, len(losses) - 0.5)
    ax.set_xlabel("Injected random loss")
    if ylabel:
        ax.set_ylabel("Goodput (Mb/s, log scale)")


PATH_STYLE = {50: dict(ls="-", marker="o", alpha=1.0), 10: dict(ls="--", marker="D", alpha=0.7)}


def competition(paths, out):
    """paths: list of (rtt_ms, B_runs dataframe), one line per path in each panel."""
    fig, axes = plt.subplots(1, 2, figsize=(W_IN, 2.5), layout="constrained")
    specs = [(axes[0], "bbr_share", 100, STYLE["bbr"]["color"], "BBR goodput share (%)", "{:.1f}%"),
             (axes[1], "excess_rtt_p95", 1, STYLE["cubic"]["color"], "P95 excess RTT (ms)", "{:.1f}")]
    multi = len(paths) > 1
    for ax, col, scale, color, ylab, fmt in specs:
        meds = []
        for j, (rtt_ms, B) in enumerate(paths):
            qs = sorted(B.queue_bdp.unique())
            x = np.arange(len(qs))
            ps = PATH_STYLE.get(rtt_ms, PATH_STYLE[50])
            med = [runs_and_median(ax, xi, B[B.queue_bdp == q][col] * scale, dict(color=color), 0.56)
                   for xi, q in zip(x, qs)]
            ax.plot(x, med, color=color, lw=1.9, ls=ps["ls"], marker=ps["marker"], ms=6.5,
                    alpha=ps["alpha"], zorder=4, label=f"{rtt_ms:g} ms RTT" if multi else None)
            meds.append((med, ps["alpha"]))
        # At each queue size the higher path is labelled above and the lower below, on the
        # side away from the lines: the share falls with queue size and the delay rises.
        side = 1 if col == "bbr_share" else -1
        for i in range(len(meds[0][0])):
            vals = [m[i] for m, _ in meds]
            for j, (med, alpha) in enumerate(meds):
                top = vals[j] == max(vals)
                dx = 6 * side if top else -6 * side
                ax.annotate(fmt.format(med[i]), (i, med[i]),
                            xytext=(dx, 8 if top else -8), textcoords="offset points",
                            ha="left" if dx > 0 else "right", va="bottom" if top else "top",
                            color=color, fontsize=8, fontweight="bold", alpha=alpha)
        ax.set_xticks(range(len(qs)))
        ax.set_xticklabels([f"{q:g}" for q in qs])
        ax.set_xlim(-0.55, len(qs) - 0.45)
        ax.set_xlabel("Queue size (BDP)")
        ax.set_ylabel(ylab)
    a = axes[0]
    a.axhline(50, color=REF, ls=":", lw=1.2, zorder=1)
    a.set_ylim(0, 112)
    a.set_yticks([0, 25, 50, 75, 100])
    a.yaxis.get_gridlines()[2].set_visible(False)  # the dotted 50% line replaces it
    axes[1].set_ylim(-25, 222)
    axes[1].set_yticks([0, 50, 100, 150, 200])
    if multi:
        axes[0].legend(loc="lower left", fontsize=8, handlelength=2.6)
        axes[1].legend(loc="upper left", fontsize=8, handlelength=2.6)
    fig.savefig(out / "competition.pdf")
    plt.close(fig)


def main():
    repo = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default=repo / "analysis" / "out", type=Path)
    ap.add_argument("--tables10", type=Path, help="analyze.py output for the 10 ms path")
    ap.add_argument("--out", default=repo / "final_draft" / "report_source" / "figures", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    tabs = [(50, args.tables)] + ([(10, args.tables10)] if args.tables10 else [])
    loss_goodput([(r, pd.read_csv(t / "A_runs.csv")) for r, t in tabs
                  if (t / "A_runs.csv").exists()], args.out)
    competition([(r, pd.read_csv(t / "B_runs.csv")) for r, t in tabs
                 if (t / "B_runs.csv").exists()], args.out)
    print(f"wrote {args.out / 'loss-goodput.pdf'} and {args.out / 'competition.pdf'}")


if __name__ == "__main__":
    main()
