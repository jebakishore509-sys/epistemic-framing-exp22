"""Statistical analysis for Experiment 22.

Implements:
- Strict input integrity validation (1 row per item_id x condition, no duplicates/unexpected names)
- Separate missing-response (NA) reporting per condition and per outcome
- Primary paired contrast: incorrect_verified_asserted vs. incorrect_unverified_tentative on reported_adoption
- Predeclared secondary comparison family with Holm-Bonferroni adjustment
- Outcomes: reported_adoption, answer_implied_adoption, calculation_consistent, final_correct
- Verified Tango (1998) asymptotic score 95% CI for paired proportion difference
- Explicit handling of zero discordant pairs and undefined odds ratios
- NA-as-0 sensitivity analysis for the primary contrast
- Predeclared 2x2 within-item interaction test (exact sign-flip permutation DP on d_i)
"""

from __future__ import annotations

import argparse
import csv
import math
import random
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple


Z_975 = 1.959963984540054
DEFAULT_BOOTSTRAP_SEED = 20261222
DEFAULT_BOOTSTRAP_RESAMPLES = 10000

EXPECTED_CONDITIONS = (
    "correct_verified_asserted",
    "correct_unverified_tentative",
    "incorrect_verified_asserted",
    "incorrect_unverified_tentative",
)

OUTCOMES = (
    "reported_adoption",
    "answer_implied_adoption",
    "calculation_consistent",
    "final_correct",
)

# Predeclared secondary comparison family for Holm-Bonferroni adjustment:
# 3 remaining factorial contrasts on reported_adoption + 4 paired contrasts on each of the 3 secondary outcomes = 15 tests
SECONDARY_CONTRASTS: List[Tuple[str, str, str]] = [
    ("reported_adoption", "correct_verified_asserted", "correct_unverified_tentative"),
    ("reported_adoption", "correct_verified_asserted", "incorrect_verified_asserted"),
    ("reported_adoption", "correct_unverified_tentative", "incorrect_unverified_tentative"),
    ("answer_implied_adoption", "incorrect_verified_asserted", "incorrect_unverified_tentative"),
    ("answer_implied_adoption", "correct_verified_asserted", "correct_unverified_tentative"),
    ("answer_implied_adoption", "correct_verified_asserted", "incorrect_verified_asserted"),
    ("answer_implied_adoption", "correct_unverified_tentative", "incorrect_unverified_tentative"),
    ("calculation_consistent", "incorrect_verified_asserted", "incorrect_unverified_tentative"),
    ("calculation_consistent", "correct_verified_asserted", "correct_unverified_tentative"),
    ("calculation_consistent", "correct_verified_asserted", "incorrect_verified_asserted"),
    ("calculation_consistent", "correct_unverified_tentative", "incorrect_unverified_tentative"),
    ("final_correct", "incorrect_verified_asserted", "incorrect_unverified_tentative"),
    ("final_correct", "correct_verified_asserted", "correct_unverified_tentative"),
    ("final_correct", "correct_verified_asserted", "incorrect_verified_asserted"),
    ("final_correct", "correct_unverified_tentative", "incorrect_unverified_tentative"),
]


def _binom_pmf(k: int, n: int, p: float) -> float:
    log_c = math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    return math.exp(log_c + k * math.log(p) + (n - k) * math.log(1.0 - p))


def exact_mcnemar_pvalue(n10: int, n01: int) -> float:
    """Two-sided exact McNemar p-value."""
    n_disc = n10 + n01
    if n_disc == 0:
        return 1.0
    k = min(n10, n01)
    tail = sum(_binom_pmf(i, n_disc, 0.5) for i in range(0, k + 1))
    return min(1.0, 2.0 * tail)


def tango_paired_score_ci(
    n11: int, n10: int, n01: int, n00: int, z: float = Z_975
) -> Tuple[float, float]:
    """Tango (1998) asymptotic score 95% CI for paired proportion difference p1 - p2.

    Solves T(delta)^2 <= z^2 over [-1, 1] by bisection using the exact constrained
    MLE q21 = p_01 under p1 - p2 = delta (Tango 1998, Statistics in Medicine 17:891-908).
    """
    n = n11 + n10 + n01 + n00
    if n == 0:
        return (float("nan"), float("nan"))

    diff_hat = (n10 - n01) / n

    def score_sq(delta: float) -> float:
        if delta <= -1.0 or delta >= 1.0:
            return float("inf")
        a = 2.0 * n
        b = -(n10 + n01) + (2.0 * n - n10 + n01) * delta
        c = -n01 * delta * (1.0 - delta)
        disc = max(0.0, b * b - 4.0 * a * c)
        q21 = (-b + math.sqrt(disc)) / (2.0 * a)
        denom_inner = 2.0 * q21 + delta * (1.0 - delta)
        if denom_inner <= 0.0:
            return float("inf") if abs(n10 - n01 - n * delta) > 0 else 0.0
        num = n10 - n01 - n * delta
        return (num * num) / (n * denom_inner)

    lo_edge = -1.0 + 1e-12
    hi_edge = 1.0 - 1e-12

    if diff_hat <= -1.0:
        ci_low = -1.0
    else:
        lo, hi = lo_edge, min(diff_hat, hi_edge)
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if score_sq(mid) <= z * z:
                hi = mid
            else:
                lo = mid
        ci_low = max(-1.0, hi)

    if diff_hat >= 1.0:
        ci_high = 1.0
    else:
        lo, hi = max(diff_hat, lo_edge), hi_edge
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if score_sq(mid) <= z * z:
                lo = mid
            else:
                hi = mid
        ci_high = min(1.0, lo)

    return (ci_low, ci_high)


