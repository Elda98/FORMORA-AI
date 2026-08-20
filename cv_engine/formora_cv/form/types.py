"""Shared types for the form analysis layer.

Two distinct enums exist on purpose (see docs/PHASE_03_RESULTS.md
§Validity Strategy):

- `MetricValidity` — a DATA-QUALITY gate. Answers "do we trust this
  measurement enough to use it at all?" Set by the MEASUREMENT layer
  (form/metrics.py) from keypoint confidence and view/occlusion
  constraints — never by a rule threshold.
- `FormStatus` — a RULE outcome. Answers "does this trusted measurement
  meet the project's calibrated target?" Set by the RULE layer
  (form/rules.py). Deliberately limited to three values
  (GOOD / NEEDS_ATTENTION / NOT_ASSESSABLE) — no SAFE/UNSAFE/INJURY_RISK
  language anywhere in this project (see docs/PHASE_03_RESULTS.md
  §Critical Boundaries).

A metric with `MetricValidity.NOT_ASSESSABLE` or `MetricValidity.INVALID`
ALWAYS produces `FormStatus.NOT_ASSESSABLE` — missing/unreliable
information is never converted into a negative judgment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MetricValidity(Enum):
    VALID = "valid"
    LOW_CONFIDENCE = "low_confidence"
    NOT_ASSESSABLE = "not_assessable"
    INVALID = "invalid"


class FormStatus(Enum):
    GOOD = "good"
    NEEDS_ATTENTION = "needs_attention"
    NOT_ASSESSABLE = "not_assessable"


@dataclass(frozen=True)
class MetricResult:
    """One measured form metric — the output of the MEASUREMENT layer,
    before any rule/scoring/feedback logic is applied.
    """

    name: str
    value: float | None  # raw measured value in its natural unit; None if unmeasurable
    validity: MetricValidity
    unit: str = ""
    detail: str = ""  # human-readable trace of what was measured and how
    sample_count: int = 0  # number of frames the measurement was derived from


@dataclass(frozen=True)
class RuleResult:
    """The output of applying a calibrated rule to a MetricResult — the
    RULE layer. Never computed directly from raw keypoints.
    """

    metric_name: str
    status: FormStatus
    value: float | None
    threshold: float | None
    deviation: float | None  # signed distance from threshold, in the metric's unit; None if not assessable
    detail: str = ""


@dataclass(frozen=True)
class RepAnalysis:
    """Structured, per-repetition form analysis. Every field is traceable
    to an actual measurement — see docs/PHASE_03_RESULTS.md.
    """

    rep_number: int
    depth: RuleResult
    knee_alignment: RuleResult
    torso_control: RuleResult
    symmetry: RuleResult
    technical_confidence: float | None  # 0-1, mean keypoint confidence across the rep's frames
    observations: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FeedbackItem:
    metric_name: str
    status: FormStatus
    message: str
    priority_score: float  # higher = more important; used for PRIMARY/SECONDARY selection


@dataclass(frozen=True)
class SessionResult:
    """Stable, typed product output contract — see docs/PHASE_03_RESULTS.md
    §Product Output Contract. This is what a future API/UI layer consumes;
    it is not assembled ad hoc inside a notebook.
    """

    exercise: str
    total_reps: int
    analyzed_reps: int
    form_score: float | None  # None (NOT_AVAILABLE) if zero reliable metrics exist, OR fewer than
    # FormConfig.minimum_assessable_components components are assessable (evidence-sufficiency gate,
    # not a penalty — see form/scoring.py::aggregate_scores)
    component_scores: dict[str, float | None]  # e.g. {"depth": 92.0, "symmetry": None, ...}
    primary_focus: FeedbackItem | None
    secondary_focus: FeedbackItem | None
    feedback: list[FeedbackItem]
    confidence: float | None  # 0-1, session-level mean technical confidence
    rep_results: list[RepAnalysis]
