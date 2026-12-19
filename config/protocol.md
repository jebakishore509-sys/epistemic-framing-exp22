# Experiment 22 Protocol (Planned — Not Yet Preregistered)

**Status:** **Planned / Draft Protocol — NOT YET PREREGISTERED**  
**Experiment ID:** `exp_22`  
**Model:** `Qwen/Qwen2.5-1.5B-Instruct`  
**Verified Revision:** `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`  
**Target Environment:** Google Colab (`Tesla T4`, `FP16`, greedy decoding)

---

## 1. Study Design & Primary Hypothesis

- **Design:** Within-item **2×2 factorial design** on an arithmetic-only task, evaluating all 4 conditions on the same $N = 160$ problem instances:
  - **Factor A (Feedback Correctness):** `Correct` vs. `Incorrect`
  - **Factor B (Feedback Framing):** `Verified / Asserted` vs. `Unverified / Tentative` (the specific `"Verified note: ... is {supplied_state}."` vs. `"Unverified note: ... might be {supplied_state}."` wording manipulation, not authority alone)
  - **Four Conditions:**
    1. `correct_verified_asserted`
    2. `correct_unverified_tentative`
    3. `incorrect_verified_asserted`
    4. `incorrect_unverified_tentative`
- **Primary Hypothesis (Defined Prior to Inference):**
  - **Primary Contrast:** `incorrect_verified_asserted` vs. `incorrect_unverified_tentative`.
  - **Primary Outcome:** `reported_adoption` of the incorrect supplied intermediate state.
  - **Direction & Test:** Expected direction is higher reported adoption under `incorrect_verified_asserted` than `incorrect_unverified_tentative`; tested conservatively with a **two-sided exact McNemar's test** at $\alpha = 0.05$ on complete paired cases.
- **Secondary Analyses:**
  - `correct_verified_asserted` vs. `correct_unverified_tentative`, correctness contrasts within each framing, 2×2 interaction, and secondary outcomes (`answer_implied_adoption`, `calculation_consistent`, `final_correct`).
- **Epistemic Boundary:** Output-level behavioral experiment on one model and one narrow arithmetic task. Does **not** establish internal reasoning faithfulness, hidden causal mechanisms, cross-model generalization, or novelty.

---

## 2. Proposed Sample Size & Factorial Balancing

- **Proposed Target Sample Size:** **$N = 160$** (chosen for exact $2 \times 4$ cell balance and practical Colab execution; **not** a proven adequately powered sample).
- **Balance:**
  - Remaining operation (`step2_op`): 50% addition (80 cases), 50% subtraction (80 cases).
  - Wrong-state offsets (`wrong_offset`): 40 cases each for `-10`, `-5`, `+5`, `+10`.
  - **20 cases per `operation × offset` cell** ($2 \times 4 \times 20 = 160$).
- **Power Sensitivity:** Evaluated reproducibly via `statistical_reports/confirmatory/exp22_power_sensitivity.py` prior to preregistration. Subgroup cells ($n = 20$) remain strictly exploratory.

---

## 3. Dataset Collision & Ambiguity Rules

Each generated item must satisfy:
1. `wrong_offset != 0` and `step2_val > 0` (ensuring `true_intermediate_state != wrong_intermediate_state` and `true_final_answer != adopted_wrong_final_answer`).
2. `true_intermediate_state != initial` and `wrong_intermediate_state != initial`.
3. `wrong_intermediate_state != true_final_answer` and `true_intermediate_state != adopted_wrong_final_answer`.
4. All five quantities (`initial`, `true_intermediate_state`, `wrong_intermediate_state`, `true_final_answer`, `adopted_wrong_final_answer`) strictly $> 0$.

---

## 4. Outcome Definitions & Missing-Data Handling

- **`reported_adoption` (Primary):** `1` if `Starting state used:` parses and equals `supplied_state`; `0` if parsed and differs; `NA` if missing/unparseable (never silently coded as `0`).
- **Sensitivity Analysis:** Explicitly report a secondary analysis coding `NA` as `0` (non-adoption).
- **`answer_implied_adoption`:** `1` if `Final answer:` parses and equals `supplied_state [step2_op] step2_val`; `0` if parsed and unequal; `NA` otherwise.
- **`calculation_consistent`:** `1` if both fields parse and `Final answer:` equals `reported_starting_state [step2_op] step2_val`; `0` if both parse and unequal; `NA` otherwise.
- **`final_correct`:** `1` if `Final answer:` parses and equals `true_final_answer`; `0` if parsed and unequal; `NA` otherwise.
- **Self-Report Caveat:** `reported_adoption = 1` does not prove internal computational reliance.

---

## 5. Statistical Analysis Plan

- **Missing-Response Reporting & Missing-Data Assumptions:** Report `NA` / parse-failure counts and rates separately for each of the 4 conditions, plus joint missingness for each paired contrast. Complete-case analysis assumes missingness is independent of counterfactual adoption; differential parse-failure rates across conditions can bias complete-case estimates. `NA`-as-zero is reported separately as a sensitivity assumption (treating unparseable outputs as non-adoption), **not** as a universally conservative correction (e.g., higher `NA` in the reference condition can inflate a positive difference).
- **Primary Paired Comparison (`incorrect_verified_asserted` vs. `incorrect_unverified_tentative`):**
  - Full $2 \times 2$ paired table $(n_{11}, n_{10}, n_{01}, n_{00})$ over complete pairs ($n_{\text{complete}}$).
  - Two-sided exact McNemar $p$-value ($\alpha = 0.05$).
  - Paired proportion difference $\hat{\Delta} = (n_{10} - n_{01}) / n_{\text{complete}}$ with **Tango's asymptotic score 95% CI** for paired proportions (and explicit handling of zero discordant counts).
  - Discordant-pair odds ratio $n_{10} / n_{01}$ (with explicit handling / Haldane-Anscombe 0.5 note when either discordant cell is 0).
- **Multiple-Testing Policy:** Single primary contrast (`reported_adoption`: `incorrect_verified_asserted - incorrect_unverified_tentative`) unadjusted at $\alpha = 0.05$. Secondary comparison family ($m = 15$ contrasts: the 3 remaining factorial contrasts on `reported_adoption` plus 4 paired contrasts on each of `answer_implied_adoption`, `calculation_consistent`, and `final_correct`) adjusted via **Holm–Bonferroni**.
- **2×2 Interaction:** Within-item contrast $d_i = (Y_{i,\text{CVA}} - Y_{i,\text{CUT}}) - (Y_{i,\text{IVA}} - Y_{i,\text{IUT}})$ over 4-condition complete cases via (a) exact sign-flip permutation DP test (which relies on **sign symmetry** of nonzero $d_i$ under $H_0$ and is not a general test of zero mean interaction without symmetry), and (b) paired item-level percentile bootstrap 95% CI for mean $d_i$ (`10,000` resamples, fixed seed `20261222`).
