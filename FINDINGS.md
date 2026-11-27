# Findings

## The extension missed its frozen target

The primary comparison uses development-selected mean budget 2 and 200 untouched test base groups, containing 4,306 paired criterion items.

| Method | Macro criterion BA | Worst eligible difficulty-slice BA | Mean verdict units | Raw accuracy |
|---|---:|---:|---:|---:|
| Nominal empirical circuit | 76.1189% | 65.2713% | 1.80539 | 81.7000% |
| Fixed-order empirical cascade | 76.1189% | 65.2713% | 1.80539 | 81.7000% |
| Conservative empirical circuit | 76.2781% | 65.7764% | 1.80539 | 81.7928% |

The conservative extension gains +0.1592 percentage points in macro BA and +0.5051 points in worst eligible difficulty-slice BA. Its worst-slice gain is below the predeclared +1 point target. The macro loss and cost conditions pass; all three conditions were required, so the primary extension hypothesis fails under the frozen rule.

Paired whole-test-group bootstrap intervals (1,000 draws, seed 2718):

- Macro BA difference: **−0.2442 to +0.5900 percentage points**.
- Worst eligible difficulty-slice BA difference: **−0.6211 to +1.6629 points**.
- Mean-cost difference: exactly 0 on every draw. No undefined draws were omitted for these three statistics.

These intervals include zero. The small positive point estimates do not establish a reliable improvement.

## What changes inside the circuit

At the primary operating point, nominal and fixed-order policies produce identical predictions and paths. The nominal policy queries GPT-5.4 alone for 838 items and GPT-5.4 followed by Gemini-2.5-Pro for 3,468 items. The conservative policy uses GPT-5.4 alone for the same 838 items, then Gemini-2.5-Pro for 1,661 items or Claude-Sonnet-4.5 for 1,807 items. It changes 1,807 query paths and 42 final predictions: **23 fixes and 19 regressions** against the released programmatic reference.

The extension changes which second opinion is requested without increasing the number of recorded verdicts at this point. This is an observable application of the circuit mechanism, with a small mixed outcome. It is not a new strong accuracy result. The primary audit was computed descriptively from already-saved predictions, without refitting or selecting another endpoint.

The static application retains 120 examples selected by metadata and hashed ID, plus every primary prediction disagreement. Its 161 unique display cases include both fixes and regressions. They illustrate the mechanism; the full test set determines the charts. The raw request text is absent because the bounded projection intentionally excluded text columns.

## Scope and fairness

The source is the public Apache-2.0 AgentJudgeBench release, with seven fixed judges and two fixed criteria: tool selection and query coverage. The selected 1,000 whole base groups produce 13,124 training, 4,346 development and 4,306 test items. The partial-score threshold is fixed: 1 only for a score exactly equal to 1.0. GPT-5.4 generator variants are excluded because GPT-5.4 is also a judge.

The empirical joint models use only training data. Development selects common alpha 0.5, lambda and ambiguity strength; the primary conservative strength is gamma 0.25. Both primary circuits select lambda 0.018478497974222907. The operating-point artifact is saved and hash-frozen before heldout path replay. Policies receive the criterion and one requested observation at a time. Test reference labels enter only post-decision metrics.

The nominal, fixed-order and conservative methods use the same empirical belief family, grouped splits, class weights, lambda grid and cost units. Fixed order is chosen on training data. All other budgets and all fixed references are retained in the saved summary, including budget-infeasible references. Shared-loss abstention, observed difficulty/generator mixture reweighting, descriptive judge-error correlations and fixed-path cost stress remain secondary analyses; none replaces the primary endpoint.

## What the result does not establish

- This reproduces a finite recurrence with an empirical task-level belief. It does not reproduce the paper's neural belief network, prompt embeddings, seven-dataset frontier, five-fold/five-seed training, pool selection or scaling-law results.
- The empirical belief has no prompt text input. It cannot use the meaning of a new request; its role is an inspectable reduced baseline.
- A verdict unit reveals one judge's saved binary output for one criterion. Physical benchmark calls may emit multiple criteria together. Counts here are not live API calls, wall time, token cost or dollars.
- The labels are released programmatic-reference scores, not fresh human judgments or a formal guarantee that a plan is correct. We checked reference agreement across seven judge records, but did not download separate generator raw files or reproduce that part of the upstream loader.
- The ambiguity set is empirical and rectangular. It is not a calibrated confidence region and provides no population safety guarantee.
- For circuits, the Brier score evaluates the **nominal posterior along each method's chosen path**, including conservative paths. It is not a conservative probability estimate. Simple reference vote shares are also not called calibrated probabilities.
- Bootstrap intervals refer to these test base groups. Mixture stress reweights observed rows; it does not test a new model, unseen task or real deployment.

## A useful next test

A prompt-feature-conditioned belief is the clearest missing component. A future preregistered comparison could fit a small CPU classifier over released request features or public embeddings, then compare it with this task-level baseline under the same group splits, criterion cost convention and independent heldout budget. That work has not been performed. It should begin with a fresh protocol and a separate test set rather than tuning this study's conservative policy on the current results.
