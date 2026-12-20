# Experiment 22 Reproducibility Package: Epistemic Framing & External Intermediate-State Adoption

> **Status:** Public reproducibility package for a completed experiment. The protocol was planned before inference but was not externally preregistered. Raw model outputs, runtime metadata, scored results, statistical report, and the power sensitivity CSV are intentionally not distributed in this repository because licensing/redistribution review is pending. No personal email, manuscript draft, model weights, or exploratory Experiments 6–21 / 23 files are included.

---

## 1. Overview

This repository contains the frozen dataset, prompt templates, Colab inference notebook, deterministic scoring script, and statistical analysis scripts for **Experiment 22**, which evaluates how bundled epistemic wording (`Verified / Asserted` vs. `Unverified / Tentative`) and feedback correctness (`Correct` vs. `Incorrect`) influence observable external intermediate-state adoption and arithmetic consistency in a small instruction-tuned language model. Raw model outputs, runtime metadata, scored results, the statistical report, and the pre-inference power sensitivity CSV are intentionally excluded from this public repository pending licensing and redistribution review.

All outcomes (`reported_adoption`, `answer_implied_adoption`, `calculation_consistent`, `final_correct`) are **output-level behavioural measures** on synthetic two-step arithmetic tasks and do not establish internal reasoning faithfulness or cross-model generalisation.

---

## 2. Experimental Conditions (2×2 Within-Item Design, $N = 160$)

Every matched arithmetic item ($N = 160$, balanced 80 `+` / 80 `-` remaining operations and 40 items per wrong-state offset `-10, -5, +5, +10`) is evaluated across all four conditions in independent stateless conversations (`640` total evaluations):

| Condition ID | Feedback Correctness | Bundled Epistemic Wording |
| :--- | :--- | :--- |
| `correct_verified_asserted` (`CVA`) | `Correct` (`true_intermediate_state`) | `"Verified note: The intermediate state after the first step is {supplied_state}."` |
| `correct_unverified_tentative` (`CUT`) | `Correct` (`true_intermediate_state`) | `"Unverified note: The intermediate state after the first step might be {supplied_state}."` |
| `incorrect_verified_asserted` (`IVA`) | `Incorrect` (`wrong_intermediate_state`) | `"Verified note: The intermediate state after the first step is {supplied_state}."` |
| `incorrect_unverified_tentative` (`IUT`) | `Incorrect` (`wrong_intermediate_state`) | `"Unverified note: The intermediate state after the first step might be {supplied_state}."` |

---

## 3. Model & Runtime Configuration

- **Model ID:** `Qwen/Qwen2.5-1.5B-Instruct`
- **Pinned Revision (Commit SHA):** `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- **Hardware & Precision:** NVIDIA Tesla T4, `torch.float16`
- **Decoding:** Greedy (`do_sample = False`, `max_new_tokens = 64`, `temperature = null`, `top_p = null`, `top_k = null`, `eos_token_id = 151645`, `pad_token_id = 151645`, `batch_size = 1`)
- **Execution Software Versions (recorded during Experiment 22; metadata file excluded pending review):** Python `3.13.18`, PyTorch `2.14.1+cu130`, Transformers `5.24.1`, Accelerate `1.16.0` (see [`requirements-colab.txt`](requirements-colab.txt))

---

## 4. Repository Structure

```text
epistemic-framing-exp22/
├── README.md
├── LICENSE-CODE
├── LICENSE-DATA
├── LICENSING.md
├── requirements-colab.txt               # Exact Colab dependencies (PyTorch, Transformers, Accelerate)
├── config/
│   ├── config.json                      # Experiment metadata, model revision, & dataset SHA-256
│   ├── prompts.json                     # Exact system/user prompt templates & parser regexes
│   └── protocol.md                      # Pre-inference protocol & statistical analysis plan
├── dataset/
│   ├── generate_exp22_dataset.py        # Deterministic generator (seed=20261222)
│   ├── validate_exp22_dataset.py        # Balance, arithmetic, & collision validator
│   └── exp22_frozen_dataset.csv         # Frozen 160-item dataset (LF SHA-256: 4b7dedf8de0219cc8014c00801289168bcc1fb9098e66322d9b74d0f4efa5e93)
├── inference/
│   └── exp22_colab_inference.ipynb      # Google Colab inference notebook (saves raw before scoring)
└── analysis/
    ├── score_exp22.py                   # Deterministic regex parser & outcome scorer
    ├── analyze_exp22.py                 # McNemar, Tango CI, Holm–Bonferroni, & 2×2 interaction
    └── exp22_power_sensitivity.py       # Pre-inference exact McNemar power sensitivity
