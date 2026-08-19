"""Developer/evaluation debug overlay for squat analysis video output.

This draws technical state — phase, rep count, angle values — on top of an
already-skeleton-annotated frame (see `formora_cv.inference.visualization.draw_pose`).
It is explicitly a developer/evaluation tool, not the final product UI (see
docs/UI_UX_DIRECTION.md for the actual product design direction).
"""

from __future__ import annotations

import cv2
import numpy as np

from .state_machine import SquatPhase

OVERLAY_BG_COLOR = (0, 0, 0)
OVERLAY_TEXT_COLOR = (255, 255, 255)
PHASE_COLORS = {
    SquatPhase.STANDING: (56, 189, 158),
    SquatPhase.DESCENDING: (255, 200, 40),
    SquatPhase.BOTTOM: (60, 60, 255),
    SquatPhase.ASCENDING: (255, 200, 40),
    SquatPhase.UNKNOWN: (128, 128, 128),
}


def draw_squat_debug_overlay(
    frame: np.ndarray,
    phase: SquatPhase,
    rep_count: int,
    knee_angle: float | None,
    hip_angle: float | None = None,
    track_switched: bool = False,
) -> np.ndarray:
    """Return a COPY of `frame` with a small text panel drawn in the
    top-left corner: STATE, REP, KNEE, (optionally) HIP.
    """
    annotated = frame.copy()
    color = PHASE_COLORS.get(phase, OVERLAY_TEXT_COLOR)

    lines = [
        (f"STATE: {phase.value.upper()}", color),
        (f"REP: {rep_count}", OVERLAY_TEXT_COLOR),
        (f"KNEE: {knee_angle:.0f} deg" if knee_angle is not None else "KNEE: --", OVERLAY_TEXT_COLOR),
    ]
    if hip_angle is not None:
        lines.append((f"HIP: {hip_angle:.0f} deg", OVERLAY_TEXT_COLOR))
    if track_switched:
        lines.append(("TRACK SWITCHED", (0, 0, 255)))

    panel_width = 190
    panel_height = 22 * len(lines) + 10
    overlay = annotated.copy()
    cv2.rectangle(overlay, (0, 0), (panel_width, panel_height), OVERLAY_BG_COLOR, -1)
    cv2.addWeighted(overlay, 0.55, annotated, 0.45, 0, dst=annotated)

    for i, (text, text_color) in enumerate(lines):
        y = 22 * (i + 1)
        cv2.putText(
            annotated, text, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, text_color, 1, cv2.LINE_AA
        )

    return annotated
