"""Wraps the existing, verified FORMORA CV pipeline (cv_engine) for the
API layer. No CV/analysis logic lives here -- this module only calls the
real pipeline and converts its typed dataclass output into plain,
JSON-serializable dicts. Nothing is invented, approximated, or mocked.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from formora_cv.form.analyzer import analyze_session
from formora_cv.form.types import RuleResult, FeedbackItem
from formora_cv.session import run_squat_session


def _rule_result_to_dict(r: RuleResult) -> dict[str, Any]:
    return {
        "metric": r.metric_name,
        "status": r.status.value,  # "good" | "needs_attention" | "not_assessable"
        "value": r.value,
        "threshold": r.threshold,
        "deviation": r.deviation,
        "detail": r.detail,
    }


def _feedback_item_to_dict(f: FeedbackItem | None) -> dict[str, Any] | None:
    if f is None:
        return None
    return {"metric": f.metric_name, "status": f.status.value, "message": f.message}


def analyze_video(video_path: str | Path) -> dict[str, Any]:
    """Runs the real FORMORA pipeline end-to-end on a real video file:
    pose inference -> tracking -> squat geometry/state machine -> rep
    counting (cv_engine.formora_cv.session.run_squat_session), then form
    metrics -> rules -> scoring -> feedback
    (cv_engine.formora_cv.form.analyzer.analyze_session). Returns a plain
    dict matching the API's response schema -- never a fabricated result.
    """
    raw = run_squat_session(video_path)
    result = analyze_session(raw)

    return {
        "exercise": result.exercise,
        "total_reps": result.total_reps,
        "analyzed_reps": result.analyzed_reps,
        "form_score": result.form_score,  # None means NOT_AVAILABLE -- never coerced to 0
        "component_scores": result.component_scores,
        "primary_focus": _feedback_item_to_dict(result.primary_focus),
        "secondary_focus": _feedback_item_to_dict(result.secondary_focus),
        "feedback": [_feedback_item_to_dict(f) for f in result.feedback],
        "confidence": result.confidence,
        "reps": [
            {
                "rep_number": rep.rep_number,
                "depth": _rule_result_to_dict(rep.depth),
                "knee_alignment": _rule_result_to_dict(rep.knee_alignment),
                "torso_control": _rule_result_to_dict(rep.torso_control),
                "symmetry": _rule_result_to_dict(rep.symmetry),
                "technical_confidence": rep.technical_confidence,
                "observations": rep.observations,
            }
            for rep in result.rep_results
        ],
        "video": {
            "frames_processed": len(raw.frames),
            "fps": raw.video_meta.fps,
            "width": raw.video_meta.width,
            "height": raw.video_meta.height,
            "processing_seconds": raw.elapsed_seconds,
            "dropped_incomplete_reps": raw.dropped_incomplete_reps,
        },
    }
