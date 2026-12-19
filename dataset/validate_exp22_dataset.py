"""Validate an Experiment 22 dataset against balance, arithmetic, and collision rules."""

from __future__ import annotations

import argparse
import csv
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List


EXPECTED_N = 160
EXPECTED_SEED = 20261222
EXPECTED_OPS = {"+", "-"}
EXPECTED_OFFSETS = {-10, -5, 5, 10}
PROBLEM_TEXT_RE = re.compile(
    r"^A (shop|library|warehouse|classroom|office|studio) has (\d+) ([a-z]+)\. "
    r"It (receives (\d+) more|sells (\d+)) ([a-z]+) and "
    r"(then receives (\d+) more|then sells (\d+)) ([a-z]+)\.$"
)
REQUIRED_COLUMNS = {
    "item_id",
    "initial",
    "step1_op",
    "step1_val",
    "true_intermediate_state",
    "step2_op",
    "step2_val",
    "remaining_operation",
    "wrong_offset",
    "wrong_intermediate_state",
    "true_final_answer",
    "adopted_wrong_final_answer",
    "problem_text",
    "dataset_seed",
}


def _calc(lhs: int, op: str, rhs: int) -> int:
    if op == "+":
        return lhs + rhs
    if op == "-":
        return lhs - rhs
    raise ValueError(f"Invalid operator: {op}")


