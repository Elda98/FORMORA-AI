"""Temporal smoothing for scalar signals (angles, depth) across frames.

Method: a simple moving average over a fixed window of recent frames.

Why a moving average and not something more sophisticated (Kalman filter,
one-euro filter, etc.): a moving average has exactly one parameter (window
size), its effect is trivial to reason about and show directly (it's just
"the last N valid readings, averaged"), and — per docs/SQUAT_CALIBRATION.md
— it measurably reduced angle-signal jitter on real calibration video
without introducing enough lag to blur the STANDING/BOTTOM transitions the
state machine depends on. A more complex filter would add tunable
parameters that are harder to justify without more data than this project
currently has; this is the simplest approach that was actually verified to
work, which is preferred over a more powerful but unverified one.
"""

from __future__ import annotations

from collections import deque


class MovingAverageSmoother:
    """Stateful smoother for one scalar signal over time. Create one
    instance per signal (e.g. one for left-knee-angle, one for hip-depth)
    per tracked person/video — state is not shared across signals or
    across an unrelated new video (construct a fresh instance).

    None values (missing/invalid reading for a frame) are NOT added to the
    window — they neither pollute the average nor reset it. This means a
    single bad frame is bridged over using the smoother's existing history
    rather than forcing a None result, which is what makes this smoother
    also useful as a short-gap-filling mechanism, not just a jitter
    reducer. If there is no history yet (e.g. the very first frames are all
    invalid), `update` returns None — there is nothing to report yet, and
    this is never silently faked as 0 or some other placeholder value.
    """

    def __init__(self, window_size: int = 5):
        if window_size < 1:
            raise ValueError(f"window_size must be >= 1, got {window_size}")
        self.window_size = window_size
        self._window: deque[float] = deque(maxlen=window_size)

    def update(self, value: float | None) -> float | None:
        if value is not None:
            self._window.append(value)
        if not self._window:
            return None
        return sum(self._window) / len(self._window)

    def reset(self) -> None:
        self._window.clear()

    @property
    def has_history(self) -> bool:
        return len(self._window) > 0
