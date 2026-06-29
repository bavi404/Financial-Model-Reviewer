"""HTTP endpoints.

Routes stay thin: they handle request/response plumbing and delegate all real
work to the service layer.
"""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from ..services import ReviewService, UploadValidationError

router = APIRouter()

# One shared, stateless service instance is fine for this MVP.
_service = ReviewService()


@router.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/api/review")
async def review(file: UploadFile = File(...)) -> JSONResponse:
    """Receive an uploaded workbook, run the pipeline, return the JSON report."""
    content = await file.read()
    try:
        report = _service.review_upload(file.filename or "", content)
    except UploadValidationError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    return JSONResponse(content=report)
