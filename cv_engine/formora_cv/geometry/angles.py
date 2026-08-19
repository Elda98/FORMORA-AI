"""Pure 2D angle geometry over (x, y) points. No keypoint/model concepts
here — this module only knows about points and vectors, so it is trivially
unit-testable and reusable outside the squat exercise.
"""

from __future__ import annotations

import math

Point = tuple[float, float]

# Vectors shorter than this (in pixels) are treated as degenerate — too
# short to reliably indicate a direction (this happens when two keypoints
# collapse to nearly the same pixel, e.g. a bad detection). Documented
# here rather than silently producing a near-arbitrary angle from
# floating-point noise.
MIN_VECTOR_LENGTH = 1e-3


def _vector(a: Point, b: Point) -> Point:
    return (b[0] - a[0], b[1] - a[1])


def _length(v: Point) -> float:
    return math.hypot(v[0], v[1])


def angle_at_point(a: Point | None, b: Point | None, c: Point | None) -> float | None:
    """Angle ABC in degrees (0-180), the angle at vertex B between rays
    B->A and B->C, computed via the dot product of vectors BA and BC.

    Returns None (never raises, never guesses) when:
      - any input point is None (a missing keypoint upstream)
      - BA or BC has near-zero length (degenerate / collapsed points)

    This is deliberately the single implementation of "angle between three
    points" used everywhere in the geometry engine (knee, hip, etc.) so
    there is exactly one place that handles these edge cases.
    """
    if a is None or b is None or c is None:
        return None

    ba = _vector(b, a)  # vector from B to A
    bc = _vector(b, c)  # vector from B to C

    len_ba = _length(ba)
    len_bc = _length(bc)
    if len_ba < MIN_VECTOR_LENGTH or len_bc < MIN_VECTOR_LENGTH:
        return None

    dot = ba[0] * bc[0] + ba[1] * bc[1]
    cos_theta = dot / (len_ba * len_bc)
    # Floating point error can push cos_theta marginally outside [-1, 1],
    # which would make acos raise ValueError — clamp defensively.
    cos_theta = max(-1.0, min(1.0, cos_theta))

    return math.degrees(math.acos(cos_theta))


def angle_from_vertical(top: Point | None, bottom: Point | None) -> float | None:
    """Angle, in degrees, between the segment top->bottom and the downward
    vertical axis (0, 1) in image coordinates (y increases downward).

    0 degrees means the segment is perfectly vertical (e.g. an upright
    torso, shoulder directly above hip). Larger values mean more lean away
    from vertical, in either direction — this signal does not distinguish
    forward lean from backward lean, only magnitude of deviation. That is
    a deliberate simplification for Phase 2 (a measurable lean-magnitude
    signal); disambiguating lean direction is left for a later phase if a
    rule ever needs it specifically.

    Returns None for missing points or a degenerate (near-zero-length)
    segment, for the same reasons as `angle_at_point`.
    """
    if top is None or bottom is None:
        return None

    v = _vector(top, bottom)
    length = _length(v)
    if length < MIN_VECTOR_LENGTH:
        return None

    vertical = (0.0, 1.0)
    dot = v[0] * vertical[0] + v[1] * vertical[1]
    cos_theta = dot / length  # |vertical| == 1
    cos_theta = max(-1.0, min(1.0, cos_theta))

    return math.degrees(math.acos(cos_theta))
