"""mario.dash tasks: the shared dashboard tasks of cndash, and `verify`.

Everything (fetch-*, run-*, clean-*, run-demo, serve, run-smoke, ...) lives in the pinned
`cndash` package (cneuromod.dash.code); the mario adapter is analysis/dataset.py.
"""

from cndash.tasks import *  # noqa: F403
from cndash.tasks import __all__ as _shared
from invoke import task


@task(help={
    "skip": "Comma-separated check names to skip.",
    "strict": "Treat warnings as failures.",
})
def verify(c, skip=None, strict=False):
    """
    Check that the code, config, data and docs still agree (not part of `run`).
    """
    from airoh.verify import verify as airoh_verify

    airoh_verify(c, skip=skip, strict=strict)


__all__ = [*_shared, "verify", "propose_clips"]


@task(help={
    "subject": "Comma-separated subjects, e.g. 01 (default: all).",
    "group": "Comma-separated sessions, e.g. 1,3 (default: all).",
    "clip_s": "Clip length in real seconds (default: demo.clip_s).",
    "top": "Windows listed per run (default 3).",
})
def propose_clips(c, subject=None, group=None, clip_s=None, top=3):
    """
    List the windows of the selected runs with the most game events, as candidate demo clips.

    Up to `top` non-overlapping windows per run, best first: the run's level, the window start,
    a score, and the kills / power-ups / damage / deaths / clears in it. Needs the annotated
    events (`invoke fetch`); runs without them are skipped.
    """
    from cndash.sources.listing import format_table
    from cndash.tasks import common

    from analysis.clips import dense_windows
    from analysis.dataset import annotated_events_path

    root = common.dataset_root(c)
    clip_s = float(clip_s or common.demo_cfg(c).get("clip_s", 60))
    rows = []
    for segment in sorted({r.segment for r in common.selected_runs(c, subject, group)}):
        if annotated_events_path(root, segment).is_file():
            rows += dense_windows(root, segment, clip_s, top=int(top))
    columns = ["segment", "level", "start_s", "score", "kills", "powerups", "damage", "deaths",
               "cleared"]
    print(format_table(rows, columns) if rows else "No run with annotated events.")