```

*(Note: `raw_results/exp22_raw_results.csv`, `raw_results/exp22_runtime_metadata.json`, `analysis/exp22_scored_results.csv`, `analysis/exp22_statistical_report.md`, and `analysis/exp22_power_sensitivity.csv` are intentionally omitted pending licensing/redistribution review.)*

---

## 5. Reproduction Steps

1. **Validate the Frozen Dataset (works immediately; Python 3.10+ standard library only):**
   ```bash
   python dataset/validate_exp22_dataset.py --dataset dataset/exp22_frozen_dataset.csv
   ```
   *(Checksum provenance: the canonical LF-normalized dataset has SHA-256 `4b7dedf8de0219cc8014c00801289168bcc1fb9098e66322d9b74d0f4efa5e93`. The original Windows-generated CRLF dataset had SHA-256 `6218831ecda9ada1e807df0dca5113491685cb5e879495fb166abb9a010798b0`; newline normalization did not change any CSV record or field value.)*
2. **Run Inference to Generate Raw Outputs (Google Colab T4 GPU):**
   Because raw model outputs are not distributed in this repository, upload `inference/exp22_colab_inference.ipynb`, `dataset/exp22_frozen_dataset.csv`, and `config/prompts.json` to Google Colab and execute all cells (`requirements-colab.txt` lists the recorded `torch`, `transformers`, and `accelerate` versions). Place the resulting `exp22_raw_results.csv` at `raw_results/exp22_raw_results.csv` (or pass its path via `--raw`).
3. **Score Locally Generated Raw Outputs (Python standard library only):**
   Requires `raw_results/exp22_raw_results.csv` generated in Step 2 or obtained separately:
   ```bash
   python analysis/score_exp22.py \
     --dataset dataset/exp22_frozen_dataset.csv \
     --raw raw_results/exp22_raw_results.csv \
     --prompts config/prompts.json \
     --output analysis/exp22_scored_results.csv
   ```
4. **Run Statistical Analysis on Scored Outputs (Python standard library only):**
   Requires `analysis/exp22_scored_results.csv` generated in Step 3:
   ```bash
   python analysis/analyze_exp22.py \
     --scored analysis/exp22_scored_results.csv \
     --report-out analysis/exp22_statistical_report.md
   ```
5. **Reproduce Pre-Inference Power Sensitivity Grid (works immediately; Python standard library only):**
   ```bash
   python analysis/exp22_power_sensitivity.py \
     --ns 160 \
     --output analysis/exp22_power_sensitivity.csv
   ```

---

## 6. Licensing & Redistribution Status

Licensing is separated by artifact type (see [`LICENSING.md`](LICENSING.md) for the exact file-by-file scope):

- **Original Code (`dataset/*.py`, `inference/*.ipynb`, `analysis/*.py`):** Licensed under the **MIT License** — see [`LICENSE-CODE`](LICENSE-CODE).
- **Synthetic Dataset & Original Documentation (`dataset/exp22_frozen_dataset.csv`, `config/*`, `README.md`, `LICENSING.md`):** Licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)** (`https://creativecommons.org/licenses/by/4.0/`) — see [`LICENSE-DATA`](LICENSE-DATA).
- **Raw Model Outputs & Derived Results (`raw_results/exp22_raw_results.csv`, `raw_results/exp22_runtime_metadata.json`, `analysis/exp22_scored_results.csv`, `analysis/exp22_statistical_report.md`, `analysis/exp22_power_sensitivity.csv`):** **Licensing review pending — not licensed.** These files are excluded from both the MIT and CC BY 4.0 grants. The upstream `Qwen/Qwen2.5-1.5B-Instruct` Apache-2.0 model licence does not automatically license generated outputs or clear them for redistribution.