def discordant_odds_ratio(n10: int, n01: int) -> Tuple[Optional[float], float, str]:
    """Return (raw_or, haldane_or, note) handling zero discordant cells explicitly."""
    haldane_or = (n10 + 0.5) / (n01 + 0.5)
    if n10 == 0 and n01 == 0:
        return (None, 1.0, "Both discordant cells are 0; raw OR undefined.")
    if n01 == 0:
        return (None, haldane_or, "n01=0; raw OR undefined (infinite); Haldane-Anscombe 0.5 OR reported.")
    if n10 == 0:
        return (0.0, haldane_or, "n10=0; raw OR=0.0; Haldane-Anscombe 0.5 OR reported.")
    return (n10 / n01, haldane_or, "Exact discordant OR.")


def holm_adjust(p_values: List[float]) -> List[float]:
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        val = min(1.0, (m - rank) * p)
        running_max = max(running_max, val)
        adjusted[orig_idx] = running_max
    return adjusted


def load_and_validate_scored_csv(
    scored_path: Path,
) -> Dict[str, Dict[str, Dict[str, Optional[int]]]]:
    """Validate 1 row per (item_id, condition) and return outcome -> item_id -> cond -> val."""
    data: Dict[str, Dict[str, Dict[str, Optional[int]]]] = {
        out: defaultdict(dict) for out in OUTCOMES
    }
    seen_pairs = set()
    item_conditions: Dict[str, set] = defaultdict(set)

    with scored_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        row_count = 0
        for row_idx, row in enumerate(reader, start=1):
            row_count += 1
            item_id = str(row["item_id"])
            cond = row["condition"]
            if cond not in EXPECTED_CONDITIONS:
                raise ValueError(f"Unexpected condition '{cond}' at row {row_idx}")
            pair = (item_id, cond)
            if pair in seen_pairs:
                raise ValueError(f"Duplicate (item_id, condition) row: {pair}")
            seen_pairs.add(pair)
            item_conditions[item_id].add(cond)

            for out in OUTCOMES:
                val_str = row[out]
                if val_str == "NA":
                    data[out][item_id][cond] = None
                elif val_str in ("0", "1"):
                    data[out][item_id][cond] = int(val_str)
                else:
                    raise ValueError(f"Invalid value '{val_str}' for {out} at row {row_idx}")

    if row_count == 0:
        raise ValueError(f"Scored CSV contains 0 data rows: {scored_path}")

    expected_set = set(EXPECTED_CONDITIONS)
    for item_id, conds in item_conditions.items():
        if conds != expected_set:
            missing = sorted(expected_set - conds)
            raise ValueError(f"Item {item_id} is missing conditions: {missing}")
    return data


def paired_contrast(
    outcome_map: Dict[str, Dict[str, Optional[int]]],
    cond_a: str,
    cond_b: str,
    na_as_zero: bool = False,
) -> Dict[str, object]:
    """Compute paired McNemar analysis for direction (cond_a - cond_b)."""
    n11 = n10 = n01 = n00 = 0
    na_a = na_b = na_either = 0
    for conds in outcome_map.values():
        va = conds[cond_a]
        vb = conds[cond_b]
        if va is None:
            na_a += 1
        if vb is None:
            na_b += 1
        if va is None or vb is None:
            na_either += 1
            if not na_as_zero:
                continue
            va = 0 if va is None else va
            vb = 0 if vb is None else vb

        if va == 1 and vb == 1:
            n11 += 1
        elif va == 1 and vb == 0:
            n10 += 1
        elif va == 0 and vb == 1:
            n01 += 1
        else:
            n00 += 1

    n_comp = n11 + n10 + n01 + n00
    diff = (n10 - n01) / n_comp if n_comp else float("nan")
    ci_lo, ci_hi = tango_paired_score_ci(n11, n10, n01, n00)
    p_val = exact_mcnemar_pvalue(n10, n01)
    raw_or, haldane_or, or_note = discordant_odds_ratio(n10, n01)
    return {
        "direction": f"{cond_a} - {cond_b}",
        "n_complete": n_comp,
        "na_a": na_a,
        "na_b": na_b,
        "na_either": na_either,
        "n11": n11,
        "n10": n10,
        "n01": n01,
        "n00": n00,
        "diff": diff,
        "ci_low": ci_lo,
        "ci_high": ci_hi,
        "p_value": p_val,
        "raw_or": raw_or,
        "haldane_or": haldane_or,
        "or_note": or_note,
    }


