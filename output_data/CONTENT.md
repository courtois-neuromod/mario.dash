# Output Data

Computed outputs of the pipeline. They follow the **bundle format** of the pinned `cndash`
package (version `0.8.0`, see the last section).

## Contents of this folder

- `bundle/` — the full bundle built by `invoke run` for the fetched selection. Ignored by git.
  What the mario pipeline puts in it (all within the format below):
  - `atlas/sub-XX/`: one atlas per subject, from that subject's cneuromod2026 `dseg` (1134
    parcels), with the volume sprites and the fsaverage surface montage (`bundle.surface`).
  - `stim/<segment>/`: one segment per BOLD run (`sub01-ses001-run01`). `video.mp4` is the run's
    replays assembled on the run clock (240x224, 60 fps, CRF 26, one keyframe per second,
    silent): each replay stretched to its `Repetition` interval, black between repetitions
    and to the end of the run. `events.json`: `levels` (interval, "World 1-1"), `captions`
    (interval, one sidecar sentence at a time, `analysis/captions.py`), `kills`, `damage`,
    `deaths`, `coins`, `powerups`, `cleared` (points) and `left`, `right`, `up`, `down`,
    `jump`, `run` (intervals, one per button), from the run's annotated events. No `gaze_model.*` or
    `audio_envelope.*`.
  - `sub-XX/<run>/`: `brain.bin` (parcel timeseries z-scored per parcel within the run, `dt_s` =
    `RepetitionTime`), `physio.bin` (PPG, ECG, RSP, EDA from physprep at 50 Hz, absent for runs
    without physprep), `meta.json`. `<run>` is the segment.
- `alignment.tsv` — not written for mario (no transcript: `run-alignment` skips every run).
- `demo/` — the public demo bundle written by `invoke run-demo`, cut from the full `bundle/`
  (never from the sources). Parameters come from the `demo:` block of `invoke.yaml`: four clips
  of sub-01, one per level (`sub01-ses001-run01` World 1-1, `sub01-ses001-run02` World 1-2,
  `sub01-ses003-run02` World 4-1, `sub01-ses003-run05` World 5-1, each a window dense in
  events), `clip_s` real seconds each, `time_scale`, the video size (sharp: `blur_sigma: 0`), the
  event tracks kept and a label per clip. Each clip is a silent, time-compressed `video.mp4`;
  the brain and physio lanes are cut to the same window and relabelled to the same clock. The
  `source` of each `meta.json` holds dataset commits and the clip window only, no file path. It
  is public and tracked by git (cneuromod.dash serves it); `run-demo` checks it against the
  limits of the `demo:` block before finishing. `run` and `clean` never touch it.
- `player/` — the built front end: cndash's player plus `brainsprite.js` and a generated
  `config.json` (cndash's defaults, then `player/config.json` of this repository, bundle URL,
  brainsprite version). Ignored by git. `invoke serve` rebuilds it every time; `run-player`
  skips when it exists, so after editing `player/config.json` use `clean-player` (or `serve`).
- `demo_player/` — the standalone demo player, written by `invoke run-demo-player`: the same
  build with the `demo.player` overrides of `invoke.yaml` on top, `bundle: "bundle/"`. Tracked,
  and rebuilt byte for byte from the pinned cndash and `player/config.json` (a test checks it).
  It expects the bundle at `bundle/` next to its `index.html`: cneuromod.dash copies
  `demo_player/` to `site/<id>/` and `demo/` to `site/<id>/bundle/`. `run` and `clean` never
  touch it.
- `PROVENANCE.json` — what produced the outputs: project commit, environment, input manifest
  and output checksums. Written by `invoke run`; changes on every run, by design.

The synthetic fixture bundle ships with cndash (`invoke serve --fixture`); it is a test asset,
not an output.

## Bundle format

The bundle format (`0.8.0`) is specified in `FORMAT.md` of the pinned `cndash` package
(`src/cndash/FORMAT.md` in cneuromod.dash.code); `cndash/bundle/format.py` is the only code that
writes or reads bundle binaries. For mario, `group_label` is `Session`, groups are sessions
(`ses-001`, labelled "Session 1") and segment labels read "sub-01, run 1"
(`analysis/dataset.py`); a demo clip's `label` replaces its segment label.
