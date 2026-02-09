#!/usr/bin/env python3
"""Validate student's submitted exit_latency.csv file."""

import csv
import sys


def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <exit_latency.csv>", file=sys.stderr)
        sys.exit(1)

    csv_path = sys.argv[1]

    try:
        with open(csv_path) as f:
            reader = csv.DictReader(f)

            required = ['n', 'stock_mean_us', 'singly_mean_us', 'ratio']
            if not all(col in reader.fieldnames for col in required):
                print(f"FAIL: CSV missing required columns. Expected: {required}")
                print(f"      Found: {reader.fieldnames}")
                sys.exit(1)

            rows = list(reader)
            if len(rows) < 2:
                print("FAIL: CSV must have at least 2 data rows.")
                sys.exit(1)

            print(f"{'N':>6}  {'Stock (us)':>12}  {'Singly (us)':>12}  {'Ratio':>8}")
            print('-' * 50)

            ratios = []
            slower_count = 0
            for row in rows:
                try:
                    n = int(row['n'])
                    stock = float(row['stock_mean_us'])
                    singly = float(row['singly_mean_us'])
                    ratio = float(row['ratio'])

                    print(f"{n:>6}  {stock:>12.1f}  {singly:>12.1f}  {ratio:>8.2f}")

                    ratios.append(ratio)
                    if ratio > 1.0:
                        slower_count += 1

                except (ValueError, KeyError) as e:
                    print(f"FAIL: Invalid data in row: {row}")
                    print(f"      Error: {e}")
                    sys.exit(1)

            print()

            if slower_count < len(ratios) / 2:
                print(f"FAIL: Sabotaged kernel should be slower in most test cases.")
                print(f"      Only {slower_count}/{len(ratios)} cases show ratio > 1.0")
                sys.exit(1)

            avg_ratio = sum(ratios) / len(ratios)
            if avg_ratio <= 1.0:
                print(f"FAIL: Average ratio {avg_ratio:.2f} should be > 1.0")
                sys.exit(1)

            print(f"PASS: Student results show sabotaged kernel is slower.")
            print(f"      Slower in {slower_count}/{len(ratios)} cases, average ratio: {avg_ratio:.2f}")

    except FileNotFoundError:
        print(f"FAIL: File not found: {csv_path}")
        sys.exit(1)
    except Exception as e:
        print(f"FAIL: Error reading CSV: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
