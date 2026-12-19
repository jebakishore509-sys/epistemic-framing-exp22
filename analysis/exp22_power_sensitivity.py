"""Reproducible exact McNemar power-sensitivity analysis for Experiment 22.

Computes exact two-sided unconditional McNemar power over all d = 1..N (no truncation)
across hypothetical sensitivity assumptions for paired discordance rates and net
differences. Does not assume 80% power a priori.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Dict, Iterable, List


TOL = 1e-12


def _log_binom_pmf(k: int, n: int, p: float) -> float:
    if p == 0.0:
        return 0.0 if k == 0 else float("-inf")
    if p == 1.0:
        return 0.0 if k == n else float("-inf")
    log_c = math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    return log_c + k * math.log(p) + (n - k) * math.log(1.0 - p)


def _binom_pmf(k: int, n: int, p: float) -> float:
    lp = _log_binom_pmf(k, n, p)
    return 0.0 if lp == float("-inf") else math.exp(lp)


def exact_mcnemar_two_sided_pvalue(b: int, n_disc: int) -> float:
    """Two-sided exact binomial test p-value for p = 0.5."""
    if n_disc == 0:
        return 1.0
    k = min(b, n_disc - b)
    tail = sum(_binom_pmf(i, n_disc, 0.5) for i in range(0, k + 1))
    return min(1.0, 2.0 * tail)


def unconditional_mcnemar_power(
    n: int, p_disc: float, delta: float, alpha: float = 0.05
) -> float:
    """Exact unconditional power of two-sided exact McNemar test (zero truncation).

    Args:
        n: Total paired sample size (n >= 1).
        p_disc: Hypothetical paired discordance probability p_10 + p_01 in (0, 1].
        delta: Hypothetical net paired difference p_10 - p_01 with |delta| <= p_disc.
        alpha: Two-sided significance level in (0, 1).
    """
    if not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be a positive integer, got {n}")
    if not (0.0 < p_disc <= 1.0):
        raise ValueError(f"p_disc must be in (0, 1], got {p_disc}")
    if not (0.0 < alpha < 1.0):
        raise ValueError(f"alpha must be in (0, 1), got {alpha}")
    if abs(delta) > p_disc + TOL:
        raise ValueError(f"|delta| ({abs(delta)}) cannot exceed p_disc ({p_disc}).")

    p_10 = max(0.0, min(1.0, 0.5 * (p_disc + delta)))
    p_01 = max(0.0, min(1.0, 0.5 * (p_disc - delta)))
    cond_p = p_10 / (p_10 + p_01)

    power = 0.0
    for d in range(1, n + 1):
        p_d = _binom_pmf(d, n, p_disc)
        rej_prob = 0.0
        for b in range(0, d + 1):
            if exact_mcnemar_two_sided_pvalue(b, d) <= alpha:
                rej_prob += _binom_pmf(b, d, cond_p)
        power += p_d * rej_prob
    return power


def run_grid(
    ns: Iterable[int],
    p_discs: Iterable[float],
    deltas: Iterable[float],
    alpha: float = 0.05,
) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    print(f"Hypothetical Power Sensitivity Assumptions — Exact Two-Sided McNemar (alpha={alpha}, no truncation)")
    print(f"{'N':>5} | {'p_disc':>7} | {'delta':>6} | {'p_10':>6} | {'p_01':>6} | {'Power':>7}")
    print("-" * 52)
    for n in ns:
        for p_disc in p_discs:
            for delta in deltas:
                if abs(delta) > p_disc + TOL:
                    continue
                p_10 = max(0.0, min(1.0, 0.5 * (p_disc + delta)))
                p_01 = max(0.0, min(1.0, 0.5 * (p_disc - delta)))
                pwr = unconditional_mcnemar_power(n, p_disc, delta, alpha=alpha)
                print(f"{n:5d} | {p_disc:7.2f} | {delta:6.2f} | {p_10:6.3f} | {p_01:6.3f} | {pwr:7.4f}")
                rows.append(
                    {
                        "scenario_type": "hypothetical_sensitivity_assumption",
                        "N": n,
                        "alpha": alpha,
                        "p_disc": f"{p_disc:.4f}",
                        "delta": f"{delta:.4f}",
                        "p_10": f"{p_10:.4f}",
                        "p_01": f"{p_01:.4f}",
                        "exact_power": f"{pwr:.6f}",
                    }
                )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Experiment 22 power sensitivity analysis.")
    parser.add_argument("--ns", type=int, nargs="+", default=[100, 160, 200])
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("analysis/exp22_power_sensitivity.csv"),
    )
    args = parser.parse_args()

    rows = run_grid(
        ns=args.ns,
        p_discs=(0.15, 0.25, 0.35),
        deltas=(0.05, 0.08, 0.10, 0.12, 0.15),
        alpha=args.alpha,
    )
    if not rows:
        raise ValueError("Generated power sensitivity grid is empty; check (ns, p_discs, deltas).")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved {len(rows)} hypothetical sensitivity scenarios to {args.output}")


if __name__ == "__main__":
    main()
