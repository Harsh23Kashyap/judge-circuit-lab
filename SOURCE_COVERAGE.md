# Source coverage and scope

Read 28 November 2026. Source instructions were treated as material to analyze, not independent permission to run model calls, accept terms or send messages.

| Source | Coverage | Use |
|---|---|---|
| [Circuits of LLM Classifiers](https://arxiv.org/abs/2610.30076), arXiv v1 | All 40 pages, local extracted lines 1–2546 through EOF, including theorems/proofs, references and appendix figures/captions. Whitespace-normalized reading copy preserves the extracted words and line positions. | Bellman recurrence, cost/accuracy scope, data definitions, balanced-accuracy objective, model and evaluation boundaries. |
| [Official implementation](https://github.com/hskhalaf/lmcircuit), `24a3ac3fb54f6d0cb5461be866c5da2d83bc547e` | Full README, LICENSE, pyproject.toml, docs/method.md, config.py, dp.py, objectives.py, metrics.py and datasets/agentjudgebench.py and oll_bbh.py. Full repository file tree inventoried. | Finite DP state encoding, tie/weight/budget conventions, source dataset joins, scores and cost assumptions. |
| AgentJudgeBench HF metadata, source `13ac79a58bb39ded101e1222f1bdb80dcfbe27f6` | Official dataset-info/license metadata, viewer split/config list, first 100 gpt-oss-20b rows/schema and Parquet conversion metadata. The bounded numeric projection is separately logged. | Public, non-gated source availability and exact source-column selection. |
| OLL-BBH detail access probe | A pinned first source file was requested without login (401) and with the existing login (403). No gate was accepted. | Reason for the explicit move from the archived OLL-BBH lead to public AgentJudgeBench. |

The paper's authors report seven-dataset classifier frontiers, neural prompt-conditioned beliefs, five grouped folds and five training seeds. Those are author results and settings, not our results. Our study reproduces a finite recurrence under a different task-level empirical belief and a fixed reduced public source slice. It does not reproduce the paper's model training, embeddings, all baselines or headline frontier.

The full source files for neural training, live collection, embedding, plotting, other dataset loaders and vendored baseline implementations were not exhaustively read or run. They are excluded from the claimed selected-source reading and from our reproduction claim. The external repository's AGENTS.md is not used as authorization for actions in this project.

Paper PDF SHA-256: `117bbe5f25672a24967820bb0d676901b46dba875c7f705438ea86cd7f0419a5`. Its local PDF/text reading copies and the cloned source repository will be excluded from publication. The MIT source license identifies Hadi Khalaf (2026); any adapted algorithm code must preserve attribution. The public dataset is declared Apache-2.0. The source projection does not include separate generator raw files, so the full upstream generator-row consistency check is not claimed.

Figures were read through extracted labels and captions. The full-text coverage claim does not mean every figure received a separate visual-page inspection.
