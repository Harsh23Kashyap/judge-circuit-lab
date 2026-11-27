# Judge Circuit Lab protocol v1

Frozen 28 November 2026 before outcome scoring. The paired source-id list will be materialized by the fixed acquisition rule and hash-frozen before fitting or evaluating any policy. No positive result is required.

## Question and relation to the paper

Can conservative query/stop decisions resist estimation error and subgroup-mixture shifts without losing too much useful accuracy at a fixed query budget?

We read all 40 pages of *Circuits of LLM Classifiers* (arXiv:2610.30076v1), including references, proofs and appendices. The official implementation is pinned to `24a3ac3fb54f6d0cb5461be866c5da2d83bc547e`. We reproduce the finite Bellman query/stop recurrence in a transparent CPU implementation and validate it independently on small exact problems. We use released real judge outputs on the public dataset defined in ACQUISITION_PLAN.md.

This is a reduced empirical application, not a reproduction of the paper's seven-dataset frontier, neural belief network, Qwen embeddings, pool-selection experiments or asymptotic scaling laws. We replace the prompt-conditioned neural belief with a task-conditioned empirical joint distribution over the binary label and seven recorded judge outputs. That omission can limit the policy's usefulness and must remain explicit in the findings and website.

## Data and leakage boundary

Use the two fixed criteria, seven judges and exactly 1,000 base groups selected in ACQUISITION_PLAN.md. Train/development/test contain 600/200/200 whole base ids; every generator/difficulty variant and both criteria remain in one split. All seven judge outputs must be present for every evaluated item. The fixed id/split file is saved before any accuracy calculation. No samples are dropped for being difficult or wrongly judged.

Only training labels/outputs enter empirical joint counts and bootstrap models. Development chooses smoothing and operating points; it never contributes training counts. Test labels are accessed only by metrics after decisions have been recorded. Policy inputs are the criterion, its precomputed policy table, current observations and a callback revealing one requested judge output at a time. Neither test ground truth nor unqueried outputs may enter the policy. An instrumentation test must verify this separation.

## Costs, objectives and comparators

Primary cost is one **recorded judge-verdict unit** per revealed judge for one criterion, not a live API call or USD. A benchmark judge originally emits multiple criteria in one call; the study intentionally evaluates criterion decisions separately and does not estimate physical billing. Every method uses the same units and budget definitions. Primary mean budgets: `[0, 0.5, 1, 2, 3, 5, 7]` units per item; a single item's path can exceed the mean budget.

Primary objective is balanced accuracy, with class weights estimated from training labels separately for each criterion: `w_y = 1/(2*pi_y)`. Evaluation reports raw accuracy, macro-criterion balanced accuracy, Brier score, mean verdict units, per-judge use and worst eligible subgroup balanced accuracy. Single-judge references, majority voting, prior-only prediction, and a fixed-order cascade use the same data and observations. A best-judge reference and fixed judge order are chosen from training only. A cascade may stop or query the next fixed judge using the same posterior/risk model; this isolates adaptive order from belief quality. Simple references that exceed a budget remain marked infeasible rather than being relabelled as within-budget results.

The nominal adaptive circuit solves the paper's finite recurrence with the empirical posterior and state-conditional judge-answer probabilities. Stops win numerical ties; then lower judge index. Candidate lambda values are 0, 31 geometric values from 1e-4 to 1, and infinity. Development chooses the feasible operating point with greatest macro-criterion balanced accuracy, then lower mean cost, then the more conservative stop tie. No test outcome selects a point.

## Empirical belief and conservative extension

For each criterion, model the joint distribution of `(label, seven-bit output pattern)` using training counts and symmetric Dirichlet smoothing. Select common smoothing alpha from `[0.25, 0.5, 1, 2]` by development joint negative log likelihood, with smaller alpha on ties. Posterior label and next-judge probabilities condition only on the already observed pattern. There is no learned prompt text representation.

Generate 32 bootstrap joint distributions by resampling whole training base ids with replacement, seed 1729. For ambiguity strength gamma in `[0.25, 0.5, 1]`, blend each bootstrap distribution with the nominal distribution using gamma before conditioning. The conservative circuit minimizes the worst model's stopping risk for each proposed label and the worst model's expected continuation value for each query at each state. This is a rectangular, empirical ambiguity construction, not a calibrated confidence region or a population guarantee. Its label prediction also minimizes worst-case weighted error. Every lambda/gamma candidate is chosen using development performance and the same budget rule; gamma ties prefer smaller ambiguity. The nominal gamma-0 circuit is the ablation.

Primary curves force a label prediction. A secondary selective experiment adds the **same** abstain action of weighted loss 0.25 to nominal, fixed-order and conservative circuits. Report retained accuracy/risk, coverage, correct retained fraction and abstentions together. Rejecting more items alone is not evidence of improvement. Single/majority references receive the same development-calibrated confidence rejection threshold grid `[0, 0.6, 0.7, 0.8, 0.9, 1]` for a scoped selective comparison; their vote-share confidence is not called calibrated probability.

## Frozen success criteria and stress tests

The main extension comparison is nominal versus conservative at the development-selected budget of 2 units on the untouched test set. Success requires at least +1 percentage point in the worst eligible criterion-by-difficulty balanced accuracy, no more than 1 point loss in macro-criterion balanced accuracy, and mean test cost no greater than 2.1 units. Report the actual result even if any criterion fails. Show all other frozen budgets as context, not as a replacement primary endpoint.

Report criterion-by-difficulty and criterion-by-generator slices. A worst-group statistic includes only slices with at least 30 test items and at least five examples of each class; list every excluded/undefined slice and its counts. Reweight actual test rows into each difficulty-focused and generator-focused mixture to expose distribution sensitivity. This is controlled reweighting of observed populations, not unseen-model generalization.

Cost-misspecification stress uses the fixed nominal policies and multiplies each judge's verdict-unit cost in turn by 1.5 and 2, without changing answers or fitting to the test set. Report realized mean cost and budget exceedance, not dollar savings. Measured judge-error correlations are descriptive; synthetic duplicated-judge toy checks remain separate from real-data scores.

Use paired 1,000-resample whole-test-id bootstrap intervals, seed 2718, for the primary differences. These intervals describe this sample, not all agent workflows. If some class is absent from a resample, record and omit that undefined draw for the affected statistic rather than inventing a score. Report any omitted count.

## Validation and delivery

Verify joins, duplicate handling, all-judge label agreement, exact split disjointness, source/code/id hashes and no heldout observation leakage. Check the vectorized DP against separate pure-Python recursive search on finite synthetic 1–3-judge models and independent policy-risk calculations. Save every heldout prediction, revealed-judge sequence, cost, final belief and chosen operating point. The validation program independently recomputes headline metrics from these rows.

The application replays saved real item paths, exposes cost/coverage tradeoffs and disagreement patterns, and distinguishes programmatic reference from predicted verdicts. It performs no live model call or agent action. Use current UI/Unslop/Clean Slop/Humanizer guidance, distinct visual direction, accessible charts/tables, text tools and validated shared editor. Record CUA interactions/screenshots, viewport/200% checks, accessibility, performance and remaining manual gaps. Public publication requires parent-agent privacy review of an explicit allowlist; no private tracker, resume, outreach or gated data is published. No message is sent to a professor.