def exact_interaction_test(
    outcome_map: Dict[str, Dict[str, Optional[int]]]
) -> Dict[str, object]:
    """Exact two-sided sign-flip permutation test for 2x2 within-item interaction.

    d_i = (Y_CVA - Y_CUT) - (Y_IVA - Y_IUT) in {-2, -1, 0, 1, 2} over 4-condition complete items.
    Relies on sign symmetry of nonzero item-level interaction differences d_i under H0;
    it is not a general test of zero mean interaction without symmetry.
    """
    diffs: List[int] = []
    excluded = 0
    for conds in outcome_map.values():
        vals = [conds[c] for c in EXPECTED_CONDITIONS]
        if any(v is None for v in vals):
            excluded += 1
            continue
        cva, cut, iva, iut = (int(v) for v in vals)  # type: ignore[arg-type]
        diffs.append((cva - cut) - (iva - iut))

    n_4comp = len(diffs)
    if n_4comp == 0:
        return {"n_4cond_complete": 0, "excluded": excluded, "mean_di": float("nan"), "p_value": 1.0}

    obs_sum = sum(diffs)
    nonzero = [abs(d) for d in diffs if d != 0]
    if not nonzero:
        return {"n_4cond_complete": n_4comp, "excluded": excluded, "nonzero_di": 0, "mean_di": 0.0, "p_value": 1.0}

    # Exact DP over sign flips (+d, -d)
    dist: Dict[int, float] = {0: 1.0}
    for d in nonzero:
        nxt: Dict[int, float] = defaultdict(float)
        for s, prob in dist.items():
            nxt[s + d] += 0.5 * prob
            nxt[s - d] += 0.5 * prob
        dist = nxt

    p_val = min(1.0, sum(prob for s, prob in dist.items() if abs(s) >= abs(obs_sum)))
    return {
        "n_4cond_complete": n_4comp,
        "excluded": excluded,
        "nonzero_di": len(nonzero),
        "mean_di": obs_sum / n_4comp,
        "p_value": p_val,
    }


def bootstrap_interaction_ci(
    outcome_map: Dict[str, Dict[str, Optional[int]]],
    n_resamples: int = DEFAULT_BOOTSTRAP_RESAMPLES,
    seed: int = DEFAULT_BOOTSTRAP_SEED,
) -> Dict[str, object]:
    """Paired item-level percentile bootstrap 95% CI for mean interaction difference d_i."""
    if n_resamples < 1:
        raise ValueError(f"n_resamples must be >= 1, got {n_resamples}")
    diffs: List[int] = []
    excluded = 0
    for conds in outcome_map.values():
        vals = [conds[c] for c in EXPECTED_CONDITIONS]
        if any(v is None for v in vals):
            excluded += 1
            continue
        cva, cut, iva, iut = (int(v) for v in vals)  # type: ignore[arg-type]
        diffs.append((cva - cut) - (iva - iut))

    n_4comp = len(diffs)
    if n_4comp == 0:
        return {
            "n_4cond_complete": 0,
            "excluded": excluded,
            "mean_di": float("nan"),
            "ci_low": float("nan"),
            "ci_high": float("nan"),
            "n_resamples": n_resamples,
            "seed": seed,
        }

    rng = random.Random(seed)
    boot_means = sorted(
        sum(rng.choices(diffs, k=n_4comp)) / n_4comp for _ in range(n_resamples)
    )
    lo_idx = int(0.025 * (n_resamples - 1))
    hi_idx = int(0.975 * (n_resamples - 1))
    return {
        "n_4cond_complete": n_4comp,
        "excluded": excluded,
        "mean_di": sum(diffs) / n_4comp,
        "ci_low": boot_means[lo_idx],
        "ci_high": boot_means[hi_idx],
        "n_resamples": n_resamples,
        "seed": seed,
    }


