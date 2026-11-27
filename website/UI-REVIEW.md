# UI review

Audited 28 November 2026 against ../UI-SPEC.md with current UI, Unslop, Clean Slop and formal Humanizer guidance. `npx ui-skills@0.2.4 get baseline-ui` was also read; npm reported 0.2.4 current. Existing native HTML buttons/fieldset/dialog/details remain the component primitives. A React/Tailwind migration would add no value to this static evidence replay.

## Visual and interaction review

| Pillar | Score | Evidence and remaining limit |
|---|---:|---|
| Copy | 3/4 | The missed target, 23 fixes/19 regressions and nominal-probability limitation lead the result. Raw source text is absent, so request IDs need their displayed criterion/generator/difficulty context. |
| Visuals | 3/4 | Branching circuit is the opening focal point; actual path replay, frontier, signed slice deltas and error-correlation matrix answer different questions. Tiny primary changes are shown as deltas rather than indistinguishable overlapping dots. The large workbench retains some unused vertical space beside its control rail. |
| Color | 3/4 | Porcelain/mulberry tokens are distinct from the other studies. Main text/token combinations measure at least 4.976:1. Utility editor chrome retains its own inherited neutral palette. |
| Type | 3/4 | Local Bricolage/Hanken establish the hierarchy; tabular metrics and all text scale through the shared tools. Long source IDs and wide charts use named local scrolling regions. |
| Spacing | 3/4 | Controls, captions and data tables use a consistent scale. Case buttons no longer shrink into overlapping multi-line labels. The scientific tool is intentionally taller than its graph alone. |
| Experience | 3/4 | All 84 scientific control combinations, saved observations, final outcomes, zero-query abstention, empty search, motion controls, editor restoration and missing-data recovery were checked. Native speech output and every inherited rich-text formatting command remain untested. |

These are local reviewer judgments, not a certification or an external design score.

## CUA evidence

- 42 forced-prediction and 42 shared-abstain combinations: both criteria × three policies × seven budgets. Every control resets to a valid initial state.
- Playback completes; Pause, Previous, Next and Restart work. A real displayed disagreement shows nominal correctly predicting 0 and conservative incorrectly predicting 1 after requesting Claude instead of Gemini. Both corrections and regressions are retained.
- All eight detail panels open. Exact tables contain 31 forced operating points/references, six difficulty slices and a seven-row correlation matrix. All chart values derive from the saved summary.
- Source Content/Styles, Apply, Save and Cancel restore application controls. The source editor now targets the explicit owned stylesheet ID; an earlier browser-extension style had otherwise been selected. Exported style markup preserves the ID.
- Actual embedded document widths 1440, 768 and 390 match their scroll widths at 100%; no document overflow. A 390px document at toolbar 200% also stays 390px. Tables/path/chart regions scroll locally so figure labels remain readable.
- Parent-agent native in-app-browser check independently confirms actual 390 px at 100% and 200%, the 42-case changed-prediction queue, conservative Next, source Styles, Back, Cancel and nonzero icons. Source Back spans x140.23–230.38 at 200%; toolbar controls have 44 px targets and 14 px SVGs.
- The case list's first measured items have 62.29/80.88 px natural heights with 8 px gaps; labels do not overlap.
- Keyboard Tab moves from Nominal to Conservative policy; focus indicators, skip link, fieldset legends, pressed state, source dialog and live path explanation are present. This is a DOM/keyboard audit, not a native VoiceOver session.
- Missing saved data produces an inline alert and a Reload saved records action, and hides the unusable workbench.

## Accessibility

Axe-core 4.10.3, WCAG 2 A/2 AA/2.1 AA plus best-practice: final scan **0 violations, 42 passes** after changing the control rail from an inappropriate nested complementary landmark to a labelled group. The final enlarged-page scan retains 115 contrast nodes for manual review, mostly SVG. Main text/background token contrast ranges 4.976–12.602:1; charts also have named exact tables. Automated zero violations does not resolve every manual item or certify screen-reader behavior.

## Evidence boundaries

Private screenshots and scan/control records are under `Professor-Outreach/analysis/flavio-qa-2026-11-28`; the parent's native-phone screenshot is in ignored `website/qa/screenshots`. None is bundled publicly. No headless browser, Playwright/Puppeteer process or CDP driver was used outside CUA. Hosted performance and publication evidence are recorded in ../DELIVERY.md and ../results/quality.json: official PSI mobile and desktop each score 100 in performance/accessibility/best practices/SEO for implementation 4f128d9. The report retains the unscored diagnostics and manual gaps.
