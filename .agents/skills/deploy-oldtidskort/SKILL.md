---
name: deploy-oldtidskort
description: Deploy, dry-run or diagnose the Oldtidskort GitHub Pages release, which is built and published by the GitHub Actions workflow deploy.yml (fresh source data, site build, validation, Pages deployment and live verification). Use for release, publication, deployment, or deployment diagnosis of kasperjunge/oldtidskort; do not use for ordinary application development.
---

# Deploy Oldtidskort

Run every command from the repository root. Deployment is done by the GitHub
Actions workflow `.github/workflows/deploy.yml`; treat it as the single source of
truth for the build and publish steps and do not reproduce them by hand. It runs
on push to `main`, every Monday at 04:00 UTC, and on manual dispatch:

1. `build`: `oldtidskort build all --refresh`, `oldtidskort site data`,
   `npm ci` + `npm run build` in `web/`, `oldtidskort site validate web/dist`,
   then uploads `web/dist` as the Pages artifact.
2. `deploy`: publishes with `actions/deploy-pages`, then verifies that the live
   `data/lokaliteter.json` has the same sha256 as the built file (up to ~3 min).

## Choose the operation

- **Dry-run** (the user asks to inspect, prepare, test or check a deployment):
  run `make data-refresh site` locally. This downloads fresh public source data,
  builds `web/dist` and validates it, but publishes nothing. Report the counts
  and size printed by `oldtidskort site validate`, and say that nothing was
  deployed.
- **Deploy** (only when the user explicitly asks to deploy, publish, release or
  make the current version live):
  1. `gh workflow run deploy.yml --ref main`
  2. Find the new run with `gh run list --workflow deploy.yml --limit 1` and
     follow it with `gh run watch <run-id> --exit-status`.
  3. Report the result of the "Verify live data file" step and the live URL
     (https://kasperjunge.github.io/oldtidskort/).
- **Ambiguous intent**: do a dry-run and say that nothing was deployed. Never
  infer permission to deploy from a request to diagnose or check.

The workflow deploys what is on `main` on GitHub, not the local worktree. Before
deploying, run `git status --short --branch` and `git fetch origin main`, and tell
the user if local commits or changes are not on `origin/main`; do not push,
commit or change branches on your own.

## Diagnose failures

- `gh run list --workflow deploy.yml --limit 5` shows recent runs.
- `gh run view <run-id> --log-failed` shows the log of the failed steps.
- Identify the failed phase (data fetch, site data, web build, validation,
  deployment, live verification) and report it with the relevant log lines.
- Do not bypass failed validation, edit generated data by hand, or publish
  any other way (no manual pushes to a Pages branch).
- If only live verification timed out, publication may still be propagating:
  check https://kasperjunge.github.io/oldtidskort/data/lokaliteter.json and the
  run's deployment status read-only before proposing another deployment.
