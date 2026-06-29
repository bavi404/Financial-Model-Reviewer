"""Service layer: orchestrates use-cases for the web tier.

Services translate web inputs (uploaded bytes) into library calls and back into
plain dicts. Keeping this separate from the routes makes the HTTP layer trivial
and the business flow independently testable.
"""

from .review_service import ReviewService, UploadValidationError

__all__ = ["ReviewService", "UploadValidationError"]
