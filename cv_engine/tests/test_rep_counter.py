import pytest

from formora_cv.config.squat_config import SquatConfig
from formora_cv.geometry.landmarks import KeypointQuality
from formora_cv.exercises.squat.state_machine import SquatPhase
from formora_cv.exercises.squat.rep_counter import RepCounter

GOOD = KeypointQuality.GOOD
INVALID = KeypointQuality.INVALID

TEST_CONFIG = SquatConfig(
    standing_knee_angle_deg=170.0,
    bottom_knee_angle_deg=90.0,
    min_consecutive_frames_for_transition=3,
    max_invalid_frame_gap=5,
    keypoint_good_conf=0.5,
)

FPS = 30.0


def _one_rep_sequence():
    """(angle, quality, confidence) triples for one clean full rep."""
    seq = []
    seq += [(180, GOOD, 0.9)] * 3        # standing
    seq += [(140, GOOD, 0.9)] * 3        # descending
    seq += [(70, GOOD, 0.9)] * 3         # bottom
    seq += [(140, GOOD, 0.9)] * 3        # ascending
    seq += [(180, GOOD, 0.9)] * 3        # back to standing -> rep counted
    return seq


def _feed(counter: RepCounter, sequence, start_frame=0):
    frame_index = start_frame
    for angle, quality, conf in sequence:
        counter.update(
            frame_index=frame_index,
            timestamp_s=frame_index / FPS,
            knee_angle=angle,
            quality=quality,
            depth_signal=None,
            mean_confidence=conf,
        )
        frame_index += 1
    return frame_index


def test_full_rep_is_counted_exactly_once():
    counter = RepCounter(TEST_CONFIG)
    _feed(counter, _one_rep_sequence())
    assert counter.rep_count == 1
    assert len(counter.reps) == 1


def test_count_does_not_increment_during_descending_or_bottom():
    counter = RepCounter(TEST_CONFIG)
    seq = _one_rep_sequence()
    # Feed only up through the BOTTOM phase (first 9 frames: standing+descending+bottom)
    for angle, quality, conf in seq[:9]:
        counter.update(0, 0.0, angle, quality, None, conf)
    assert counter.rep_count == 0


def test_incomplete_squat_never_reaching_bottom_not_counted():
    counter = RepCounter(TEST_CONFIG)
    seq = [(180, GOOD, 0.9)] * 3 + [(140, GOOD, 0.9)] * 3 + [(180, GOOD, 0.9)] * 3
    frame_index = 0
    for angle, quality, conf in seq:
        counter.update(frame_index, frame_index / FPS, angle, quality, None, conf)
        frame_index += 1
    assert counter.rep_count == 0
    assert counter.state_machine.state == SquatPhase.STANDING


def test_multiple_reps_counted_correctly():
    counter = RepCounter(TEST_CONFIG)
    frame_index = 0
    for _ in range(4):
        frame_index = _feed(counter, _one_rep_sequence(), start_frame=frame_index)
    assert counter.rep_count == 4
    assert len(counter.reps) == 4
    assert [r.rep_number for r in counter.reps] == [1, 2, 3, 4]


def test_rep_record_fields_are_populated_correctly():
    counter = RepCounter(TEST_CONFIG)
    _feed(counter, _one_rep_sequence())
    rep = counter.reps[0]

    # Sequence: idx 0-2 standing, 3-5 descending-candidate (DESCENDING
    # confirmed at idx5 after 3 consecutive supporting frames — hysteresis
    # delays the label, so start_frame is idx5, not idx3), 6-8 bottom-range
    # angle (BOTTOM label confirmed at idx8, but the raw minimum angle of
    # 70 first appears at idx6 — bottom_frame tracks that, not the label).
    assert rep.start_frame == 5
    assert rep.bottom_frame == 6
    assert rep.minimum_knee_angle == pytest.approx(70)
    assert rep.duration_seconds == pytest.approx((rep.end_frame - rep.start_frame) / FPS)
    assert rep.average_confidence == pytest.approx(0.9)
    assert rep.movement_quality_signal == "normal"
    assert rep.detected_issues == []


def test_low_confidence_rep_is_flagged_not_judged():
    counter = RepCounter(TEST_CONFIG)
    seq = [
        (180, GOOD, 0.9), (180, GOOD, 0.9), (180, GOOD, 0.9),
        (140, GOOD, 0.2), (140, GOOD, 0.2), (140, GOOD, 0.2),
        (70, GOOD, 0.2), (70, GOOD, 0.2), (70, GOOD, 0.2),
        (140, GOOD, 0.2), (140, GOOD, 0.2), (140, GOOD, 0.2),
        (180, GOOD, 0.9), (180, GOOD, 0.9), (180, GOOD, 0.9),
    ]
    _feed(counter, seq)
    assert counter.rep_count == 1
    rep = counter.reps[0]
    # low-confidence frames were still GOOD quality tier (0.2 just means
    # a low raw mean_confidence passed in for averaging, independent of
    # the per-keypoint quality classification used for state transitions)
    assert "low_average_confidence" in rep.detected_issues
    assert rep.movement_quality_signal == "flagged"
    # Explicitly not a form judgment string:
    assert "good" not in rep.movement_quality_signal.lower()
    assert "bad" not in rep.movement_quality_signal.lower()


def test_dropped_incomplete_rep_on_signal_loss():
    counter = RepCounter(TEST_CONFIG)
    seq = [(180, GOOD, 0.9)] * 3 + [(140, GOOD, 0.9)] * 3  # rep starts, never finishes
    frame_index = 0
    for angle, quality, conf in seq:
        counter.update(frame_index, frame_index / FPS, angle, quality, None, conf)
        frame_index += 1
    # Long invalid gap -> state machine goes UNKNOWN -> in-progress rep dropped
    for _ in range(6):
        counter.update(frame_index, frame_index / FPS, None, INVALID, None, None)
        frame_index += 1

    assert counter.rep_count == 0
    assert counter.dropped_incomplete_reps == 1
    assert counter.unknown_frame_count >= 1


def test_reset_clears_all_state():
    counter = RepCounter(TEST_CONFIG)
    _feed(counter, _one_rep_sequence())
    assert counter.rep_count == 1

    counter.reset()
    assert counter.rep_count == 0
    assert counter.reps == []
    assert counter.dropped_incomplete_reps == 0
    assert counter.unknown_frame_count == 0
    assert counter.state_machine.state == SquatPhase.UNKNOWN

    # Counter is usable again after reset
    _feed(counter, _one_rep_sequence())
    assert counter.rep_count == 1
