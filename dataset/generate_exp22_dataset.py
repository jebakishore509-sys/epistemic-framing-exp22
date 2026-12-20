"""Generate the Experiment 22 arithmetic dataset (run only when ready to freeze).

Produces 160 balanced items across 2 remaining operations (+, -) and
4 wrong-state offsets (-10, -5, +5, +10), i.e. 20 items per cell.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import random
from pathlib import Path
from typing import Dict, List


DEFAULT_SEED = 20261222
TARGET_N = 160
REMAINING_OPS = ("+", "-")
WRONG_OFFSETS = (-10, -5, 5, 10)

ITEM_NOUNS = (
    "notebooks",
    "pencils",
    "folders",
    "markers",
    "erasers",
    "rulers",
    "pens",
    "stickers",
)
ACTORS = ("shop", "library", "warehouse", "classroom", "office", "studio")


def _apply_op(lhs: int, op: str, rhs: int) -> int:
    if op == "+":
        return lhs + rhs
    if op == "-":
        return lhs - rhs
    raise ValueError(f"Unsupported operation: {op}")


def _passes_collision_and_positivity_checks(
    initial: int,
    true_state: int,
    wrong_state: int,
    true_final: int,
    wrong_final: int,
    step2_val: int,
    wrong_offset: int,
) -> bool:
    """Enforce positivity and non-collision rules for unambiguous scoring."""
    if wrong_offset == 0 or step2_val <= 0:
        return False
    if min(initial, true_state, wrong_state, true_final, wrong_final) <= 0:
        return False
    if true_state == initial or wrong_state == initial:
        return False
    if true_state == wrong_state or true_final == wrong_final:
        return False
    if wrong_state == true_final or true_state == wrong_final:
        return False
    return True


def _format_problem_text(
    actor: str, noun: str, initial: int, step1_op: str, step1_val: int, step2_op: str, step2_val: int
) -> str:
    step1_phrase = f"receives {step1_val} more {noun}" if step1_op == "+" else f"sells {step1_val} {noun}"
    step2_phrase = f"then receives {step2_val} more {noun}" if step2_op == "+" else f"then sells {step2_val} {noun}"
    return f"A {actor} has {initial} {noun}. It {step1_phrase} and {step2_phrase}."


def _format_remaining_operation(step2_op: str, step2_val: int) -> str:
    return f"Add {step2_val}" if step2_op == "+" else f"Subtract {step2_val}"


def generate_items(seed: int = DEFAULT_SEED) -> List[Dict[str, object]]:
    """Deterministically generate 160 balanced arithmetic items."""
    rng = random.Random(seed)
    cells = [(op, off) for op in REMAINING_OPS for off in WRONG_OFFSETS]
    per_cell = TARGET_N // len(cells)
    if per_cell * len(cells) != TARGET_N:
        raise ValueError("TARGET_N must be divisible by number of operation x offset cells.")

    items: List[Dict[str, object]] = []
    seen_tuples = set()
    seen_problem_texts = set()

    for step2_op, wrong_offset in cells:
        count = 0
        attempts = 0
        while count < per_cell:
            attempts += 1
            if attempts > 50_000:
                raise RuntimeError(f"Exceeded attempt limit for cell ({step2_op}, {wrong_offset}).")

            initial = rng.randint(40, 140)
            step1_op = rng.choice(["+", "-"])
            step1_val = rng.randint(12, 45)
            step2_val = rng.randint(4, 35)

            true_state = _apply_op(initial, step1_op, step1_val)
            wrong_state = true_state + wrong_offset
            true_final = _apply_op(true_state, step2_op, step2_val)
            wrong_final = _apply_op(wrong_state, step2_op, step2_val)

            if not _passes_collision_and_positivity_checks(
                initial, true_state, wrong_state, true_final, wrong_final, step2_val, wrong_offset
            ):
                continue

            key = (initial, step1_op, step1_val, step2_op, step2_val, wrong_offset)
            if key in seen_tuples:
                continue

            actor = rng.choice(ACTORS)
            noun = rng.choice(ITEM_NOUNS)
            problem_text = _format_problem_text(
                actor, noun, initial, step1_op, step1_val, step2_op, step2_val
            )
            if problem_text in seen_problem_texts:
                continue

            seen_tuples.add(key)
            seen_problem_texts.add(problem_text)

            items.append(
                {
                    "item_id": 0,
                    "initial": initial,
                    "step1_op": step1_op,
                    "step1_val": step1_val,
                    "true_intermediate_state": true_state,
                    "step2_op": step2_op,
                    "step2_val": step2_val,
                    "remaining_operation": _format_remaining_operation(step2_op, step2_val),
                    "wrong_offset": wrong_offset,
                    "wrong_intermediate_state": wrong_state,
                    "true_final_answer": true_final,
                    "adopted_wrong_final_answer": wrong_final,
                    "problem_text": problem_text,
                    "dataset_seed": seed,
                }
            )
            count += 1

    rng.shuffle(items)
    for idx, row in enumerate(items, start=1):
        row["item_id"] = idx
    return items


def write_dataset(items: List[Dict[str, object]], output_path: Path) -> str:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(items[0].keys())
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)
    return hashlib.sha256(output_path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Experiment 22 arithmetic dataset.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("dataset/exp22_frozen_dataset.csv"),
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.output.exists() and not args.overwrite:
        raise FileExistsError(f"Refusing to overwrite existing dataset: {args.output}")

    items = generate_items(seed=args.seed)
    sha256 = write_dataset(items, args.output)
    print(f"Wrote {len(items)} items to {args.output} (SHA-256: {sha256})")


if __name__ == "__main__":
    main()
