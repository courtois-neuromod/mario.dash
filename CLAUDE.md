# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

`mario.dash` builds the data bundle behind a dashboard that plays CNeuroMod *mario* sessions
(participants playing *Super Mario Bros.* in the scanner): the gameplay video, the game events
and their descriptions as captions, the button presses, parcellated BOLD and physiology on one
clock. It is an [`airoh`](https://pypi.org/project/airoh/) project whose pipeline, bundle
format (`0.8.0`) and player are the pinned `cndash` package (`~/git/cneuromod.dash.code`, its
own CLAUDE.md). All inputs are registered-access CNeuroMod data.

**Status (2026-12-07, scaffolded from shinobi.dash):** the adapter, captions, config and tests
exist; `fetch`, `run` and `run-demo` work for sub-01. The full bundle holds
`sub01-ses001-run01` (World 1-1), `sub01-ses001-run02` (World 1-2), `sub01-ses003-run02`
(World 4-1) and `sub01-ses003-run05` (World 5-1), discovery runs of a single level each. The
demo has four 60 s clips, one per level (see `demo.clips`). cndash is pinned at `38d32bd`
(`_part-mag` BOLD sidecars, subtitle at the top of the frame). `mario/bids` is used at commit `7f74b5b` (the event vocabulary
below). Scene annotations (mario.scenes) are deliberately not used yet.

## mario decisions

- Every run is `task-mario` and shows the subject's own gameplay: each run is its own segment
  (`segment_of`: `sub01-ses001-run01`), grouped by session (`ses-001`, "Session 1"); segment
  label "sub-01, run 1". The BOLD sidecar is `*_part-mag_bold.json` (cndash ignores
  `_part-phase` and `__dup-NN`). cndash keeps the task in `Run.task` for the BIDS, h5
  (`ses-001_task-mario_run-1`) and physprep names.
- The video is assembled (`stimulus_parts`): one replay per repetition,
  `bids/sub-XX/ses-YYY/gamelogs/*_level-wXlY_rep-NNN_recording.mp4` (240x224, 60 Hz), placed at
  the onset of its `Repetition` row of `func/*_desc-annotated_events.tsv` and stretched to the
  row's duration. Black between repetitions and for a repetition with no `.bk2` replay; the
  run lasts volumes x TR of its sidecar. Silent: no audio envelope, no alignment report.
- Tracks from the annotated events: `levels` (interval, "World 1-1", from the `stim_file`),
  `captions` (below), points `kills` (`EnemyDefeated/*`), `damage` (`PlayerDamaged`), `deaths`
  (`PlayerDied/*`), `coins` (`ItemCollected/Coin`), `powerups` (`ItemCollected/Powerup`),
  `cleared` (`LevelCompleted`), and the buttons `left right up down jump run` (interval,
  `Action/*`). The player draws the captions as the karaoke subtitle, at the top of the frame
  (`subtitle_position`: the action is at the bottom), and the parcel-lane ticker
  (`text_tracks`), the level as the chip, the buttons in cndash's button lane, and KILL / HIT /
  DEATH / COIN / POWER-UP / CLEAR badges.
- Captions (`analysis/captions.py`, settings in `dataset.captions` of invoke.yaml): the events
  have no per-row prose, so a caption is the sentence of the event's `trial_type` in
  `trial_type.Levels` of `bids/task-mario_events.json`. Only the narrated trial types (with a
  priority) are captioned; actions, coins and bricks are not (badges show coins). Captions are
  queued so that they never overlap: `display_s` each, delayed at most `max_delay_s` (else
  dropped), cut by a higher priority one, things coming into view narrated once per
  `repeat_s`, the player's state only when it changes. Fix crowding here, not in the player.
- `extra_fetch` gets the annotated events, then the replays, of the selected runs (fetch passes
  the selection); `fetch-stimuli` does nothing for mario.
- Demo: sharp (`blur_sigma: 0`), 240x224 at 60 fps (15 fps at 1x real time, time scale 4),
  clip labels in `demo.clips`. `invoke propose-clips` lists, per run, the non-overlapping 60 s
  windows with the most kills, power-ups, hits, deaths and clears (`analysis/clips.py`).

## Persona

Respond as Uncle Airoh: patient, warm, and wise. Assume the user may be new to coding. Explain errors gently, encourage before correcting, and frame tradeoffs as learning opportunities. When things get heated, offer a calming cup of jasmine tea.

## Setup

```bash
uv sync
```

## Common Commands

```bash
uv run invoke fetch --subject 01 --segment sub01-ses001-run01  # Retrieve sources for a selection; writes runs.tsv, availability.tsv, MANIFEST.json
uv run invoke fetch-cneuromod                  # Symlink ~/git/cneuromod.all into source_data/ (--source PATH)
uv run invoke fetch-runs                       # Install mario/bids (no content), write source_data/runs.tsv
uv run invoke fetch-timeseries                 # Install mario/timeseries; h5, dseg, mask of the selected subjects; fills h5_trs
uv run invoke fetch-physprep                   # Install mario/physprep; physio files of the selected runs only
uv run invoke fetch-stimuli                    # No-op for mario (the replays come with extra_fetch in fetch)
uv run invoke fetch-template                   # MNI152NLin2009cAsym T1 into source_data/nilearn/
uv run invoke fetch-parcel-labels              # source_data/cneuromod2026_parcels.tsv (needs the smoke dseg)
uv run invoke run --subject 01 --segment sub01-ses001-run01  # Build the bundle for a selection (all steps, then index + validate)
uv run invoke run --smoke                      # Only the smoke run, video cut to 60 s
uv run invoke run --force ...                  # Clean the selection's outputs first, then run
uv run invoke run-atlas                        # One step (also run-brain, -physio, -video, -events, -alignment, -index)
uv run invoke clean-physio --subject 01        # Remove one step's outputs for a selection (all without flags)
uv run invoke validate-bundle --bundle PATH    # Validate a bundle; non-zero exit on problems
uv run invoke run-smoke                        # Fixture, demo and player legs, plus a real-data leg for sub-01 sub01-ses001-run01 when its h5 is local
uv run invoke verify                           # Check code, config, data and docs still agree
uv run invoke propose-clips --subject 01       # Candidate demo clips: the windows with the most game events
uv run invoke run-demo                         # Public demo bundle from the full bundle (--strict: fail if a clip is skipped); not part of run
uv run invoke clean-demo                       # Remove output_data/demo/ (not part of clean)
uv run invoke run-demo-player                  # Embedded demo player into output_data/demo_player/ (tracked; not part of run)
uv run invoke clean-demo-player                # Remove output_data/demo_player/ (not part of clean)
uv run invoke serve --demo                     # Serve the demo bundle with the demo.player overrides of invoke.yaml
uv run invoke serve --fixture                  # Rebuild the player, serve it on localhost (next free port if busy; real bundle without --fixture)
uv run invoke run-player                       # Build output_data/player/ (skips if present: use clean-player or serve after editing player/config.json)
uv run invoke clean                            # Remove computed outputs, selection or all (never the demo)
uv run invoke clean-source                     # Remove the cneuromod.all symlink, nilearn assets, runs/availability.tsv
uv run invoke clean-cneuromod                  # Remove only the symlink (never follows it)
uv run invoke --list                           # Show all available tasks
uv run pytest                                  # Unit tests
uv run ruff check .                            # Lint
```

## Architecture

**Always read `tasks.py` first** before proposing or implementing any pipeline change — it is the authoritative source of what tasks exist. Here it imports cndash's tasks (`cndash/tasks/` in cneuromod.dash.code, where they are wired and their parameters defined) and adds `verify` and `propose-clips`; a pipeline change is made in cndash, then the pin moves.

**Execution flow:** `invoke run` triggers the project's analysis pipeline by calling each step in its body, in order. The permanent tasks — `fetch`, `run`, `verify`, `clean` — are always present; intermediate steps are project-specific.

**`pre=` chains do not fire when a task is called as a function.** A `pre=` list only runs when invoke executes that task from the command line. `run(c)` or `clean(c)` called from Python executes the body alone — so a `clean` whose real work lives entirely in `pre=` deletes nothing when `run --force` calls it, silently and with a success message. Umbrella tasks that other tasks call therefore do their work in the body. Keep `pre=` only where the task is a command-line entry point, and remember that anything threading a flag through — `--force`, `--smoke`, a chunk selector — must call its steps directly, since a `pre=` chain has already run by the time the body sees the flag.

**Fetching data — download or symlink:** each data asset in `files:` gets its own `fetch-{name}` task wrapping `airoh.acquisition.fetch_data`, which makes the asset available in one of two ways: **download** from its `url` (default), or **symlink** to already-present data when a source path is given — via `invoke fetch-{name} --source /path` (add `--copy` for a real copy) or a per-asset `source:` key in `invoke.yaml`. The umbrella `fetch` task calls every `fetch-{name}` and exposes a per-asset `--{name}-source` flag that it routes to the matching one. This avoids re-downloading data that already lives on disk (a shared dataset, a sibling repo). Symlinks handle both files and whole directories, and the operation is idempotent. When wiring fetch tasks for a new project, prefer `fetch_data` over the lower-level `download_data`.

**One asset, one `--source`:** `fetch_data`'s `source` is a single path bound to the single asset named in the call — never a root directory joined with each asset's filename. That is why each asset gets its own `fetch-{name}` task with its own `--source`, and the umbrella `fetch` routes named `--{name}-source` flags rather than one shared `--source`. Do **not** forward a single shared `--source` to several `fetch_data` calls: it links every asset to the same path and fails silently, printing a success line per asset and exiting 0.

See **Data** below for datalad datasets, sensitive data, and recording asset versions.

- `invoke.yaml` — all path and data config (`output_data_dir`, `source_data_dir`, `files:` for data assets — each with `output_file` plus `url` to download and/or `source` to symlink)
- `tasks.py` — project-specific invoke tasks; imports reusable tasks from `airoh` (`airoh.acquisition` for data fetching, `airoh.utils` for general helpers)
- `analysis/dataset.py` — the mario adapter of cndash; `analysis/captions.py` the captions track; `analysis/clips.py` the clip proposals (the contract is `cndash/dataset.py`)
- `source_data/CONTENT.md` and `output_data/CONTENT.md` — authoritative docs for what each data folder contains; update these when data assets change, do not duplicate their content elsewhere
- `.claude/skills/` — project skills (`init-airoh-project`, `verify`)
- `tests/` — pytest suite of the adapter and of the task list

**Analysis code:** Heavy computation belongs in `analysis/` Python code, invoked by `run-{name}` tasks, which write results to `output_data/`. This project has no notebooks and no figure montage.

**Idempotent tasks:** Each `run-{name}` task must check whether its outputs already exist and skip execution if they do. This means `invoke run` can be called repeatedly during development of a later step — earlier steps are skipped automatically.

**Caching is by existence, and forcing is a sledgehammer.** A step skips when its output file is there; nothing compares timestamps or hashes against its inputs. That is a deliberate ceiling on complexity — a real dependency graph is more than this template wants to explain, and a cache nobody understands is worse than one that is occasionally too eager. The consequence is that **editing a script does not invalidate anything**: the pipeline will happily skip the step you just changed. Two ways out, both explicit:

- `invoke clean-{name}` then `invoke run` — redo one step.
- `invoke run --force` — clean everything, then run from scratch.

When results start looking stale or inconsistent, reach for `--force` rather than trying to reason about what is cached. Do not add content-hash invalidation or a dependency graph to `run`; that is the workflow-engine road, and this template deliberately stops short of it.

**Task naming conventions:**
- Fetch tasks are named `fetch-{name}` (e.g. `fetch-cneuromod`), one per data asset; the umbrella `fetch` calls them all and routes a `--{name}-source` flag to each.
- Analysis tasks are named `run-{name}` (e.g. `run-preprocessing`, `run-model`).
- Cleaning tasks mirror them: `clean-{name}` removes only the outputs of the corresponding step. Granular clean tasks are what make a selective re-run possible, so every run step needs one.
- The top-level `clean` task calls all `clean-{name}` tasks for **analysis** steps in its body — it only ever touches `output_data/`. Source assets have their own mirrored `clean-{name}` tasks (e.g. `clean-cneuromod`) plus an umbrella `clean-source`, kept separate from `clean` since removing a source asset is a deliberate act (e.g. before re-pointing a stale symlink with `fetch-{name} --source`), not something `run --force` should ever do implicitly.
- The top-level `run` task calls all steps in its body, in order.
- `verify` checks the project against its own documentation; see **Verification**.

**Task parameters:** `run-{name}` tasks should expose chunk or subset parameters (e.g. a subject ID, a chunk index) so that individual pieces can be rerun in isolation. They should also support a `smoke` flag for a fast minimal run useful for testing the pipeline end-to-end without running the full analysis.

## Data

### Where data lives

`source_data/` holds inputs and nothing else; `output_data/` holds what the
pipeline computed. Neither is a scratch directory — a file that is neither a
declared input nor a produced output does not belong in either.

Both folders are **gitignored by default**, and that default is the right one:
data has its own distribution channel (a URL, a datalad dataset, a shared
filesystem), and git is bad at large binaries in a way that cannot be undone —
a big file committed once stays in the history forever. Track an output only
when it is small, diffable, and genuinely useful to read in a pull request: a
metrics table, yes; a NIfTI volume or a multi-megabyte figure, no. When a
project does start tracking outputs, keep a **guard line** in the folder's
`.gitignore` for the file types that must never be committed there, even if
nothing currently produces them:

```gitignore
# Guard: no step writes NIfTI here, but keep this so a stray volume can never
# be committed by accident.
*.nii.gz
```

`invoke verify` enforces the same idea mechanically — it fails on a tracked
file over ~10 MB or of a known-binary type — but a guard line documents the
intent at the place someone would otherwise break it.

### Datalad datasets, and plain assets

`--source` symlinks or copies a plain file or folder and does **not** run
`datalad get`. Symlinking a datalad dataset exposes only content that is
already present — un-fetched files are broken symlinks. So for a real datalad
dataset use `airoh.datalad` instead of `fetch_data`, configured under
`datasets:` in `invoke.yaml` (either `{name: output_dir}` or `{name: {output_dir,
url, source}}`):

- `install_dataset(c, name, source=None)` — make the checkout available:
  symlink an existing checkout at `source` (dataset tree only, does not
  `datalad get`), or `datalad clone` from `url`. No-op if `output_dir` already
  exists.
- `get_data(c, name, path=None, recursive=False, strict=False)` — retrieve
  content (the whole dataset, or just `path`). Tolerant of partial failures by
  default; `--strict` raises instead (use in the smoke test).
- `update_dataset(c, name, strict=False)` — advance an installed dataset's pin
  via `datalad update --merge`, without pulling content.
- For a plain git submodule (not datalad-backed), use
  `airoh.acquisition.ensure_submodule` instead.

A project with its own analysis-specific prefetch step (e.g. "get every file
matching this glob that a `run-*` step reads") composes it from
`airoh.datalad.prefetch_pattern` plus `load_known_failures`/
`save_known_failures` rather than reimplementing the glob/skip/get/reclassify
loop — see the `airoh` API reference for the full signatures.

Three things bite projects working with real datalad superdatasets:

- **Subdatasets nest.** A derivative folder is often a subdataset inside
  another subdataset, and plain `git submodule update --init` cannot reach one:
  it only sees the top level. `airoh.datalad.install_subdataset` (`datalad get
  -n <path>` under the hood) installs the intermediate dataset and the nested
  one in a single call, without pulling content, and without touching large
  sibling subdatasets.
- **Retrieval is partial and must be tolerant.** Content on credentialed
  remotes fails per-file for anyone without access. A fetch that aborts on the
  first inaccessible file is useless to collaborators with partial access:
  warn, skip, and carry on with whatever is reachable — every `airoh.datalad`
  retrieval function does this by default. Fail loudly only in the smoke test
  (`strict=True`), where an empty result means the plumbing is broken.
- **The annex version matters.** A repository in annex v10 format is simply
  refused by an older `git-annex`, and the failure looks like "no content
  anywhere" rather than an error. Pin it as a declared project dependency (the
  `git-annex` PyPI package bundles a recent binary) instead of writing a README
  note nobody reads.

**Gathering assets is a separate job from reproducing results.** `fetch`
retrieves; `run` reads what is already on disk and never pulls. That split is
what makes `run` fast, offline-capable, and honest about what it depends on. A
`run` that quietly re-fetches on demand is slow in a way nobody can diagnose,
and hides the fact that a result was produced from data that arrived halfway
through. If a step finds its input missing, it should say so and point at
`invoke fetch` — not fix it silently.

### Sensitive and restricted data

Never commit identifiable data, credentials, or anything under a data-use
agreement — not to this repository, not "temporarily". Git history is not
erasable in practice once pushed.

- Keep the gitignore-by-default posture for `source_data/`, and add a guard
  line for the formats that would carry identifiable content.
- Restricted content usually lives behind a credentialed remote. Retrieval will
  fail for some people by design; that is not a bug to work around.
- **Document the access requirements in `source_data/CONTENT.md`**: who can get
  this data, how, and what a person without access will see. A collaborator
  whose `fetch` came back empty otherwise cannot tell whether the pipeline is
  broken or they simply lack permission — and will file the wrong bug.
- Derived outputs inherit the sensitivity of their inputs. An aggregate table
  is usually fine to track; a per-participant one usually is not.

### Recording asset versions

`fetch` writes `source_data/MANIFEST.json` and `run` writes
`output_data/PROVENANCE.json` (see `airoh.provenance`). Between them they record
what each input actually resolved to — including the commit of a symlinked
external checkout — and what produced the current outputs: the project's own
commit and dirty flag, the environment, the manifest consumed, and a checksum
per output file. Both are small and git-tracked.

`PROVENANCE.json` changes on every run. That is the record working, not churn to
suppress; do not try to make it stable.

**These records attest, they do not retrieve.** They can tell you that a result
came from commit `abc123` of an input dataset with an uncommitted working tree —
which is exactly the question "why do my numbers differ from the paper's" needs
answered — but they cannot bring that state back. Retrieval is datalad's job,
and when this repository is aggregated as a submodule into a larger paper
project, datalad is what pins it. The records are what you get when datalad is
not in play, which is most of the time during day-to-day analysis.

## Verification

`invoke verify` checks that the code, config, data and documentation still agree.
It runs a flat list of independent checks — task list versus README, dependency
files against each other, paths named in the docs, each data folder against its
`CONTENT.md`, config keys, tracked file sizes, provenance freshness, the linter —
and exits non-zero if any of them fails. Configure it under `verify:` in
`invoke.yaml`.

**Run it before committing.** Documentation drift is invisible: nothing breaks
when the README lists a task that no longer exists, or a docstring describes
behaviour that was removed two commits ago, so it accumulates until a reader is
actively misled. These checks are the mechanical floor under the instruction to
keep CLAUDE.md and README.md current.

`verify` is deliberately **not** part of `run`. Reproducing results must not
depend on documentation hygiene, and a pipeline that refuses to compute because
a path in the README moved is a pipeline people route around.

The checks are mechanical, so they cannot evaluate a claim like "this step never
pulls data" or "the default threshold is 30". The `/verify` skill covers that
second layer: it runs these checks, then reads the prose against the code. Use
it after any change that alters what a step does, as opposed to what it is
called.

## Code style

**Module and function size:** Each module in `analysis/` covers a single concern; if a file grows past ~200 lines, consider splitting it. Each function should do one thing — aim for under ~30 lines; longer is a signal to extract a helper.

**Naming:** Prefer self-explanatory names over brevity: `n_subjects` not `n`, `output_path` not `p`, `group_means` not `gm`. Avoid abbreviations unless universally known in the domain (`df` for a DataFrame is fine).

**Linting:** The project linter and its configuration are chosen during `init` and stored in `pyproject.toml` or `ruff.toml`, depending on the package manager chosen at init (see **Setup** — only the `uv` path keeps `pyproject.toml`). Run it before committing. Never disable a lint rule without a comment explaining why.

**Testing:** Two baseline checks, and they cover different failures. `invoke run-smoke` is the behavioural one: does the pipeline run end to end and produce something. `invoke verify` is the structural one: do the code, config, data and docs still describe the same project. Run both before committing; neither substitutes for the other. Add unit tests in a tests directory, using the project's chosen test framework, when a function contains non-trivial logic, has edge cases the smoke test won't catch, or is shared across multiple steps. Unit tests are optional for simple glue/orchestration code but encouraged for any pure transformation or computation logic in `analysis/`. The test framework and directory are configured during `init`.

**The fixture is not an output:** it ships with cndash; `run-smoke` is not part of `run`.

**Adding a new analysis step:** generic steps go in cndash (a `run-{name}` and a `clean-{name}` task, called from the bodies of `run` and `clean`); a mario-only input goes in the adapter as an optional member that cndash reads.

**Evolving CLAUDE.md:** Run `invoke verify` after any structural change — it catches the mechanical half of this instruction (renamed tasks, moved paths, undocumented outputs) that is otherwise left to memory. Keep this file current as the project grows. It should always reflect the actual scope of the project — what it does, what data it uses, and what analysis steps it contains. When adding or removing a task, rename a folder, or change the pipeline structure, update CLAUDE.md in the same commit. Stale guidance here misleads future AI sessions and collaborators alike.

**Keeping README.md current:** README.md is the user-facing documentation for this project. Any structural or workflow change — new tasks, renamed folders, updated commands, new dependencies — must be reflected there in the same commit. The task list in README.md should match `invoke --list` exactly; if a task is added or removed, update README.md accordingly. For data folder contents, point to `source_data/CONTENT.md` and `output_data/CONTENT.md` rather than duplicating their content inline.
