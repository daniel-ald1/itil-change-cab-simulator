# ITIL Change CAB Simulator

Review synthetic IT changes, trace service dependencies, and compare risk before a change advisory board decision.

[![CI](https://github.com/daniel-ald1/itil-change-cab-simulator/actions/workflows/ci.yml/badge.svg)](https://github.com/daniel-ald1/itil-change-cab-simulator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![Change review queue, service impact, and failure rate](assets/cab-dashboard.png)

## Run locally

Use Python 3.13. Create and activate a virtual environment, then run:

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

With pre-commit and gitleaks on your PATH, run `pre-commit install` to scan staged changes at commit time.

## Review a change

Select a request to see its direct and downstream service impact. Switch the rollback plan on or off to see how the recommendation changes. The decision history shows the original board rationale for each decided request.

The simulator adds likelihood (1 to 3), two points per affected critical service (up to three services), and two points when a rollback plan is missing. Scores up to 4 recommend approval, 5 to 7 require review, and 8 or above recommend deferral. DuckDB walks the dependency graph and counts each reachable service once.

Change failure rate divides failed and rolled-back implementations by completed implementations. Pending and deferred requests have no implementation outcome.

## Limitations

The risk thresholds are simulation rules. The dependency graph and decision history come from a fixed synthetic dataset. What-if changes live in the current session and do not write back to the approval history.
