import pytest

from formora_cv.config.squat_config import SquatConfig
from formora_cv.geometry.landmarks import KeypointQuality
from formora_cv.exercises.squat.state_machine import SquatPhase, SquatStateMachine

GOOD = KeypointQuality.GOOD

# Deliberately simple, round thresholds so test sequences are easy to
# reason about — independent of whatever real-world values calibration
# eventually settles on for SquatConfig's defaults.
TEST_CONFIG = SquatConfig(
    standing_knee_angle_deg=170.0,
    bottom_knee_angle_deg=90.0,
    min_consecutive_frames_for_transition=3,
    max_invalid_frame_gap=5,
)


def feed(sm: SquatStateMachine, angles, quality=GOOD):
    """Feed a sequence of angles (or (angle, quality) pairs) through the
    state machine, returning the list of resulting states."""
    states = []
    for item in angles:
        if isinstance(item, tuple):
            angle, q = item
        else:
            angle, q = item, quality
        states.append(sm.update(angle, q))
    return states


def test_initial_state_is_unknown_before_any_frame():
    sm = SquatStateMachine(TEST_CONFIG)
    assert sm.state == SquatPhase.UNKNOWN


def test_first_frame_standing_angle_initializes_standing():
    sm = SquatStateMachine(TEST_CONFIG)
    assert sm.update(180, GOOD) == SquatPhase.STANDING


def test_first_frame_bottom_angle_initializes_bottom():
    sm = SquatStateMachine(TEST_CONFIG)
    assert sm.update(60, GOOD) == SquatPhase.BOTTOM


def test_full_squat_cycle_transitions_through_all_phases():
    sm = SquatStateMachine(TEST_CONFIG)
    # Standing
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING

    # Descend (angle drops below standing threshold, held for hysteresis)
    states = feed(sm, [140, 140, 140])
    assert sm.state == SquatPhase.DESCENDING

    # Reach bottom
    states = feed(sm, [70, 70, 70])
    assert sm.state == SquatPhase.BOTTOM

    # Ascend
    states = feed(sm, [140, 140, 140])
    assert sm.state == SquatPhase.ASCENDING

    # Return to standing
    states = feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING


def test_single_noisy_frame_does_not_flip_state():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING

    # One noisy low-angle frame, then back to standing angles.
    sm.update(60, GOOD)
    assert sm.state == SquatPhase.STANDING  # not enough consecutive frames yet
    sm.update(180, GOOD)
    assert sm.state == SquatPhase.STANDING  # noise didn't persist, no transition


def test_hysteresis_requires_consecutive_not_cumulative_frames():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING

    # 2 low frames, 1 high frame (resets candidate), 2 more low frames —
    # never 3 CONSECUTIVE low frames, so should still be STANDING.
    feed(sm, [140, 140, 180, 140, 140])
    assert sm.state == SquatPhase.STANDING


def test_incomplete_squat_does_not_require_full_bottom():
    """Descending, then returning to standing WITHOUT reaching bottom, is a
    valid (if incomplete) movement the state machine should represent
    faithfully — it should go DESCENDING -> STANDING, never fabricating a
    BOTTOM phase that didn't happen."""
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    feed(sm, [140, 140, 140])
    assert sm.state == SquatPhase.DESCENDING

    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING


def test_duplicate_bottom_frames_stay_in_bottom_state():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    feed(sm, [140, 140, 140])
    feed(sm, [70, 70, 70])
    assert sm.state == SquatPhase.BOTTOM
    # Many more bottom-range frames — should just stay BOTTOM, no error,
    # no spurious extra transitions.
    states = feed(sm, [65, 68, 72, 70, 66, 69, 71, 67] * 3)
    assert all(s == SquatPhase.BOTTOM for s in states)


