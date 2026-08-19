"""Custom exceptions for the FORMORA CV pipeline.

Raised deliberately at input/output boundaries so callers (notebooks, API,
tests) get a specific, actionable error instead of a raw exception from
OpenCV/Ultralytics or a silent failure.
"""


class FormoraCVError(Exception):
    """Base class for all formora_cv errors."""


class InputNotFoundError(FormoraCVError):
    """Raised when an image/video path does not exist on disk."""


class UnreadableMediaError(FormoraCVError):
    """Raised when a file exists but OpenCV cannot decode it as an image/video."""


class NoPersonDetectedError(FormoraCVError):
    """Raised when inference ran successfully but found zero people in the frame."""


class UnsupportedInputError(FormoraCVError):
    """Raised when the input type/extension is not one formora_cv supports."""
