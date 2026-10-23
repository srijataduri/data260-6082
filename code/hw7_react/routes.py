"""API route for the HW7 bike-cost ReAct workflow."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Any

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)

from hw7_react.agent import (
    PRICING_URL,
    run_bike_agent,
)

router = APIRouter(
    prefix="/api/hw7/bike-cost",
    tags=["HW7 bike-cost agent"],
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.post("/run")
def run_bike_cost_agent(
    csv_file: Annotated[UploadFile, File()],
    pricing_url: Annotated[str, Form()],
) -> dict[str, Any]:
    """Run the bounded workflow on one uploaded CSV."""

    cleaned_url = pricing_url.strip()

    if cleaned_url != PRICING_URL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(f"Use the official Lyft Bike pricing URL: {PRICING_URL}"),
        )

    filename = csv_file.filename or ""

    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a CSV file",
        )

    contents = csv_file.file.read(MAX_UPLOAD_BYTES + 1)

    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded CSV is empty",
        )

    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The CSV must be 5 MB or smaller",
        )

    temporary_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".csv",
            delete=False,
        ) as temporary_file:
            temporary_file.write(contents)
            temporary_path = Path(temporary_file.name)

        return run_bike_agent(
            temporary_path,
            cleaned_url,
        )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(f"The bike-cost workflow failed: {type(error).__name__}"),
        ) from error
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
