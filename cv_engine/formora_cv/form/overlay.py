"""Developer/evaluation debug overlay extending Phase 2's squat overlay
with form-analysis state: form score and per-component GOOD/NEEDS_ATTENTION/
NOT_ASSESSABLE status, plus the current primary focus area.

Explicitly a developer/evaluation visualization — not the final product UI
(see docs/UI_UX_DIRECTION.md).
"""

from __future__ import annotations

import cv2
import numpy as np

from .types import FormStatus, RuleResult

STATUS_SYMBOL = {
    FormStatus.GOOD: "OK",
    FormStatus.NEEDS_ATTENTION: "!!",
    FormStatus.NOT_ASSESSABLE: "N/A",
}
STATUS_COLOR = {
    FormStatus.GOOD: (56, 189, 158),
    FormStatus.NEEDS_ATTENTION: (0, 165, 255),
    FormStatus.NOT_ASSESSABLE: (128, 128, 128),
}


def draw_form_debug_overlay(
    frame: np.ndarray,
    rep_count: int,
    form_score: float | None,
    component_statuses: dict[str, FormStatus],
    primary_focus_name: str | None,
) -> np.ndarray:
    """Draws a form-analysis panel in the top-right corner of `frame`
    (leaving Phase 2's state/rep/angle panel in the top-left untouched).
    Returns a COPY of the frame.
    """
    annotated = frame.copy()
    h, w = annotated.shape[:2]

    score_text = f"{form_score:.0f}" if form_score is not None else "N/A"
    lines = [(f"REP: {rep_count}  FORM: {score_text}", (255, 255, 255))]
    for name in ("depth", "knee_alignment", "torso_control", "symmetry"):
        status = component_statuses.get(name, FormStatus.NOT_ASSESSABLE)
        label = name.replace("_", " ").upper()
        lines.append((f"{label:<14s}{STATUS_SYMBOL[status]}", STATUS_COLOR[status]))
    if primary_focus_name:
        lines.append((f"FOCUS: {primary_focus_name.replace('_', ' ')}", (0, 165, 255)))

    panel_width = 260
    panel_height = 22 * len(lines) + 10
    x0 = w - panel_width
    overlay = annotated.copy()
    cv2.rectangle(overlay, (x0, 0), (w, panel_height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.55, annotated, 0.45, 0, dst=annotated)

    for i, (text, color) in enumerate(lines):
        y = 22 * (i + 1)
        cv2.putText(annotated, text, (x0 + 8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)

    return annotated
