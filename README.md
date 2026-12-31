# Judge Circuit Lab

[Original study website](https://harsh23kashyap.github.io/judge-circuit-lab/) · [Interactive review](https://harsh23kashyap.github.io/judge-circuit-lab/upgraded/)

A reduced CPU study of the finite query/stop idea in [Circuits of LLM Classifiers](https://arxiv.org/abs/2610.30076), with a conservative empirical extension and an interactive saved-path application.

At the predeclared mean budget of 2 recorded verdicts, the conservative circuit moves macro balanced accuracy from **76.119% to 76.278%**, and the worst eligible criterion-by-difficulty slice from **65.271% to 65.776%**. Both use **1.8054** mean verdict units. The extension **misses the frozen +1 percentage point worst-slice target**, and both paired bootstrap intervals include zero. This is a bounded negative result, not evidence of a reliable improvement.

The application shows 120 metadata-stratified examples plus all 42 primary prediction disagreements, including 23 fixes and 19 regressions. All 4,306 heldout criterion items determine the metrics. The finite nominal and fixed-order policies have identical predictions and paths at the primary operating point; adaptive order adds no measured advantage there.

## What was actually done

- Read the full 40-page selected paper, including proofs and appendices, and the relevant official implementation files. [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md) names the files read and the excluded work.
- Projected eight numeric/identity columns from all seven public AgentJudgeBench judge configurations using bounded HTTP ranges. No model was called and no text-heavy bulk corpus was downloaded.
- Selected and hash-froze exactly 1,000 base IDs before fitting: 600 training, 200 development and 200 test. All generator/difficulty variants and both criteria stay in one split. The joined slice contains 21,776 criterion items.
- Implemented the paper's finite Bellman recurrence under a task-conditioned empirical joint belief. The neural prompt representation, embeddings and the full paper frontier are omitted.
- Added a rectangular worst-model policy over the nominal and 32 whole-training-group bootstrap beliefs. Alpha, lambda and ambiguity choices use development data only.
- Compared prior/single-judge/majority references, a training-ordered cascade, nominal adaptive circuits and the conservative extension. Shared-cost abstention, observed-mixture reweighting and cost-misspecification analyses remain secondary.
- Validated the DP against an independent recursive oracle on small exact problems. A separate metric implementation recounts 266,972 saved outputs across 62 operating points/references.

## Reproduce

Python 3.11. No GPU, credentials, paid API or live judge is required to reproduce the saved-data study.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python src/study.py
.venv/bin/python src/validate_results.py
.venv/bin/python src/audit_primary.py
python3 build_website.py
python3 -m http.server 8808 --directory website/dist
```

The versioned `derived/paired-rows.json`, `derived/frozen-ids.json` and freeze hashes reproduce the analysis without another download. `scripts/acquire.py` can refresh the pinned public numeric projection when the original source is available; it verifies existing projections, enforces range caps, parses CLI arguments strictly and prevents concurrent runs. Reacquisition is not required for routine validation. `sources/projection-ledger.json` and `sources/acquisition-attempts.json` preserve transfer evidence and interrupted-attempt bounds.

The application is static and reads saved results. It does not execute agents, train a model, reveal a new model output or infer the correctness of a new request.

## Read the evidence

- [Frozen protocol](PROTOCOL.md), [pre-score clarifications](AMENDMENTS.md) and [acquisition rule](ACQUISITION_PLAN.md)
- [Findings and limitations](FINDINGS.md)
- [Independent validation](VALIDATION.md), [machine-readable validation](results/validation.json)
- [Exact summary](results/summary.json), [development selections](results/development-selection.json), [all heldout predictions and paths](results/test-predictions.json)
- [Primary disagreement audit](results/primary-audit.json)
- [Visual contract](UI-SPEC.md) and [UI review](website/UI-REVIEW.md)

Own code uses MIT. Derived dataset extracts use the declared Apache-2.0 source licence. Fonts include their OFL licences. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) records source attribution and boundaries. This project is independent and is not an affiliation with or endorsement by the paper authors.
