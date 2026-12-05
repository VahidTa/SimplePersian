# Blind Paknevis Check on Networking Outputs

This directory stores the 16 outputs returned by Paknevis for the 8 Persian networking pairs (`evals/results/networking-2026-12-05`).

## Method

We generated an anonymized A/B worksheet with `blind_eval.py prepare --results-dir evals/results/networking-2026-12-05 --seed 42`. Each `Version A` and `Version B` text went into Paknevis without exposing baseline or skill identity. After saving `P1-versionA.txt` through `P8-versionB.txt`, we normalized Markdown bold markers and ASCII digits before counting real prose edits.

## Per-pair prose edits

| Pair | Scenario | Baseline edits (`per 100w`) | SimplePersian edits (`per 100w`) | Main Paknevis edits |
|---|---|---:|---:|---|
| `P1` | `net-bgp-route-leak-runbook` | 2 (`1.28`) | 2 (`1.16`) | Base: `به طور`, semicolon; Skill: `مبدأ`, `به‌صورت` |
| `P2` | `net-bgp-rr-peering` | 2 (`1.05`) | 3 (`1.55`) | Base: `به‌عنوان`, `قابل‌دسترس`; Skill: `به‌عنوان` (2x), `مبدأ` |
| `P3` | `net-evpn-mac-flap-runbook` | 4 (`1.88`) | 8 (`4.76`) | Skill had 6x `سوییچ` to `سوئیچ` and 2x `جابه‌جایی` |
| `P4` | `net-evpn-vxlan-fabric` | 4 (`2.68`) | 1 (`0.65`) | Base: `درحالی‌که`, `Leaf ها`, spacing; Skill: `به‌عنوان` |
| `P5` | `net-mpls-l3vpn-design` | 0 (`0.00`) | 1 (`0.70`) | Skill: `یکتاساز` split to `یکتا ساز` |
| `P6` | `net-mpls-lsp-blackhole-runbook` | 4 (`2.44`) | 3 (`1.88`) | Skill: `کم بود` misjoined to `کمبود` (tool error) |
| `P7` | `net-oncall-bgp-flap-reply` | 24 (`3.93`) | 9 (`4.21`) | Base: 6x `پکت لاس`, `ریست‌شدن`, `بسته‌های`; Skill: `تأخیر`, `نوبت` |
| `P8` | `net-oncall-evpn-silent-host-reply` | 32 (`2.95`) | 2 (`0.71`) | Base: `جنریت` (2x), `نتیجهٔ`, `لیست`, `تست`; Skill: `جدول‌کش`, `تأیید` |

## Totals

- All 16 texts: Baseline had 72 prose edits (`2.65` per 100 words across 2,712 words). SimplePersian had 29 prose edits (`1.95` per 100 words across 1,486 words), which is 59.7% fewer total edits.
- On-call chat replies (`P7` and `P8`): Baseline had 56 prose edits (`3.31` per 100 words). SimplePersian had 11 prose edits (`2.22` per 100 words), which is 80.4% fewer total edits and 32.9% lower rate.
- Technical docs (`P1` to `P6`): Baseline had 16 edits (`1.57` per 100 words). SimplePersian had 18 edits (`1.82` per 100 words), or 10 edits (`1.01` per 100 words) without the 6 `سوییچ` spelling flips and 2 Paknevis bugs.

## Findings

1. SimplePersian eliminated all Finglish (`پکت لاس`, `جنریت`, `لیست`, `تست`) and broken `ـه‌ی` ezafe endings (`نتیجه‌ی`, `همه‌ی`). Paknevis edited those patterns only in baseline outputs.
2. Paknevis exposed missing ZWNJ compound checks in `evals/sp_lint.py` (`به صورت`, `به عنوان`, `به درستی`, `جابجایی`). We added those rules and `ـه‌ی` checks to `evals/sp_lint.py`.
3. Paknevis clashed with domain preferences and sometimes hurt prose quality. It flipped `سوییچ` to `سوئیچ` (against `networking.simple-persian.json`), changed `شیفت` to `نوبت`, added semicolons (`؛`), and merged `کم بود` into `کمبود`.