def validate_dataset(path: Path) -> List[str]:
    """Return a list of validation error messages (empty list means valid)."""
    errors: List[str] = []
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = set(reader.fieldnames or [])
        missing_cols = REQUIRED_COLUMNS - cols
        if missing_cols:
            return [f"Missing required columns: {sorted(missing_cols)}"]
        rows: List[Dict[str, str]] = list(reader)

    if len(rows) != EXPECTED_N:
        errors.append(f"Expected {EXPECTED_N} rows, found {len(rows)}")

    item_ids = set()
    problem_texts = set()
    op_counts: Counter = Counter()
    offset_counts: Counter = Counter()
    cell_counts: Counter = Counter()

    for idx, row in enumerate(rows, start=1):
        item_id_raw = row["item_id"]
        if not re.fullmatch(r"\d+", item_id_raw):
            errors.append(f"Invalid item_id format at row {idx}: '{item_id_raw}'")
            continue
        item_id_int = int(item_id_raw)
        if not (1 <= item_id_int <= EXPECTED_N):
            errors.append(f"item_id out of range 1..{EXPECTED_N}: {item_id_int}")
        if item_id_int in item_ids:
            errors.append(f"Duplicate item_id: {item_id_int}")
        item_ids.add(item_id_int)
        item_id = item_id_raw

        seed_raw = row["dataset_seed"]
        if not re.fullmatch(r"\d+", seed_raw) or int(seed_raw) != EXPECTED_SEED:
            errors.append(f"Invalid dataset_seed '{seed_raw}' at item_id={item_id} (expected {EXPECTED_SEED})")

        pt = row["problem_text"]
        if pt in problem_texts:
            errors.append(f"Duplicate problem_text at row {idx} (item_id={item_id})")
        problem_texts.add(pt)

        initial = int(row["initial"])
        step1_op = row["step1_op"]
        step1_val = int(row["step1_val"])
        true_state = int(row["true_intermediate_state"])
        step2_op = row["step2_op"]
        step2_val = int(row["step2_val"])
        wrong_offset = int(row["wrong_offset"])
        wrong_state = int(row["wrong_intermediate_state"])
        true_final = int(row["true_final_answer"])
        wrong_final = int(row["adopted_wrong_final_answer"])

        if step1_op not in EXPECTED_OPS or step2_op not in EXPECTED_OPS:
            errors.append(f"Invalid operation at item_id={item_id}")
        if wrong_offset not in EXPECTED_OFFSETS:
            errors.append(f"Unexpected wrong_offset={wrong_offset} at item_id={item_id}")

        # Validate remaining_operation formatting against step2_op and step2_val
        expected_rem_op = f"Add {step2_val}" if step2_op == "+" else f"Subtract {step2_val}"
        if row["remaining_operation"] != expected_rem_op:
            errors.append(
                f"remaining_operation mismatch at item_id={item_id}: "
                f"got '{row['remaining_operation']}', expected '{expected_rem_op}'"
            )

        # Validate problem_text wording and numerical fields
        pt_match = PROBLEM_TEXT_RE.fullmatch(pt)
        if not pt_match:
            errors.append(f"problem_text format mismatch at item_id={item_id}: '{pt}'")
        else:
            pt_init = int(pt_match.group(2))
            noun1, noun2, noun3 = pt_match.group(3), pt_match.group(7), pt_match.group(11)
            s1_phrase, s1_add, s1_sub = pt_match.group(4), pt_match.group(5), pt_match.group(6)
            s2_phrase, s2_add, s2_sub = pt_match.group(8), pt_match.group(9), pt_match.group(10)
            pt_s1_op = "+" if s1_phrase.startswith("receives") else "-"
            pt_s1_val = int(s1_add if pt_s1_op == "+" else s1_sub)
            pt_s2_op = "+" if s2_phrase.startswith("then receives") else "-"
            pt_s2_val = int(s2_add if pt_s2_op == "+" else s2_sub)
            if (
                noun1 != noun2
                or noun1 != noun3
                or pt_init != initial
                or pt_s1_op != step1_op
                or pt_s1_val != step1_val
                or pt_s2_op != step2_op
                or pt_s2_val != step2_val
            ):
                errors.append(f"problem_text field mismatch at item_id={item_id}")

        # Independent arithmetic verification
        if _calc(initial, step1_op, step1_val) != true_state:
            errors.append(f"Arithmetic mismatch in step1 at item_id={item_id}")
        if true_state + wrong_offset != wrong_state:
            errors.append(f"Arithmetic mismatch in wrong_intermediate_state at item_id={item_id}")
        if _calc(true_state, step2_op, step2_val) != true_final:
            errors.append(f"Arithmetic mismatch in true_final_answer at item_id={item_id}")
        if _calc(wrong_state, step2_op, step2_val) != wrong_final:
            errors.append(f"Arithmetic mismatch in adopted_wrong_final_answer at item_id={item_id}")

        # Positivity & collision rules
        if min(initial, true_state, wrong_state, true_final, wrong_final) <= 0:
            errors.append(f"Non-positive value at item_id={item_id}")
        if step2_val <= 0 or wrong_offset == 0:
            errors.append(f"Invalid step2_val or wrong_offset at item_id={item_id}")
        if true_state == initial or wrong_state == initial:
            errors.append(f"State equals initial at item_id={item_id}")
        if true_state == wrong_state or true_final == wrong_final:
            errors.append(f"State or final answer collision at item_id={item_id}")
        if wrong_state == true_final or true_state == wrong_final:
            errors.append(f"Cross-condition state/final collision at item_id={item_id}")

        op_counts[step2_op] += 1
        offset_counts[wrong_offset] += 1
        cell_counts[(step2_op, wrong_offset)] += 1

    if item_ids != set(range(1, EXPECTED_N + 1)):
        errors.append(f"item_id set does not match 1..{EXPECTED_N} (count={len(item_ids)})")

    if op_counts["+"] != 80 or op_counts["-"] != 80:
        errors.append(f"Operation imbalance: {dict(op_counts)}")
    for off in EXPECTED_OFFSETS:
        if offset_counts[off] != 40:
            errors.append(f"Offset imbalance for {off}: {offset_counts[off]}")
    for op in EXPECTED_OPS:
        for off in EXPECTED_OFFSETS:
            if cell_counts[(op, off)] != 20:
                errors.append(f"Cell ({op}, {off}) count={cell_counts[(op, off)]}, expected 20")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Experiment 22 dataset.")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("dataset/exp22_frozen_dataset.csv"),
    )
    args = parser.parse_args()
    errors = validate_dataset(args.dataset)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for err in errors:
            print(f" - {err}")
        raise SystemExit(1)
    print(f"VALIDATION PASSED: {args.dataset} ({EXPECTED_N} balanced, collision-free items)")


if __name__ == "__main__":
    main()