def test_pulse_rep_redescend_without_full_standing():
    """Ascending, then dropping back to bottom without ever reaching
    standing (a 'pulse'/bounce rep) should route back to BOTTOM, not get
    stuck or silently treated as STANDING."""
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    feed(sm, [140, 140, 140])
    feed(sm, [70, 70, 70])
    feed(sm, [140, 140, 140])
    assert sm.state == SquatPhase.ASCENDING

    feed(sm, [70, 70, 70])
    assert sm.state == SquatPhase.BOTTOM


def test_low_confidence_quality_still_usable():
    sm = SquatStateMachine(TEST_CONFIG)
    states = feed(sm, [180, 180, 180], quality=KeypointQuality.LOW_CONFIDENCE)
    assert sm.state == SquatPhase.STANDING


def test_invalid_quality_frames_treated_as_missing():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING

    # A few INVALID frames (fewer than max_invalid_frame_gap=5) should hold
    # the last state, not reset to UNKNOWN.
    feed(sm, [(60, KeypointQuality.INVALID)] * 3)
    assert sm.state == SquatPhase.STANDING


def test_long_invalid_gap_moves_to_unknown():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING

    feed(sm, [(None, KeypointQuality.INVALID)] * 5)
    assert sm.state == SquatPhase.UNKNOWN


def test_recovery_from_unknown_reclassifies_fresh():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    feed(sm, [(None, KeypointQuality.INVALID)] * 5)
    assert sm.state == SquatPhase.UNKNOWN

    # Signal resumes at a bottom-range angle -> should classify BOTTOM
    # immediately (fresh classification), not force back to STANDING.
    assert sm.update(70, GOOD) == SquatPhase.BOTTOM


def test_ambiguous_initial_angle_stays_unknown():
    """Regression test for the bug found via notebooks/04: a clip that
    opens mid-movement (neither clearly standing nor at the bottom) must
    NOT be guessed as STANDING — see docs/PHASE_02_RESULTS.md §Known bug
    fixed. An ambiguous first angle should leave the machine UNKNOWN.
    """
    sm = SquatStateMachine(TEST_CONFIG)
    # 130 is between bottom(90) and standing(170) -- genuinely ambiguous.
    assert sm.update(130, GOOD) == SquatPhase.UNKNOWN
    # Continues to be ambiguous -> stays UNKNOWN, does not lock in early.
    assert sm.update(125, GOOD) == SquatPhase.UNKNOWN


def test_ambiguous_start_resolves_to_standing_once_clear():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [130, 120, 150])  # ambiguous the whole time
    assert sm.state == SquatPhase.UNKNOWN
    # First unambiguous STANDING-range frame resolves it immediately (no
    # hysteresis needed for this initial classification).
    assert sm.update(180, GOOD) == SquatPhase.STANDING


def test_ambiguous_start_resolves_to_bottom_once_clear():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [130, 120])
    assert sm.state == SquatPhase.UNKNOWN
    assert sm.update(80, GOOD) == SquatPhase.BOTTOM


def test_ambiguous_start_does_not_spuriously_begin_a_rep():
    """This is the exact real-world scenario the bug caused: a clip
    opening on a bending-down motion (ambiguous angle) must not be
    silently treated as a completed STANDING baseline that later
    'descends' from — since that fabricates a rep boundary at frame 0.
    """
    sm = SquatStateMachine(TEST_CONFIG)
    # Simulates bending to pick up equipment, never reaching bottom range,
    # then genuinely standing up.
    feed(sm, [130, 110, 120, 140, 160])
    assert sm.state == SquatPhase.UNKNOWN  # never resolved during the ambiguous wobble
    states = feed(sm, [180, 180, 180])
    assert states[-1] == SquatPhase.STANDING  # resolves cleanly once truly standing


def test_reset_returns_to_unknown():
    sm = SquatStateMachine(TEST_CONFIG)
    feed(sm, [180, 180, 180])
    assert sm.state == SquatPhase.STANDING
    sm.reset()
    assert sm.state == SquatPhase.UNKNOWN
