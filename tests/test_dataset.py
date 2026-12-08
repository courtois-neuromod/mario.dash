"""The mario adapter: segments per run, the assembled stimulus, event tracks, captions, clips."""

import json
from pathlib import Path

import pandas as pd
import pytest
from cndash.bundle.paths import run_ids
from cndash.dataset import load_adapter, stimulus_present
from cndash.sources.cneuromod import bids_stem, h5_run_key, physio_paths
from cndash.sources.selection import discover_runs, parse_selection, select_runs

from analysis import captions, clips, dataset

ROOT = Path(__file__).resolve().parents[1]
REAL_ROOT = ROOT / "source_data" / "cneuromod.all" / "mario"
SEGMENT = "sub01-ses001-run01"
HEADER = "trial_type\tonset\tduration\tonset_in_video\tframe_start\tframe_stop\tbutton\tstim_file\n"
BK2 = "sub-01/ses-001/gamelogs/sub-01_ses-001_task-mario_level-{}_rep-00{}.bk2"
ROWS = [
    ("Repetition", 0.013, 100.0, BK2.format("w1l1", 0)),
    ("Screen/LevelIntro", 0.013, 2.0, "n/a"),
    ("PlayerState/Small", 2.013, 40.0, "n/a"),
    ("Action/Right", 3.0, 2.5, "n/a"),
    ("Action/Jump", 4.0, 0.2, "n/a"),
    ("EnemyOnScreen/Goomba", 5.0, 1.5, "n/a"),
    ("EnemyOnScreen/Goomba", 5.2, 1.5, "n/a"),
    ("EnemyDefeated/Stomp/Goomba", 6.0, 0.0, "n/a"),
    ("ItemCollected/Coin", 6.5, 0.0, "n/a"),
    ("PlayerDamaged", 30.0, 0.0, "n/a"),
    ("PlayerDied/Fall", 50.0, 0.0, "n/a"),
    ("PlayerState/Small", 55.0, 40.0, "n/a"),
    ("LevelCompleted", 90.0, 0.0, "n/a"),
    ("Repetition", 106.0, 80.0, BK2.format("w1l1", 1)),
    ("Repetition", 192.0, 50.0, "Missing file"),
]
SENTENCES = {
    "Screen/LevelIntro": "The level number appears.",
    "PlayerState/Small": "The player is small.",
    "EnemyOnScreen/Goomba": "A Goomba is visible.",
    "EnemyDefeated/Stomp/Goomba": "A Goomba is stomped.",
    "ItemCollected/Coin": "A coin.",
    "PlayerDamaged": "The player is hit.",
    "PlayerDied/Fall": "The player falls.",
    "LevelCompleted": "The level is completed.",
}
CAPTIONS = {"display_s": 2.0, "max_delay_s": 1.0, "min_s": 0.5, "repeat_s": 10.0,
            "repeat_families": ["EnemyOnScreen/"], "changes_only": ["PlayerState/"],
            "narrated": {"PlayerDied/": 3, "PlayerDamaged": 3, "LevelCompleted": 3,
                         "EnemyDefeated/": 2, "Screen/LevelIntro": 2, "PlayerState/": 2,
                         "EnemyOnScreen/": 1}}


def _bids(root, volumes=200, tr=1.5):
    func = Path(root) / "bids" / "sub-01" / "ses-001" / "func"
    func.mkdir(parents=True)
    stem = "sub-01_ses-001_task-mario_run-01"
    for part in ("mag", "phase"):
        (func / f"{stem}_part-{part}_bold.json").write_text(
            json.dumps({"RepetitionTime": tr, "dcmmeta_shape": [2, 2, 2, volumes]}))
    lines = [f"{t}\t{on}\t{du}\t0\t0\t0\tn/a\t{st}\n" for t, on, du, st in ROWS]
    (func / f"{stem}_desc-annotated_events.tsv").write_text(HEADER + "".join(lines))
    levels = {"Levels": SENTENCES}
    (Path(root) / "bids" / "task-mario_events.json").write_text(json.dumps({"trial_type": levels}))
    return Path(root)


def _events(rows):
    return pd.DataFrame(rows, columns=["trial_type", "onset"])


def test_parse_task_and_segments():
    assert dataset.parse_task("mario") == ("mario", "Mario")
    assert dataset.parse_task(SEGMENT) == ("ses-001", "sub-01, run 1")
    assert dataset.parse_task("s01e02a") is None
    assert dataset.segment_of("sub-01", "ses-001", "mario", "01") == SEGMENT
    assert dataset.group_label("ses-003") == "Session 3"
    assert dataset.normalise_group("3") == "ses-003"
    assert dataset.level_label(BK2.format("w4l1", 0)) == "World 4-1"
    assert dataset.level_label("Missing file") == "Unknown level"
    assert load_adapter("analysis.dataset", ROOT) is dataset


def test_runs_keep_the_task_for_their_file_names(tmp_path):
    root = _bids(tmp_path)
    runs = discover_runs(root, dataset)
    assert [(r.segment, r.group, r.task) for r in runs] == [(SEGMENT, "ses-001", "mario")]
    run = runs[0]
    assert run.bold_json.name == "sub-01_ses-001_task-mario_run-01_part-mag_bold.json"
    assert run_ids(runs)[run] == SEGMENT
    assert bids_stem(run) == "sub-01_ses-001_task-mario_run-01"
    assert h5_run_key(run) == "ses-001/ses-001_task-mario_run-1_timeseries"
    assert physio_paths(root, run)["physio"].name == (
        "sub-01_ses-001_task-mario_run-01_desc-preproc_physio.tsv.gz")
    assert select_runs(runs, parse_selection(dataset, group="1")) == runs


