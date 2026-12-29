<p align="right"><a href="README.md"><b>简体中文 →</b></a> · <b>English</b></p>

<div align="center">

# web-perf-audit-skill

<p align="center">
  An Agent Skill and local rule engine built on Google Lighthouse for Web performance audits<br/>
  Turning "the site is slow" into 68 evidence-backed findings with metric impact and verification steps
</p>

[![skills.sh](https://skills.sh/b/gtopia/web-perf-audit-skill)](https://skills.sh/gtopia/web-perf-audit-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-Standard-green)](https://agentskills.io)
[![Node 22+](https://img.shields.io/badge/Node-22%2B-brightgreen)](https://nodejs.org/)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)

</div>

---

## Why it exists

A single Lighthouse score cannot tell you what to fix first, how much it will help, or how to prove there was no regression. This Skill breaks a performance audit into **68 unique `WPERF-*` checks across nine domains**, executed in four layers: local Lighthouse cold-cache sampling → lightweight HTTP/DOM probing → deterministic rule evaluation → AI root-cause clustering and fix prescriptions.

- Per-item evidence (URL, selector, transfer bytes, timings, response headers) and code-level fixes
- **Every recommendation binds a metric, an expected gain range, and a verification step** — no invented certainties
- Conclusion-first report with `Blocker → Critical → High → Medium → Low` prioritization by impact and effort
- Honest boundaries: lab and CrUX field data are never mixed; INP comes only from field data; `unknown` never counts as `pass`
- Re-audit `diff` and ratchet gate: same-profile p75 comparison, blocking regressions

> All conclusions and gain ranges are lab estimates and internal heuristics; they do not replace Lighthouse/WebPageTest authority or real-user measurements.

## Core capabilities

| Capability | Description |
|---|---|
| **68-check single source of truth** | `references/checks.json` defines 68 unique `WPERF-*` IDs; quality gate verifies uniqueness and evaluator coverage |
| **Free, quota-free local measurement** | `scripts/collect.mjs` drives local Lighthouse 13 programmatically with repeated cold-cache runs and p50/p75 summaries |
| **Standard-library HTTP/DOM probe** | `scripts/probe.py` checks redirect chains, compression, cache headers, static-asset cookies, blocking scripts, resource hints, image dimensions/formats, `@font-face`, DOM size; SSRF guard and rate limits by default |
| **AI evidence handoff** | `ai-bundle.json` feeds the Agent to cluster root causes into `ai-analysis.json` and render the final reports |
| **Three deliverables** | `体检报告.md` (technical), `整改清单.md` (issue-ready checklist), `体检报告.html` (self-contained, shareable) |
| **Re-audit & ratchet** | `scripts/compare.py` validates profile consistency and diffs p75/core metrics with a 50ms noise floor and 0.01 CLS zero-baseline threshold; `--strict` exits 1 on regression |

## Quick start

### 1. Install as an Agent Skill

Based on the open [Agent Skills](https://agentskills.io) protocol. Tell your Agent:

```text
Install this skill: https://github.com/gtopia/web-perf-audit-skill
```

Or use the `skills` CLI:

```bash
npx skills add gtopia/web-perf-audit-skill
npx skills add gtopia/web-perf-audit-skill -a claude-code
npx skills add gtopia/web-perf-audit-skill -a '*' -g -y
```

Or install from the repository root (the repository root is the Skill directory):

```bash
git clone https://github.com/gtopia/web-perf-audit-skill.git ~/.agents/skills/web-perf-audit-skill
# or copy from this repository root
cp -R . ~/.agents/skills/web-perf-audit-skill
```

Then invoke `$web-perf-audit-skill` explicitly or naturally:

> $web-perf-audit-skill Run a full performance audit on https://example.com with a detailed report and fix plan.  
> $web-perf-audit-skill LCP is terrible on this page — find the root cause and rank fixes by impact.

### 2. Runtime prerequisites

**No manual Lighthouse install required**: `lighthouse` and `chrome-launcher` are declared in the root `package.json`. On first run, `collect.mjs` detects missing modules and installs them automatically (`npm install --ignore-scripts --no-audit --no-fund`, falling back to `~/.cache/web-perf-audit-skill` if the Skill directory is read-only). Their source is never bundled here.

For offline or restricted environments, disable auto-install and install manually:

```bash
WPERF_NO_AUTO_INSTALL=1 python3 scripts/run_audit.py --url https://example.com --out-dir ./audit
# or pre-install once
npm install
```

Requires **Node 22+**, **Python 3.9+**, and local **Google Chrome / Chromium** installed by the user (`CHROME_PATH` if non-standard). Optional field data: set `PSI_API_KEY` and pass `--crux`.

### 3. Run an audit

```bash
python3 scripts/run_audit.py --url https://example.com --out-dir ./audit --runs 3
python3 scripts/analyze.py --findings ./audit/findings.json \
  --collect ./audit/collect.json --probe ./audit/probe.json \
  --ai-analysis ./audit/ai-analysis.json --out-dir ./audit
python3 scripts/compare.py --before ./audit/findings.json --after ./audit2/findings.json \
  --before-collect ./audit/collect.json --after-collect ./audit2/collect.json \
  --out ./diff.md --strict
```

### 4. Report structure

Conclusion first (Top 3 bottlenecks + this week's three tasks + measurement profile) → overview (p50/p75 metrics, rule counts, resource profile) → root-cause clusters and prescriptions → 68-item findings table → prioritized roadmap → boundaries and owner-only items → re-audit and ratchet.

## Project structure

```text
web-perf-audit-skill/          # repository root is the Skill directory
├── SKILL.md                      # Trigger, discipline, routing, 5-step workflow
├── README.md / README_EN.md      # Documentation
├── LICENSE                       # MIT + Apache-2.0 dependency notice
├── CONTRIBUTING.md / VERIFICATION.md / CHANGELOG.md
├── package.json                  # Runtime dependencies (lighthouse / chrome-launcher)
├── references/                   # checks.json / checks.md, methodology, report-template, glossary, usage-prompts
├── scripts/                      # run_audit.py, collect.mjs, probe.py, analyze.py, compare.py, generate_release_notes.py, quality_check.py
├── examples/                     # make_fixtures.py, ai-analysis.sample.json
├── evals/evals.json              # 3 evaluation scenarios
├── assets/report.html.tpl        # Self-contained HTML report template
└── .github/workflows/
    ├── ci.yml                    # Quality gate + fixture end-to-end checks
    └── release.yml               # Tag-triggered GitHub Release with generated notes
```

## Local verification

```bash
python3 scripts/quality_check.py
python3 examples/make_fixtures.py --out /tmp/wperf-fixtures
cd /tmp/wperf-fixtures/slow-site && python3 -m http.server 8766 --bind 127.0.0.1 &
cd /tmp/wperf-fixtures/fast-site && python3 -m http.server 8767 --bind 127.0.0.1 &
python3 scripts/run_audit.py --url http://127.0.0.1:8766 --out-dir /tmp/wperf-before --runs 2 --allow-private
python3 scripts/compare.py --before /tmp/wperf-before/findings.json --after /tmp/wperf-after/findings.json \
  --before-collect /tmp/wperf-before/collect.json --after-collect /tmp/wperf-after/collect.json --out /tmp/wperf-diff.md
```

See [VERIFICATION.md](VERIFICATION.md) for measured results and known limitations.

## References

- [Google Lighthouse](https://github.com/GoogleChrome/lighthouse) (Apache-2.0)
- [Web Vitals](https://web.dev/articles/vitals)
- [Chrome UX Report](https://developer.chrome.com/docs/crux)
- [PageSpeed Insights API](https://developers.google.com/speed/docs/insights/v5/get-started)

## Boundaries & disclaimer

Diagnosis and prescriptions only — no frontend rewrites, no production changes, no stored credentials. The probe sends GET only, refuses private addresses by default, and stops on 403/429. Lab numbers are simulated estimates, not real-device measurements; mobile conclusions must state the target device and network. CrUX data is only available with a valid `PSI_API_KEY` and sufficient site traffic; missing data stays `unknown`. Gain ranges are estimates, not guarantees.

## Third-party licenses

This repository's own code and docs are [MIT](LICENSE). Runtime dependencies `lighthouse` and `chrome-launcher` are **Apache-2.0 (Copyright Google LLC)**, installed separately by the user and never bundled or redistributed here. Vendoring Lighthouse source would require preserving its Apache-2.0 license and NOTICE. `Lighthouse` and `Chrome` are Google trademarks; MIT does not grant trademark rights or imply endorsement.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) © 2026 秋池(https://github.com/gtopia)
