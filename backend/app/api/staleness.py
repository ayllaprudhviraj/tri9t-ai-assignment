from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.services.staleness_service import StalenessService
from backend.app.core.exceptions import SelectionNotFoundException

router = APIRouter()

@router.get("/staleness/{selection_id}", response_model=Dict[str, Any])
def check_staleness(selection_id: str, db: Session = Depends(get_db)):
    """
    Checks if nodes within a selection are outdated compared to the latest version.
    Returns staleness status, changed hashes, and lightweight unified diff summaries.
    """
    try:
        staleness_service = StalenessService(db)
        return staleness_service.check_staleness(selection_id)
    except SelectionNotFoundException as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error during staleness check: {str(e)}")
