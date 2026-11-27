# Public delivery record

[Judge Circuit Lab](https://harsh23kashyap.github.io/judge-circuit-lab/) and its [research repository](https://github.com/Harsh23Kashyap/judge-circuit-lab) are published. The checked implementation is `4f128d9c819247bed314324e9ab16f554d23a8a0`.

[GitHub Actions run 46076784889](https://github.com/Harsh23Kashyap/judge-circuit-lab/actions/runs/46076784889) passed all 11 tests, the independent saved-result validator, primary audit, static allowlist build and Pages deployment. The code/data/protocol freeze hashes verify. Later delivery-record changes do not alter the measured application.

## Hosted behavior

CUA Chrome loaded the published page and exercised the changed-prediction queue and conservative replay. The observed case `diamond_398182e506be6a529594f587b8ea132e__smollm3_3b__medium__tool_selection` ends at prediction 1 against programmatic reference 0, exactly matching the saved regression. The queue contains 42 changed-prediction cases and retains both fixes and regressions. The checked hosted console has no warnings or errors.

Local CUA tested 84 scientific control combinations, playback/observations, zero-query abstention, empty search, details/tables, motion, text tools, source restoration and missing-data recovery. Actual 390/768/1440 px embedded document widths and a separate native in-app-browser 390 px check are recorded in website/UI-REVIEW.md. Phone 200% source controls remain reachable. Screenshots are private/ignored rather than bundled in the public repository.

## Official PageSpeed Insights

Observed through the official PageSpeed Insights UI on 28 November 2026 at 03:59 IST, using Lighthouse 13.6.0:

| Device | Performance | Accessibility | Best practices | SEO | FCP | LCP | TBT | CLS | Speed Index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [Mobile](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-judge-circuit-lab/ebint53rwp9up0kgld6hk9?form_factor=mobile) | 100 | 100 | 100 | 100 | 1.0 s | 1.0 s | 40 ms | 0.035 | 2.4 s |
| [Desktop](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-judge-circuit-lab/ebint53rwp9up0kgld6hk9?form_factor=desktop) | 100 | 100 | 100 | 100 | 0.3 s | 0.3 s | 20 ms | 0 | 0.4 s |

The table preserves the rounded values displayed in the report. Mobile uses an emulated Moto G Power / Slow 4G; desktop uses the service's custom throttling. Both are initial-load, single-page laboratory measurements. There is no CrUX field data for this new site, and scores may vary across runs.

Unscored diagnostics remain: a 222 KiB cache-lifetime opportunity on the static host, one long main-thread task and one non-composited animated SVG element. The one-shot circuit illustration is purposefully small; these diagnostics do not imply a zero-cost animation or a field performance guarantee. GitHub Pages controls response cache headers.

Automated accessibility 100 does not replace manual testing. Local axe reports 0 violations and 42 passes, with 115 SVG/contrast nodes still requiring scoped manual review. Main text token combinations measure at least 4.976:1, and all figures have exact named tables. A native VoiceOver speech session and every inherited formatting command were not performed.

No professor message was sent, and no private tracker, resume, application draft, correspondence, source paper, gated data or authentication material was published.
