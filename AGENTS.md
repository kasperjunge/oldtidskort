# AGENTS.md

Guide for coding agents (Codex, Claude Code, ...) working in this repository.
`CLAUDE.md` only imports this file; keep all agent guidance here.

## Purpose

Oldtidskort is an open, interactive map of Danish burial mounds (Fund og
Fortidsminder WFS), built to work well on phones. The Python data pipeline also
builds datasets that are deliberately NOT on the map: runestones (Wikidata +
Runor + Fund og Fortidsminder), OSM place names dated by their suffix, and OSM
churches. A compact JSON file of the burial mounds feeds a static Svelte +
MapLibre web map published on GitHub Pages:
https://kasperjunge.github.io/oldtidskort/

## Layout

```
src/oldtidskort/        Python package (uv)
  paths.py              the only place that computes repo paths
  cli.py                `oldtidskort` CLI (typer)
  pipeline.py           build orchestration (sources, combined dataset, runestones)
  site.py               compact web data (lokaliteter.json) + built-site validation
  core/                 shared helpers: geo, http, io, models, periods, WFS, Wikidata
  sources/              one module per data source (registry in sources/__init__.py)
  research/runestones/  documented runestone research -> data/derived/runestones/
tests/                  pytest (no network)
web/                    Svelte 5 + Vite + TypeScript SPA (npm)
  src/                  App.svelte, lib/{components,data,filters,map,state}
  public/               static files; public/data/ is generated and gitignored
  e2e/                  Playwright smoke tests with a committed fixture
data/                   see "Data rules"
docs/                   Danish documentation (architecture, development, sources, data model)
.github/workflows/      ci.yml (checks) and deploy.yml (GitHub Pages)
.agents/skills/         repo skills (canonical); .claude/skills symlinks here
```

## Language

- Documentation, README, CONTRIBUTING, docs/ and GitHub templates: **Danish**.
- Code: **English** - identifiers, comments, docstrings, CLI help/log/error
  messages, workflow step names, commit messages. This file is English too.
- Keep as-is (Danish): data values and data-contract keys (site_type values
  `gravhoej`/`runesten`/`bynavn`/`kirke`, period keys such as `stenalder`,
  `bronzealder`, ..., `ukendt`, source names `fund_og_fortidsminder`,
  `bynavne_osm`, `kirker_osm`, CSV column names, GeoJSON property names,
  `lokaliteter.json`) and all user-facing web UI text.

## Commands

Use the Makefile (`make help` lists everything):

| Command | What it does |
| --- | --- |
| `make setup` | `uv sync --extra dev`, `npm ci` in web/, install pre-commit hooks |
| `make data` | `oldtidskort build all` (uses the download cache) |
| `make data-refresh` | same, but downloads every source again (slow) |
| `make site-data` | write `web/public/data/lokaliteter.json` |
| `make dev` | site-data + Vite dev server |
| `make site` | site-data + production build + `oldtidskort site validate web/dist` |
| `make preview` | serve `web/dist` |
| `make lint` / `make format` | ruff + svelte-check + prettier |
| `make typecheck` | mypy on `src` |
| `make test` | pytest + vitest |
| `make e2e` | Playwright smoke tests (fixture data, no network) |
| `make check` | lint + typecheck + test |

Useful CLI commands: `uv run oldtidskort sources`, `uv run oldtidskort build
<source|runestones|map|all> [--refresh]` (`map` = only what the web map uses,
i.e. `fund_og_fortidsminder`), `uv run oldtidskort site data|validate`,
`uv run oldtidskort inspect <source>`.

`make data`/`make data-refresh` fetch public data over the network (Fund og
Fortidsminder is ~100k features) - only run them when the task needs real data.

## Architecture (brief)

1. Each source in `sources/` fetches raw data into `data/raw/`, normalises it to
   the shared model in `core/models.py` and writes GeoJSON to `data/processed/`.
   `pipeline.py` also writes the combined dataset.
2. `build runestones` combines Wikidata, Runor and the raw Fund og Fortidsminder
   file into the research CSVs in `data/derived/runestones/` and the map layer
   `data/processed/runesten_lokationer.geojson`. `build all` runs it after the
   other sources.
3. `site data` (`site.py`) compacts the map layers (`site.LAYERS`, burial mounds
   only) into
   `web/public/data/lokaliteter.json` (format `oldtidskort-v2`, array rows).
4. The web app fetches `./data/lokaliteter.json` at runtime; Vite builds
   `web/dist`, which is what gets deployed.

All paths come from `oldtidskort.paths` (root override: `OLDTIDSKORT_ROOT`).
Never compute repo paths from `__file__` anywhere else.

## Data rules

- `data/curated/` - hand-maintained input (place-name suffixes). Edit by hand,
  with sources.
- `data/derived/` - generated, committed snapshots (runestone research CSVs,
  produced by `oldtidskort build runestones`). **Never edit by hand**; change
  the code and regenerate.
- `data/raw/`, `data/interim/`, `data/processed/` and `web/public/data/` -
  gitignored caches and build output. Never commit them.

## Testing expectations

- Run `make check` before finishing any change; it must pass.
- The map shows burial mounds only, by design; adding a layer is a product
  decision for the owner, not a refactor.
- UI changes must work on phones (the panel is a bottom sheet below 720px):
  check a narrow and a wide viewport.
- Run `make e2e` as well for UI changes (needs `cd web && npx playwright
  install chromium` once).
- Add or update tests with behaviour changes: pytest for Python (no network;
  use fixtures), vitest for pure TS modules in `web/src/lib`, Playwright for
  user-visible flows.
- Keep mypy at 0 errors and ruff/prettier clean.

## Deploy

Deployment is GitHub Actions only (`.github/workflows/deploy.yml`): on push to
`main`, weekly (Monday 04:00 UTC) and on manual dispatch. It first runs the full
CI (`ci.yml` as a reusable workflow), then refreshes the map layers
(`oldtidskort build map --refresh`, i.e. burial mounds only), builds the site, validates it (including the
minimum feature counts in `site.MIN_COUNTS`), deploys to GitHub Pages and
verifies the live data file.

Prerequisite: the repository's Pages source must be **GitHub Actions**
(`gh api repos/kasperjunge/oldtidskort/pages --jq .build_type` must print
`workflow`; switch once with `gh api -X PUT repos/kasperjunge/oldtidskort/pages
-f build_type=workflow`). With the legacy `gh-pages` branch source the workflow
cannot publish. GitHub disables the weekly schedule after 60 days without
repository activity; re-enable it with `gh workflow enable deploy.yml`. To deploy manually: `gh workflow run deploy.yml --ref main`, then
`gh run watch`. Diagnose with `gh run view <run-id> --log-failed`. Never deploy
unless explicitly asked; see `.agents/skills/deploy-oldtidskort/SKILL.md`.

## Commit style

Conventional Commits in English, e.g. `feat(web): add period filter`,
`fix(pipeline): handle empty WFS page`, `docs: ...`, `chore(deps): ...`.
Do not commit secrets or `.env`.
