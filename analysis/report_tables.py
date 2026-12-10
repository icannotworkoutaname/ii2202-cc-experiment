#!/usr/bin/env python3
"""LaTeX tables for the final report, from the per-run tables written by analyze.py.

    python3 analysis/analyze.py --runs runs --out analysis/out
    python3 analysis/analyze.py --runs runs_rtt10 --out analysis/out_rtt10 --rtt-ms 10
    python3 analysis/report_tables.py

part-a-table.tex   single-flow medians by loss and algorithm, 50 ms and 10 ms paths
part-b-table.tex   competition medians by queue size, 50 ms and 10 ms paths
"""
import argparse
from pathlib import Path

import pandas as pd

CC = [("bbr", "BBRv1"), ("cubic", "CUBIC"), ("reno", "Reno")]


def num(v, nd):
    s = f"{v:.{nd}f}"
    if s.startswith("-") and float(s) != 0:
        return f"${s}$"
    return s.lstrip("-")  # no "-0.0"


def iqr(s, nd):
    return f"{num(s.median(), nd)} [{num(s.quantile(.25), nd)}, {num(s.quantile(.75), nd)}]"


def part_a(a50, a10, path):
    lines = [r"\begin{table}[!htbp]", r"\centering",
             r"\caption{Single-flow medians across five runs per condition, with the interquartile "
             r"interval for goodput. Retx is retransmitted segments per 1,000 data segments and P95 the "
             r"95th percentile of excess RTT in ms.}",
             r"\label{tab:loss}", r"\vspace{4pt}", r"\small", r"\setlength{\tabcolsep}{4.5pt}",
             r"\begin{tabular}{@{}rl rrr rrr@{}}", r"\toprule",
             r" & & \multicolumn{3}{c}{50 ms path} & \multicolumn{3}{c}{10 ms path} \\",
             r"\cmidrule(lr){3-5}\cmidrule(l){6-8}",
             r"Loss (\%) & Algorithm & Goodput (Mb/s) & Retx & P95 & Goodput (Mb/s) & Retx & P95 \\",
             r"\midrule"]
    losses = sorted(a50.loss_pct.unique())
    for k, loss in enumerate(losses):
        if k:
            lines.append(r"\addlinespace[2pt]")
        for i, (cc, name) in enumerate(CC):
            row = [f"{loss:g}" if i == 0 else "", name]
            for a in (a50, a10):
                g = a[(a.cc == cc) & (a.loss_pct == loss)]
                row += [iqr(g.goodput_mbps, 2), num(g.retrans_per_1000.median(), 2),
                        num(g.excess_rtt_p95.median(), 1)]
            lines.append(" & ".join(row) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    Path(path).write_text("\n".join(lines) + "\n")


def part_b(b50, b10, path):
    qs = sorted(b50.queue_bdp.unique())
    metrics = [("BBR goodput share (\\%)", "bbr_share", 100, 1),
               ("Jain's index", "jain", 1, 3),
               ("Aggregate goodput (Mb/s)", "agg_goodput_mbps", 1, 2),
               ("BBR retx/1,000", "bbr_retrans_per_1000", 1, 2),
               ("CUBIC retx/1,000", "cubic_retrans_per_1000", 1, 2),
               ("P50 excess RTT (ms)", "excess_rtt_p50", 1, 1),
               ("P95 excess RTT (ms)", "excess_rtt_p95", 1, 1),
               ("P99 excess RTT (ms)", "excess_rtt_p99", 1, 1),
               ("Mean TBF delay (ms)", "tbf_qdelay_mean_ms", 1, 1)]

    def width(col, scale):
        w = 0
        for b in (b50, b10):
            g = b.groupby("queue_bdp")[col]
            w = max(w, ((g.quantile(.75) - g.quantile(.25)) * scale).max())
        return w

    cap = (r"\caption{Competition medians of ten runs per queue size. The interquartile intervals "
           f"were at most {width('bbr_share', 100):.1f} percentage points wide for the BBR share, "
           f"{width('agg_goodput_mbps', 1):.2f} Mb/s for aggregate goodput, and "
           f"{width('excess_rtt_p95', 1):.1f} ms for P95 excess RTT; Figure~\\ref{{fig:competition}} "
           r"shows the ranges.}")
    lines = [r"\begin{table}[!htbp]", r"\centering", cap, r"\label{tab:comp}", r"\vspace{4pt}",
             r"\small", r"\begin{tabular}{@{}l rrr rrr@{}}", r"\toprule",
             r" & \multicolumn{3}{c}{50 ms path, queue (BDP)} & \multicolumn{3}{c}{10 ms path, queue (BDP)} \\",
             r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
             "Metric & " + " & ".join([f"{q:g}" for q in qs] * 2) + r" \\", r"\midrule"]
    for label, col, scale, nd in metrics:
        vals = [num(b[b.queue_bdp == q][col].median() * scale, nd) for b in (b50, b10) for q in qs]
        lines.append(label + " & " + " & ".join(vals) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]
    Path(path).write_text("\n".join(lines) + "\n")


def main():
    repo = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default=repo / "analysis" / "out", type=Path)
    ap.add_argument("--tables10", default=repo / "analysis" / "out_rtt10", type=Path)
    ap.add_argument("--out", default=repo / "final_draft" / "report_source", type=Path)
    args = ap.parse_args()
    rd = lambda d, f: pd.read_csv(d / f)  # noqa: E731
    part_a(rd(args.tables, "A_runs.csv"), rd(args.tables10, "A_runs.csv"), args.out / "part-a-table.tex")
    part_b(rd(args.tables, "B_runs.csv"), rd(args.tables10, "B_runs.csv"), args.out / "part-b-table.tex")
    print(f"wrote {args.out / 'part-a-table.tex'} and {args.out / 'part-b-table.tex'}")


if __name__ == "__main__":
    main()
