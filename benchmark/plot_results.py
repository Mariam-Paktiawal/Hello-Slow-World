#!/usr/bin/env python3
"""
plot_results.py: analyze fork/exit benchmark results and generate plots.

Usage:
    python3 plot_results.py <stock.csv> <singly.csv> <output_dir>
"""

import sys
import csv
import os
import math
from collections import defaultdict


def read_csv(path):
    # Run 0 is discarded as a warmup.
    data = defaultdict(list)
    with open(path) as f:
        for row in csv.reader(f):
            if len(row) < 4:
                continue
            try:
                n = int(row[0])
                if int(row[1]) == 0:
                    continue
                data[n].append(int(row[2]) + int(row[3]))
            except ValueError:
                continue
    return dict(data)


def mean(values):
    return sum(values) / len(values) if values else 0.0


def stdev(values):
    if len(values) < 2:
        return 0.0
    m = mean(values)
    return math.sqrt(sum((x - m) ** 2 for x in values) / (len(values) - 1))


def welch_t_test(a, b):
    try:
        from scipy.stats import ttest_ind
        return ttest_ind(a, b, equal_var=False, alternative='greater')
    except ImportError:
        pass

    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return 0.0, 1.0
    m1, m2 = mean(a), mean(b)
    v1 = sum((x - m1) ** 2 for x in a) / (n1 - 1)
    v2 = sum((x - m2) ** 2 for x in b) / (n2 - 1)
    se = math.sqrt(v1 / n1 + v2 / n2)
    if se == 0:
        return 0.0, 1.0
    t = (m1 - m2) / se
    p = 0.5 * math.erfc(t / math.sqrt(2))
    return t, p


def main():
    if len(sys.argv) < 4:
        print(f"Usage: {sys.argv[0]} <stock.csv> <singly.csv> <output_dir>",
              file=sys.stderr)
        sys.exit(1)

    stock_path = sys.argv[1]
    singly_path = sys.argv[2]
    output_dir = sys.argv[3]

    os.makedirs(output_dir, exist_ok=True)

    stock = read_csv(stock_path)
    singly = read_csv(singly_path)

    all_ns = sorted(set(list(stock.keys()) + list(singly.keys())))

    if not all_ns:
        print("Error: no data found in input CSV files.", file=sys.stderr)
        sys.exit(1)

    csv_path = os.path.join(output_dir, 'exit_latency.csv')
    with open(csv_path, 'w') as f:
        f.write('n,stock_mean_us,stock_stdev_us,'
                'singly_mean_us,singly_stdev_us,'
                'ratio,t_stat,p_value\n')
        for n in all_ns:
            s = stock.get(n, [0])
            sl = singly.get(n, [0])
            sm, ss = mean(s), stdev(s)
            slm, sls = mean(sl), stdev(sl)
            ratio = slm / sm if sm > 0 else float('inf')
            t, p = welch_t_test(sl, s)
            f.write(f'{n},{sm:.1f},{ss:.1f},'
                    f'{slm:.1f},{sls:.1f},'
                    f'{ratio:.2f},{t:.4f},{p:.6f}\n')

    print(f"Summary written to {csv_path}")

    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        stock_means = [mean(stock.get(n, [0])) for n in all_ns]
        singly_means = [mean(singly.get(n, [0])) for n in all_ns]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        ax1.plot(all_ns, stock_means, 'b-o',
                 label='Stock (doubly-linked)', linewidth=2)
        ax1.plot(all_ns, singly_means, 'r-s',
                 label='Singly-linked', linewidth=2)
        ax1.set_xlabel('Number of Processes (N)')
        ax1.set_ylabel('Kernel Time (fork + exit) (us)')
        ax1.set_title('Fork/Exit Kernel Overhead: Stock vs Singly-Linked')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        ratios = [sl / s if s > 0 else 0
                  for s, sl in zip(stock_means, singly_means)]
        ax2.plot(all_ns, ratios, 'g-^', linewidth=2)
        ax2.set_xlabel('Number of Processes (N)')
        ax2.set_ylabel('Slowdown Ratio (singly / stock)')
        ax2.set_title('Slowdown Factor vs Process Count')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        png_path = os.path.join(output_dir, 'scaling_curve.png')
        plt.savefig(png_path, dpi=150)
        print(f"Plot written to {png_path}")

    except ImportError:
        print("Warning: matplotlib not available, skipping plot generation",
              file=sys.stderr)


if __name__ == '__main__':
    main()
