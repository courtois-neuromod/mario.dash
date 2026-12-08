"""The mario adapter of cndash (contract: `cndash/dataset.py` in cneuromod.dash.code).

Every BOLD run is `task-mario`: the subject plays *Super Mario Bros.* (NES) for ~11 min and the
"stimulus" is their own gameplay. No video is shared between runs, so each run is its own
segment, `sub01-ses001-run01` (`segment_of`), in the group of its session (`ses-001`). The BOLD
sidecar of a run is its `_part-mag_bold.json` (the phase reconstruction is not used).

The run's video is assembled (`stimulus_parts`) from the replays of its repetitions,
`bids/sub-XX/ses-YYY/gamelogs/*_level-wXlY_rep-NNN_recording.mp4` (240x224, 60 Hz), each placed
at the onset of its `Repetition` row of the run's `func/*_desc-annotated_events.tsv` and
stretched to that row's duration; a repetition without a replay stays black.

Event tracks come from the same annotated events (onsets in seconds from the run start):
`levels` (one interval per repetition, "World 1-1"), `captions` (the sentence of each narrated
event, from `trial_type.Levels` of `bids/task-mario_events.json`, queued so that they never
overlap: see `analysis/captions.py`), game events as point tracks (`kills`, `damage`, `deaths`,
`coins`, `powerups`, `cleared`) and the controller as interval tracks (`left right up down jump
run`, one per button, from `Action/*`).
"""

import json
import re
from pathlib import Path

import pandas as pd

from analysis.captions import caption_events, captions_config

TASK = "mario"
SEGMENT = re.compile(r"^sub(?P<sub>\d+)-ses(?P<ses>\d+)-run(?P<run>\d+)$")
LEVEL = re.compile(r"_level-w(?P<world>\d+)l(?P<level>\d+)_")
GROUP_LABEL = "Session"
REPETITION = "Repetition"
SIDECAR = "task-mario_events.json"

# Bundle track id -> (label, trial_type pattern of the annotated events; a trailing `/` matches
# a whole family, e.g. every `EnemyDefeated/<how>/<enemy>`).
POINT_TRACKS = {
    "kills": ("Kills", "EnemyDefeated/"),
    "damage": ("Damage", "PlayerDamaged"),
    "deaths": ("Deaths", "PlayerDied/"),
    "coins": ("Coins", "ItemCollected/Coin"),
    "powerups": ("Power-ups", "ItemCollected/Powerup"),
    "cleared": ("Level cleared", "LevelCompleted"),
}
BUTTON_TRACKS = {
    "left": ("Left", "Action/Left"),
    "right": ("Right", "Action/Right"),
    "up": ("Up", "Action/Up"),
    "down": ("Down", "Action/Down"),
    "jump": ("Jump", "Action/Jump"),
    "run": ("Run", "Action/Run"),
}


def matches(trial_types: pd.Series, pattern: str) -> pd.Series:
    """Rows of a trial_type `pattern`: a family when it ends with `/`, else the exact type."""
    if pattern.endswith("/"):
        return trial_types.str.startswith(pattern)
    return trial_types == pattern


def parse_task(task):
    """`mario` (a run of the dashboard) or a segment id -> (group, label); else None.

    `sub01-ses001-run01` -> (`ses-001`, "sub-01, run 1").
    """
    if task == TASK:
        return TASK, "Mario"
    match = SEGMENT.match(task)
    if match is None:
        return None
    return f"ses-{match['ses']}", f"sub-{match['sub']}, run {int(match['run'])}"


def segment_of(subject, session, task, bids_run) -> str:
    """`sub-01`, `ses-001`, run `01` -> `sub01-ses001-run01`."""
    return f"{subject.replace('-', '')}-{session.replace('-', '')}-run{bids_run}"


def group_label(group: str) -> str:
    return f"Session {int(group.removeprefix('ses-'))}"


def normalise_group(value: str) -> str:
    """`--group 1` or `ses-001` -> `ses-001`."""
    return f"ses-{int(value.removeprefix('ses-')):03d}"


def _entities(segment):
    match = SEGMENT.match(segment)
    if match is None:
        raise ValueError(f"not a mario segment: {segment!r}")
    return f"sub-{match['sub']}", f"ses-{match['ses']}", match["run"]


def run_stem(segment) -> str:
    subject, session, run = _entities(segment)
    return f"{subject}_{session}_task-{TASK}_run-{run}"


def _func_dir(root, segment) -> Path:
    subject, session, _ = _entities(segment)
    return Path(root) / "bids" / subject / session / "func"


def annotated_events_path(root, segment) -> Path:
    return _func_dir(root, segment) / f"{run_stem(segment)}_desc-annotated_events.tsv"


def bold_sidecar_path(root, segment) -> Path:
    return _func_dir(root, segment) / f"{run_stem(segment)}_part-mag_bold.json"


def read_events(root, segment) -> pd.DataFrame:
    """The run's annotated events (raises FileNotFoundError when not retrieved)."""
    return pd.read_csv(annotated_events_path(root, segment), sep="\t",
                       dtype={"trial_type": str, "stim_file": str})


