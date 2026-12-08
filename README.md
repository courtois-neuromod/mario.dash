# mario.dash

Builds the data bundle behind a dashboard that plays CNeuroMod *mario* sessions: participants
playing *Super Mario Bros.* in the scanner, with the gameplay video, the game events (kills,
hits, deaths, coins, power-ups, levels) and their descriptions as captions, the button presses,
parcellated BOLD and physiology on one clock. Built with
[`airoh`](https://pypi.org/project/airoh/) on the [`invoke`](https://www.pyinvoke.org/) task
runner. All inputs are registered-access CNeuroMod data.

The pipeline, the bundle format, the demo cutter and the player are the pinned
[`cndash`](../cneuromod.dash.code) package (repository `cneuromod.dash.code`), shared with the
other CNeuroMod dataset dashboards. This repository holds what is specific to *mario*: the
adapter `analysis/dataset.py` (one segment per run, its video assembled from the replays of its
game repetitions, the event and button tracks from the annotated events), the captions
`analysis/captions.py` (the sidecar sentence of each narrated event, one at a time),
`invoke.yaml` and the player overrides in `player/config.json` (captions as subtitles and
ticker, button lane, level chip, KILL / HIT / DEATH / COIN / POWER-UP / CLEAR badges).

## Setup

```bash
uv sync
```

## Bundle format

Specified in cndash's `FORMAT.md` (format `0.8.0`); what the mario pipeline puts in a bundle is
in [`output_data/CONTENT.md`](output_data/CONTENT.md). The synthetic fixture bundle ships with
cndash (`invoke serve --fixture`).

## Tasks

| Task                | Description                                                                         |
| ------------------- | ----------------------------------------------------------------------------------- |
| `fetch`             | Retrieves the sources for a selection (`--subject --group --segment`): runs, h5, physio, then the annotated events and replays of the selected runs; writes `runs.tsv`, `availability.tsv` and `MANIFEST.json` |
| `fetch-cneuromod`   | Symlinks the local cneuromod.all superdataset (`--source PATH`), no content         |
| `fetch-runs`        | Installs `mario/bids` (no content) and writes `source_data/runs.tsv`                |
| `fetch-timeseries`  | Installs `mario/timeseries`, gets h5 / dseg / mask of the selected subjects, fills `h5_trs` in `runs.tsv` |
| `fetch-physprep`    | Installs `mario/physprep`, gets the physio files of the selected runs only          |
| `fetch-stimuli`     | Does nothing for mario: the replays are fetched by `fetch` (the adapter's `extra_fetch`) |
| `fetch-template`    | Downloads the 1 mm MNI152NLin2009cAsym T1 (TemplateFlow) into `source_data/nilearn/` |
| `fetch-parcel-labels` | Writes `source_data/cneuromod2026_parcels.tsv` (names and networks of the 1134 parcels) |
| `run`               | Builds the bundle for a selection (`--subject --group --segment`, or `--smoke`): every `run-*` step below in order; `--force` cleans the selection first |
| `run-atlas`         | `atlas/<subject>/`: label sprite, background sprite, `parcels.json`                 |
| `run-brain`         | `<subject>/<run>/brain.bin`: z-scored parcel timeseries                             |
| `run-physio`        | `<subject>/<run>/physio.bin`: PPG, ECG, RSP, EDA at 50 Hz, QC and peak events       |
| `run-video`         | `stim/<segment>/video.mp4`: the run's replays assembled on the run clock (240x224, 60 fps, silent, black between repetitions) |
| `run-events`        | `stim/<segment>/events.json`: levels, captions, kills, damage, deaths, coins, power-ups, cleared and the six buttons; no `gaze_model` or `audio_envelope` (silent video) |
| `run-alignment`     | Skips every mario run (no transcript)                                               |
| `run-index`         | Rewrites `index.json` from the bundle on disk and validates the bundle              |
| `run-player`        | Builds the static player into `output_data/player/` (skipped if already built)      |
| `serve`             | Rebuilds the player and serves it with the bundle at `/bundle/` (`--fixture`, `--demo`, `--port`) |
| `run-demo`          | Builds the public demo bundle (`output_data/demo/`) from the full bundle: sharp, silent, time-compressed clips, one per level; `--strict` exits 1 if a clip was skipped. Not part of `run` |
| `clean-demo`        | Removes the demo bundle. Not part of `clean`                                        |
| `run-demo-player`   | Builds the standalone demo player (`output_data/demo_player/`) for cneuromod.dash. Not part of `run` |
| `clean-demo-player` | Removes the demo player.      Not part of `clean`                               |
| `run-fixture`       | Regenerates the synthetic fixture bundle (cndash's); `--video` re-encodes the mp4  |
| `validate-bundle`   | Validates a bundle (`--bundle PATH`); exits non-zero on problems                    |
| `run-smoke`         | Rebuilds and validates the fixture, cuts a tiny demo from it, builds the player; if the local h5 for the smoke run exists, also fetches it, checks `runs.tsv`, h5 and physio, then builds it into a temporary bundle and validates that |
| `verify`            | Checks that code, config, data and docs still agree                                 |
| `propose-clips`     | Lists the windows of the selected runs (`--subject --group`, `--top`) with the most kills, power-ups, hits, deaths and clears: candidate demo clips |
| `clean`             | Removes computed outputs (the selection's, or all without flags), never the fixture or the demo |
| `clean-player`      | Removes the built player                                                            |
| `clean-atlas`, `clean-brain`, `clean-physio`, `clean-video`, `clean-events`, `clean-alignment`, `clean-index` | Remove one step's outputs, with the same selection flags |
| `clean-cneuromod`   | Removes the `source_data/cneuromod.all` symlink (never its target)                  |
| `clean-source`      | Removes the cneuromod.all symlink, the nilearn assets and the derived `runs.tsv` / `availability.tsv` |

Use `invoke --list` for descriptions. `uv run pytest` runs the tests, `uv run ruff check .` lints.

| Folder / File  | Description |
| -------------- | ----------- |
| `analysis/`    | `dataset.py`: the mario adapter of cndash; `captions.py`: the captions track; `clips.py`: the demo clip proposals |
| `player/`      | `config.json`: the mario overrides of cndash's player (title, Nintendo notice, tracks, captions, button lane, video badges, default parcel 174) |
| `tests/`       | pytest suite of the adapter, the captions, the clip proposals, the demo player and the task list |
| `source_data/` | Inputs — see [`source_data/CONTENT.md`](source_data/CONTENT.md) |
| `output_data/` | Outputs and the format spec — see [`output_data/CONTENT.md`](output_data/CONTENT.md) |
| `invoke.yaml`  | Config: paths, source datasets, the `dataset:` block (adapter, tracks, captions, smoke run), bundle, demo, player, provenance records |