def test_stimulus_parts_place_the_replays(tmp_path):
    root = _bids(tmp_path)
    duration, parts = dataset.stimulus_parts(root, SEGMENT)
    assert duration == 300.0
    gamelogs = root / "bids" / "sub-01" / "ses-001" / "gamelogs"
    assert parts == [
        (gamelogs / "sub-01_ses-001_task-mario_level-w1l1_rep-000_recording.mp4", 0.013, 100.0),
        (gamelogs / "sub-01_ses-001_task-mario_level-w1l1_rep-001_recording.mp4", 106.0, 80.0)]
    assert not stimulus_present(dataset, root, SEGMENT)
    for path, _, _ in parts:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    assert stimulus_present(dataset, root, SEGMENT)


def test_event_tracks(tmp_path):
    roots = {"dataset": _bids(tmp_path)}
    tracks = dataset.event_tracks(roots, SEGMENT, ("levels", "captions", "kills", "coins",
                                                  "deaths", "right", "unknown"), CAPTIONS)
    assert set(tracks) == {"levels", "captions", "kills", "coins", "deaths", "right"}
    assert [e["label"] for e in tracks["levels"]["events"]] == [
        "World 1-1", "World 1-1", "Unknown level"]
    assert tracks["kills"] == {"label": "Kills", "kind": "point", "events": [
        {"onset_s": 6.0, "duration_s": 0.0, "label": "Kills"}]}
    assert [e["onset_s"] for e in tracks["deaths"]["events"]] == [50.0]
    assert len(tracks["coins"]["events"]) == 1
    assert tracks["right"]["events"] == [{"onset_s": 3.0, "duration_s": 2.5, "label": "Right"}]
    assert tracks["captions"]["kind"] == "interval"
    assert dataset.annotations_status(roots, SEGMENT) == "yes"
    assert dataset.event_tracks({"dataset": tmp_path / "none"}, SEGMENT, ("levels",)) == {}


def test_captions_queue_cut_and_never_overlap(tmp_path):
    roots = {"dataset": _bids(tmp_path)}
    events = dataset.event_tracks(roots, SEGMENT, ("captions",), CAPTIONS)["captions"]["events"]
    assert [(e["onset_s"], e["duration_s"], e["label"]) for e in events] == [
        (0.013, 2.0, "The level number appears."),
        (2.013, 2.0, "The player is small."),
        (5.0, 1.0, "A Goomba is visible."),  # cut by the stomp; the second Goomba is a repeat
        (6.0, 2.0, "A Goomba is stomped."),  # the coin is not narrated
        (30.0, 2.0, "The player is hit."),
        (50.0, 2.0, "The player falls."),  # "small" again at 55 s is not a change
        (90.0, 2.0, "The level is completed.")]
    for before, after in zip(events, events[1:]):
        assert before["onset_s"] + before["duration_s"] <= after["onset_s"]


def test_captions_delay_drop_and_short_cuts():
    sentences = {"A": "a", "B": "b", "C": "c"}
    config = {**CAPTIONS, "narrated": {"A": 1, "B": 1, "C": 2}, "repeat_families": [],
              "changes_only": []}
    # B waits 0.5 s for A; a second B 0.5 s later would wait 2 s: dropped.
    out = captions.caption_events(_events([("A", 0.0), ("B", 1.5), ("B", 2.0)]), sentences, config)
    assert [(e["onset_s"], e["label"]) for e in out] == [(0.0, "a"), (2.0, "b")]
    # C cuts A at 0.3 s (shorter than min_s: A is dropped) and the delayed B before it.
    out = captions.caption_events(_events([("A", 0.0), ("C", 0.3)]), sentences, config)
    assert [(e["onset_s"], e["label"]) for e in out] == [(0.3, "c")]
    assert captions.priority_of("EnemyDefeated/Stomp/Goomba", {"EnemyDefeated/": 2}) == 2
    assert captions.priority_of("EnemyDefeatedX", {"EnemyDefeated/": 2}) is None


def test_captions_config_is_read_from_invoke_yaml():
    config = captions.captions_config()
    assert {"display_s", "max_delay_s", "min_s", "repeat_s", "narrated"} <= set(config)
    assert "Action/" not in config["narrated"]


def test_dense_windows_rank_the_busiest_windows(tmp_path):
    root = _bids(tmp_path)
    rows = clips.dense_windows(root, SEGMENT, clip_s=60, step_s=5, top=2)
    assert rows[0]["level"] == "World 1-1"
    assert rows[0]["score"] >= rows[1]["score"]
    assert abs(rows[0]["start_s"] - rows[1]["start_s"]) >= 60
    assert rows[0]["start_s"] == 0.0 and rows[0]["kills"] == 1 and rows[0]["deaths"] == 1


def test_discover_real_mario_bids():
    if not (REAL_ROOT / "bids").exists():
        pytest.skip("cneuromod.all checkout not available")
    runs = discover_runs(REAL_ROOT, dataset)
    assert runs and all(r.task == "mario" for r in runs)
    assert len({r.segment for r in runs}) == len(runs)
    assert all("_part-mag_" in r.bold_json.name for r in runs)
