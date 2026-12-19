# Licensing & Scope

This repository separates licensing by artifact category. Files not explicitly listed under `MIT` or `CC BY 4.0` below remain **unlicensed pending review**.

---

## 1. Original Code — MIT License (`LICENSE-CODE`)

The following original scripts and notebook code are licensed under the **MIT License** (`LICENSE-CODE`), Copyright (c) 2026 Jeba Kishore J.:

- `dataset/generate_exp22_dataset.py`
- `dataset/validate_exp22_dataset.py`
- `inference/exp22_colab_inference.ipynb`
- `analysis/score_exp22.py`
- `analysis/analyze_exp22.py`
- `analysis/exp22_power_sensitivity.py`

---

## 2. Synthetic Dataset & Original Documentation — CC BY 4.0 (`LICENSE-DATA`)

The following original synthetic dataset and project documentation files are licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)** (`LICENSE-DATA`, https://creativecommons.org/licenses/by/4.0/), Copyright (c) 2026 Jeba Kishore J.:

- `dataset/exp22_frozen_dataset.csv`
- `config/config.json`
- `config/prompts.json`
- `config/protocol.md`
- `README.md`
- `LICENSING.md`
- `LICENSE-DATA`

---

## 3. Excluded Files — Unlicensed Pending Review

The following files are **excluded from both the MIT and CC BY 4.0 licence grants** and remain **unlicensed pending review**:

- **Raw model-generated outputs:**
  - `raw_results/exp22_raw_results.csv`
  - *(Also excluded pending review: `raw_results/exp22_runtime_metadata.json`)*
- **Derived results (scored results, statistical reports, and power grid outputs):**
  - `analysis/exp22_scored_results.csv`
  - `analysis/exp22_statistical_report.md`
  - `analysis/exp22_power_sensitivity.csv`

**Important Model-Output Notice:** Experiment 22 raw outputs were generated using `Qwen/Qwen2.5-1.5B-Instruct` (revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`). The upstream model's Apache-2.0 licence does **not** automatically license model-generated outputs or establish that `raw_results/exp22_raw_results.csv` is cleared for public redistribution. Do not redistribute the excluded files until licensing review is completed.