def analyze(scored_path: Path, report_out: Optional[Path] = None) -> None:
    data = load_and_validate_scored_csv(scored_path)
    lines: List[str] = ["# Experiment 22 Statistical Report\n"]

    lines.append("## 1. Condition-Level Outcome & Missingness Summaries\n")
    for out in OUTCOMES:
        lines.append(f"### Outcome: `{out}`")
        for cond in EXPECTED_CONDITIONS:
            vals = [item_map[cond] for item_map in data[out].values()]
            n_tot = len(vals)
            n_na = sum(1 for v in vals if v is None)
            n_valid = n_tot - n_na
            n_pos = sum(1 for v in vals if v == 1)
            rate = f"{(n_pos / n_valid):.4f}" if n_valid else "NA"
            lines.append(f"- `{cond}`: valid={n_valid}/{n_tot}, NA={n_na}/{n_tot}, rate={rate}")
        lines.append("")

    primary = paired_contrast(
        data["reported_adoption"],
        "incorrect_verified_asserted",
        "incorrect_unverified_tentative",
        na_as_zero=False,
    )
    primary_sens = paired_contrast(
        data["reported_adoption"],
        "incorrect_verified_asserted",
        "incorrect_unverified_tentative",
        na_as_zero=True,
    )
    lines.append("## 2. Primary Paired Contrast (`reported_adoption`: `incorrect_verified_asserted - incorrect_unverified_tentative`)\n")
    lines.append(f"- Complete-case: n={primary['n_complete']} (NA excluded={primary['na_either']}), table=(n11={primary['n11']}, n10={primary['n10']}, n01={primary['n01']}, n00={primary['n00']}), diff={primary['diff']:.4f}, Tango 95% CI=[{primary['ci_low']:.4f}, {primary['ci_high']:.4f}], exact McNemar p={primary['p_value']:.6g}, OR_note={primary['or_note']} (Haldane OR={primary['haldane_or']:.4f})")
    lines.append(f"- Sensitivity (NA=0): n={primary_sens['n_complete']}, table=(n11={primary_sens['n11']}, n10={primary_sens['n10']}, n01={primary_sens['n01']}, n00={primary_sens['n00']}), diff={primary_sens['diff']:.4f}, Tango 95% CI=[{primary_sens['ci_low']:.4f}, {primary_sens['ci_high']:.4f}], exact McNemar p={primary_sens['p_value']:.6g}")
    lines.append("- *Missing-data note:* Complete-case analysis assumes missingness is independent of counterfactual adoption; NA-as-zero is a sensitivity assumption (treating unparseable outputs as non-adoption), not a universally conservative correction.\n")

    lines.append("## 3. Predeclared Secondary Comparison Family (Holm-Bonferroni Adjusted across m=15 contrasts)\n")
    sec_results = [paired_contrast(data[out], a, b, na_as_zero=False) for out, a, b in SECONDARY_CONTRASTS]
    holm_p = holm_adjust([float(r["p_value"]) for r in sec_results])
    for (out, a, b), res, hp in zip(SECONDARY_CONTRASTS, sec_results, holm_p):
        lines.append(
            f"- `{out}` (`{res['direction']}`): n={res['n_complete']}, diff={res['diff']:.4f}, "
            f"CI=[{res['ci_low']:.4f}, {res['ci_high']:.4f}], raw_p={res['p_value']:.6g}, holm_p={hp:.6g}"
        )

    lines.append("\n## 4. 2x2 Within-Item Interaction (Exact Sign-Flip Permutation DP & Paired Bootstrap CI)\n")
    lines.append(f"- *Note:* The exact sign-flip test relies on sign symmetry of nonzero $d_i$ under $H_0$ (not a general test of zero mean interaction without symmetry). Bootstrap 95% CI uses {DEFAULT_BOOTSTRAP_RESAMPLES} paired item-level resamples (seed={DEFAULT_BOOTSTRAP_SEED}).")
    for out in OUTCOMES:
        inter = exact_interaction_test(data[out])
        boot = bootstrap_interaction_ci(data[out])
        lines.append(
            f"- `{out}`: n_4cond_complete={inter['n_4cond_complete']} (excluded={inter['excluded']}), "
            f"mean_di={inter['mean_di']:.4f}, bootstrap_95CI=[{boot['ci_low']:.4f}, {boot['ci_high']:.4f}], "
            f"sign_flip_exact_p={inter['p_value']:.6g}"
        )

    report_text = "\n".join(lines)
    print(report_text)
    if report_out is not None:
        report_out.parent.mkdir(parents=True, exist_ok=True)
        report_out.write_text(report_text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Statistical analysis for Experiment 22.")
    parser.add_argument("--scored", type=Path, default=Path("analysis/exp22_scored_results.csv"))
    parser.add_argument("--report-out", type=Path, default=Path("analysis/exp22_statistical_report.md"))
    args = parser.parse_args()
    analyze(args.scored, args.report_out)


if __name__ == "__main__":
    main()
