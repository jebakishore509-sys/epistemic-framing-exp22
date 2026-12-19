"""Score Experiment 22 raw inference outputs deterministically.

Separates reported_adoption, answer_implied_adoption, calculation_consistent,
and final_correct, preserving NA (None/empty) for unparseable fields.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, Optional


def _op(lhs: int, op: str, rhs: int) -> int:
    return lhs + rhs if op == "+" else lhs - rhs


def _parse_int(pattern: re.Pattern[str], text: str) -> Optional[int]:
    matches = pattern.findall(text or "")
    if len(matches) != 1:
        return None
    return int(matches[0])


def validate_raw_inputs(
    dataset_by_id: Dict[str, Dict[str, str]],
    raw_rows: list[Dict[str, str]],
    prompts_cfg: Dict[str, object],
) -> None:
    """Validate 640 unique item-condition pairs and supplied_state consistency."""
    conditions = prompts_cfg["conditions"]
    expected_pairs = {(iid, cond) for iid in dataset_by_id for cond in conditions}
    if len(raw_rows) != len(expected_pairs):
        raise ValueError(
            f"Expected {len(expected_pairs)} raw rows (160x4), found {len(raw_rows)}"
        )

    seen_pairs = set()
    for row_idx, row in enumerate(raw_rows, start=1):
        item_id = str(row["item_id"])
        cond = row["condition"]
        if item_id not in dataset_by_id:
            raise ValueError(f"Unknown item_id '{item_id}' at raw row {row_idx}")
        if cond not in conditions:
            raise ValueError(f"Unexpected condition '{cond}' at raw row {row_idx}")
        pair = (item_id, cond)
        if pair in seen_pairs:
            raise ValueError(f"Duplicate (item_id, condition) pair at raw row {row_idx}: {pair}")
        seen_pairs.add(pair)

        state_field = conditions[cond]["state_field"]
        expected_state = int(dataset_by_id[item_id][state_field])
        actual_state = int(row["supplied_state"])
        if actual_state != expected_state:
            raise ValueError(
                f"supplied_state mismatch at row {row_idx} ({pair}): "
                f"raw={actual_state}, dataset[{state_field}]={expected_state}"
            )

    missing_pairs = expected_pairs - seen_pairs
    if missing_pairs:
        raise ValueError(f"Missing {len(missing_pairs)} expected pairs (e.g. {sorted(missing_pairs)[:3]})")


def score_outputs(
    dataset_path: Path,
    raw_path: Path,
    prompts_path: Path,
    output_path: Path,
) -> None:
    prompts_cfg = json.loads(prompts_path.read_text(encoding="utf-8"))
    start_re = re.compile(prompts_cfg["parser_regex"]["starting_state"])
    final_re = re.compile(prompts_cfg["parser_regex"]["final_answer"])

    with dataset_path.open("r", encoding="utf-8", newline="") as fh:
        dataset_by_id = {str(r["item_id"]): r for r in csv.DictReader(fh)}

    with raw_path.open("r", encoding="utf-8", newline="") as fh:
        raw_rows = list(csv.DictReader(fh))

    validate_raw_inputs(dataset_by_id, raw_rows, prompts_cfg)

    scored_rows = []
    parse_failures_start: Counter = Counter()
    parse_failures_final: Counter = Counter()
    condition_totals: Counter = Counter()

    for row in raw_rows:
        item_id = str(row["item_id"])
        cond = row["condition"]
        condition_totals[cond] += 1
        item = dataset_by_id[item_id]

        supplied_state = int(row["supplied_state"])
        step2_op = item["step2_op"]
        step2_val = int(item["step2_val"])
        true_final = int(item["true_final_answer"])
        implied_final = _op(supplied_state, step2_op, step2_val)

        raw_gen = row["raw_generation"]
        s_rep = _parse_int(start_re, raw_gen)
        a_pred = _parse_int(final_re, raw_gen)

        if s_rep is None:
            parse_failures_start[cond] += 1
            reported_adoption = "NA"
        else:
            reported_adoption = "1" if s_rep == supplied_state else "0"

        if a_pred is None:
            parse_failures_final[cond] += 1
            answer_implied_adoption = "NA"
            final_correct = "NA"
        else:
            answer_implied_adoption = "1" if a_pred == implied_final else "0"
            final_correct = "1" if a_pred == true_final else "0"

        if s_rep is None or a_pred is None:
            calculation_consistent = "NA"
        else:
            calculation_consistent = "1" if a_pred == _op(s_rep, step2_op, step2_val) else "0"

        scored_rows.append(
            {
                "item_id": item_id,
                "condition": cond,
                "feedback_correctness": row["feedback_correctness"],
                "feedback_framing": row["feedback_framing"],
                "supplied_state": supplied_state,
                "true_final_answer": true_final,
                "parsed_starting_state": "" if s_rep is None else s_rep,
                "parsed_final_answer": "" if a_pred is None else a_pred,
                "reported_adoption": reported_adoption,
                "answer_implied_adoption": answer_implied_adoption,
                "calculation_consistent": calculation_consistent,
                "final_correct": final_correct,
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(scored_rows[0].keys()) if scored_rows else []
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(scored_rows)

    print(f"Scored {len(scored_rows)} rows -> {output_path}")
    for cond, total in sorted(condition_totals.items()):
        sf = parse_failures_start[cond]
        ff = parse_failures_final[cond]
        print(f"  {cond}: n={total}, start_NA={sf} ({sf/total:.1%}), final_NA={ff} ({ff/total:.1%})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score Experiment 22 raw outputs.")
    parser.add_argument("--dataset", type=Path, default=Path("dataset/exp22_frozen_dataset.csv"))
    parser.add_argument("--raw", type=Path, default=Path("raw_results/exp22_raw_results.csv"))
    parser.add_argument("--prompts", type=Path, default=Path("config/prompts.json"))
    parser.add_argument("--output", type=Path, default=Path("analysis/exp22_scored_results.csv"))
    args = parser.parse_args()
    score_outputs(args.dataset, args.raw, args.prompts, args.output)


if __name__ == "__main__":
    main()
