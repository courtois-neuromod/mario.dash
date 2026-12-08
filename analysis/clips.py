"""Candidate demo clips: the windows of a run with the most game events.

A mario run repeats a single level, so there is no change of level to show; a good clip has a
lot happening. Windows of `clip_s` seconds start every `step_s` seconds; each is scored by its
kills, power-ups, damage, deaths and clears (weights in `WEIGHTS`), and the best `top`
non-overlapping windows of each run are listed. Read only: the annotated events must have been
fetched.
"""

from analysis.dataset import level_label, matches, read_events, repetitions

COUNTED = {"kills": "EnemyDefeated/", "powerups": "ItemCollected/Powerup",
           "damage": "PlayerDamaged", "deaths": "PlayerDied/", "cleared": "LevelCompleted"}
WEIGHTS = {"kills": 1, "powerups": 2, "damage": 2, "deaths": 3, "cleared": 3}


def _window(events, segment, start, clip_s) -> dict:
    window = events[(events["onset"] >= start) & (events["onset"] < start + clip_s)]
    counts = {name: int(matches(window["trial_type"], pattern).sum())
              for name, pattern in COUNTED.items()}
    score = sum(WEIGHTS[name] * count for name, count in counts.items())
    return {"segment": segment, "start_s": float(start), "score": score, **counts}


def dense_windows(root, segment, clip_s=60.0, step_s=5.0, top=3) -> list:
    """[{segment, level, start_s, score, kills, powerups, damage, deaths, cleared}], best first."""
    events = read_events(root, segment)
    reps = repetitions(events)
    level = level_label(reps["stim_file"].iloc[0]) if len(reps) else "Unknown level"
    end = float((reps["onset"] + reps["duration"]).max()) if len(reps) else 0.0
    starts = [k * step_s for k in range(int(max(0.0, end - clip_s) // step_s) + 1)]
    ranked = sorted((_window(events, segment, start, clip_s) for start in starts),
                    key=lambda row: (-row["score"], row["start_s"]))
    chosen = []
    for row in ranked:
        if all(abs(row["start_s"] - kept["start_s"]) >= clip_s for kept in chosen):
            chosen.append({"level": level, **row})
        if len(chosen) == top:
            break
    return chosen
