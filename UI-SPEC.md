# Judge Circuit Lab: visual contract

The page lets a researcher inspect how a finite classifier circuit spends its next verdict, then judge whether the conservative extension earned its extra caution. It is a replay of saved real benchmark outputs, not a live agent or a new classifier endpoint.

Direction: a probability switchyard. A large, angled branching circuit occupies the first screen; selecting an operating point lights only the judges actually queried. The layout follows the question: visual replay first, measured tradeoffs second, limits and exact records on demand. Avoid the repeated paper-card layout used by the earlier sites.

Palette: cool porcelain `#eef0ed`, pale mineral `#e1e5df`, ink `#25322f`, quiet text `#53635d`, muted mulberry `#704550` for the active route, brass `#a58b59` only for the reference reveal. No glows, gradient text, noise or rainbow series. Body contrast must meet 4.5:1; chart lines have text labels, dash patterns and exact table alternatives.

Typography: a distinctive sans display paired with a restrained sans body, locally served under verified free font licences. Sentence case throughout. Tabular numbers for metrics. No invented badges or promotional claims. All text scales through `--font-scale` and remains usable at 200%.

Composition: a 5:7 asymmetrical hero becomes one column below 800px. Main tool uses a compact selection rail and one spacious circuit stage. At narrow widths controls wrap in source order; code/graphs may scroll inside named regions while the document must not overflow. Spacing uses 4/8px increments. Buttons use 8px corners, the main stage 20px; ordinary facts use rows rather than floating cards.

Motion: one manually replayable route-drawing sequence, short node transitions and stateful play/pause. Nothing moves indefinitely. Reduced-motion preference starts still and changes states immediately. A visible motion control affects every application animation. No results depend on animation completing.

Required states: initial saved case, next/restart/play/pause/final state, zero-query policy, abstention result, empty case search, every budget/method/task selection, expandable tables, source/data links, keyboard focus, 390/768/1440 widths, text200%, reduced motion, editor Apply/Save/Cancel/Back and content-restored event wiring. Shared utility header groups must wrap and not shrink; all buttons remain in the viewport.

Truth boundary: every chart reads saved results. Development-selected budget is a mean constraint, not a per-example cap. Units are criterion-specific recorded verdicts, not dollars or physical model calls. The empirical belief omits the original neural prompt representation. A negative extension outcome remains the main finding.
