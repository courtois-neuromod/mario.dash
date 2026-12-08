"""Captions: the sidecar sentence of each narrated game event, one at a time.

The annotated events have no per-row prose; the events sidecar (`task-mario_events.json`) gives
one sentence per `trial_type` ("The player defeats an enemy by jumping on it: a Goomba, ...").
A caption is that sentence, shown for `display_s` real seconds from the event's onset (the
onset only for an interval such as `EnemyOnScreen/*`).

Several events often happen at once (a stomp, a coin, an enemy coming into view), and the
player shows one subtitle at a time, so captions are queued so they never overlap:

- events are taken by onset, the higher priority first at the same onset;
- a caption that would start while another is shown waits for it, unless that delays it by more
  than `max_delay_s` (then it is dropped: a late caption misleads more than a missing one);
- a caption of higher priority cuts the one on screen short (a death is never queued behind
  "A Goomba is visible on screen"); a cut caption left shorter than `min_s` is dropped;
- a kind of `repeat_s` family (things coming into view) is narrated again only after
  `repeat_s` seconds, so a screen full of Goombas reads once;
- a `changes_only` family (the player's state) is narrated when it differs from the previous
  event of that family ("small Mario" once, not at every new life).

The narrated trial types, their priorities and these durations are `dataset.captions` of
invoke.yaml.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def captions_config() -> dict:
    """`dataset.captions` of the project's invoke.yaml."""
    from invoke import Config

    config = Config(project_location=str(ROOT))
    config.load_project()
    return dict(config["dataset"]["captions"])


def priority_of(trial_type: str, narrated: dict) -> int | None:
    """The priority of a narrated trial_type (a key ending with `/` is a family), else None."""
    for pattern, priority in narrated.items():
        if trial_type == pattern or (pattern.endswith("/") and trial_type.startswith(pattern)):
            return int(priority)
    return None


def _changes(events: pd.DataFrame, families) -> pd.DataFrame:
    """`events` without the rows of a `families` family equal to that family's previous row."""
    keep = pd.Series(True, index=events.index)
    for family in families:
        rows = events[events["trial_type"].str.startswith(family)].sort_values("onset")
        keep[rows.index] = rows["trial_type"].ne(rows["trial_type"].shift())
    return events[keep]


def _candidates(events: pd.DataFrame, sentences: dict, config: dict) -> list:
    """[(onset, -priority, trial_type)] of the narrated events that have a sentence."""
    out = []
    for row in _changes(events, config.get("changes_only", [])).itertuples():
        priority = priority_of(row.trial_type, config["narrated"])
        if priority is not None and row.trial_type in sentences:
            out.append((float(row.onset), -priority, row.trial_type))
    return sorted(out)


def _is_repeat(trial_type, onset, last_said, config) -> bool:
    families = config.get("repeat_families", [])
    if not any(trial_type.startswith(family) for family in families):
        return False
    return onset - last_said.get(trial_type, float("-inf")) < float(config["repeat_s"])


def _cut(queue, onset, priority, min_s):
    """Cut short, or drop, the queued captions of lower priority still shown at `onset`."""
    while queue and queue[-1]["end"] > onset and priority > queue[-1]["priority"]:
        last = queue[-1]
        if onset - last["start"] < min_s:
            queue.pop()
        else:
            last["end"] = onset


def _place(queue, onset, priority, config):
    """The start of a new caption given the queue, or None to drop it (may cut queued ones)."""
    _cut(queue, onset, priority, float(config["min_s"]))
    if not queue or onset >= queue[-1]["end"]:
        return onset
    start = queue[-1]["end"]
    return start if start - onset <= float(config["max_delay_s"]) else None


def caption_events(events: pd.DataFrame, sentences: dict, config: dict) -> list:
    """[{onset_s, duration_s, label}] of the queued captions, by onset."""
    queue, last_said = [], {}
    display_s = float(config["display_s"])
    for onset, negative_priority, trial_type in _candidates(events, sentences, config):
        if _is_repeat(trial_type, onset, last_said, config):
            continue
        start = _place(queue, onset, -negative_priority, config)
        if start is None:
            continue
        last_said[trial_type] = onset
        queue.append({"start": start, "end": start + display_s, "priority": -negative_priority,
                      "label": sentences[trial_type]})
    return [{"onset_s": round(item["start"], 3),
             "duration_s": round(item["end"] - item["start"], 3), "label": item["label"]}
            for item in queue]