def sentences(root) -> dict:
    """trial_type -> its sentence, from `trial_type.Levels` of the events sidecar."""
    sidecar = json.loads((Path(root) / "bids" / SIDECAR).read_text())
    return sidecar["trial_type"]["Levels"]


def recording_path(root, stim_file: str) -> Path:
    """`sub-01/ses-001/gamelogs/..._rep-000.bk2` -> `<root>/bids/.../..._rep-000_recording.mp4`."""
    return Path(root) / "bids" / (stim_file.removesuffix(".bk2") + "_recording.mp4")


def has_replay(stim_file) -> bool:
    """True for a `.bk2` stim_file (not empty, `n/a` or a missing-file marker)."""
    return isinstance(stim_file, str) and stim_file.strip().endswith(".bk2")


def repetitions(events: pd.DataFrame) -> pd.DataFrame:
    """The `Repetition` rows (one per replay), by onset."""
    return events[events["trial_type"] == REPETITION].sort_values("onset")


def level_label(stim_file) -> str:
    """`..._level-w1l2_rep-000.bk2` -> "World 1-2" ("Unknown level" without a level)."""
    match = LEVEL.search(stim_file) if isinstance(stim_file, str) else None
    return f"World {match['world']}-{match['level']}" if match else "Unknown level"


def run_duration_s(root, segment) -> float:
    """Volumes x TR of the run's BOLD sidecar (plain git)."""
    from cndash.sources.cneuromod import read_sidecar

    volumes, tr = read_sidecar(bold_sidecar_path(root, segment))
    return volumes * tr


def stimulus_parts(root, segment):
    """(run duration, [(recording, onset_s, duration_s)]) of the run's replayed repetitions."""
    parts = [(recording_path(root, row.stim_file), float(row.onset), float(row.duration))
             for row in repetitions(read_events(root, segment)).itertuples()
             if has_replay(row.stim_file)]
    return run_duration_s(root, segment), parts


def _points(events, pattern, label):
    rows = events[matches(events["trial_type"], pattern)].sort_values("onset")
    return [{"onset_s": float(onset), "duration_s": 0.0, "label": label}
            for onset in rows["onset"]]


def _intervals(events, pattern, label):
    rows = events[matches(events["trial_type"], pattern)].sort_values("onset")
    return [{"onset_s": float(row.onset), "duration_s": float(row.duration), "label": label}
            for row in rows.itertuples()]


def _levels(events):
    return [{"onset_s": float(row.onset), "duration_s": float(row.duration),
             "label": level_label(row.stim_file)} for row in repetitions(events).itertuples()]


def _track(track, events, root, captions):
    if track == "levels":
        return {"label": "Level", "kind": "interval", "events": _levels(events)}
    if track == "captions":
        return {"label": "Captions", "kind": "interval",
                "events": caption_events(events, sentences(root), captions or captions_config())}
    if track in POINT_TRACKS:
        label, pattern = POINT_TRACKS[track]
        return {"label": label, "kind": "point", "events": _points(events, pattern, label)}
    if track in BUTTON_TRACKS:
        label, pattern = BUTTON_TRACKS[track]
        return {"label": label, "kind": "interval", "events": _intervals(events, pattern, label)}
    return None


def event_tracks(roots, segment, tracks, captions=None) -> dict:
    """`{track: {label, kind, events}}` for the requested tracks (none without the events file).

    `captions` is the caption configuration (default: `dataset.captions` of invoke.yaml).
    """
    root = roots["dataset"]
    if not annotated_events_path(root, segment).is_file():
        return {}
    events = read_events(root, segment)
    found = {track: _track(track, events, root, captions) for track in tracks}
    return {track: spec for track, spec in found.items() if spec is not None}


def annotations_status(roots, segment) -> str:
    """`yes` when the run's annotated events are retrieved, else `no`."""
    return "yes" if annotated_events_path(roots["dataset"], segment).is_file() else "no"


def extra_fetch(c, subject=None, group=None, segment=None):
    """`datalad get` the annotated events, then the replays, of the selected runs."""
    from airoh.datalad import load_known_failures, save_known_failures
    from cndash.tasks import common
    from cndash.tasks.fetch import get_paths, print_counts

    root, name = common.dataset_root(c), common.dataset_name(c)
    segments = sorted({run.segment for run in common.selected_runs(c, subject, group, segment)})
    failures = load_known_failures(common.source_dir(c))
    rel = lambda path: str(Path(name) / Path(path).relative_to(root))  # noqa: E731
    counts = get_paths(c, [rel(annotated_events_path(root, s)) for s in segments], failures)
    print_counts("annotated events", counts)
    recordings = []
    for seg in segments:
        if annotated_events_path(root, seg).is_file():
            recordings += [rel(path) for path, _, _ in stimulus_parts(root, seg)[1]]
    counts = get_paths(c, recordings, failures)
    print_counts("replays", counts)
    save_known_failures(common.source_dir(c), failures)
