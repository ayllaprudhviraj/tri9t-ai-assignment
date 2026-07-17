from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.app.database.session import get_db
from backend.app.services.llm_service import LLMService
from backend.app.core.exceptions import SelectionNotFoundException, LLMGenerationException

router = APIRouter()

class GenerateTestcasesRequest(BaseModel):
    selection_id: str

@router.post("/generate-testcases", response_model=List[Dict[str, Any]])
def generate_testcases(req: GenerateTestcasesRequest, db: Session = Depends(get_db)):
    """
    Triggers Gemini LLM to generate 3-5 QA test cases for a node selection.
    Performs Pydantic V2 schema validation and self-correcting retries on malformed outputs.
    Stores results in JSON NoSQL database.
    """
    try:
        llm_service = LLMService(db)
        return llm_service.generate_testcases_for_selection(req.selection_id)
    except SelectionNotFoundException as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (ValueError, LLMGenerationException) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error during test case generation: {str(e)}")

@router.get("/testcases/{selection_id}", response_model=List[Dict[str, Any]])
def get_testcases(selection_id: str, db: Session = Depends(get_db)):
    """Retrieves generated QA test cases for a node selection from JSON NoSQL storage."""
    llm_service = LLMService(db)
    cases = llm_service.get_testcases(selection_id)
    if not cases:
        # If no cases found, check if selection exists
        # We call get_selection to verify selection existence. It throws SelectionNotFoundException if missing.
        try:
            from backend.app.services.selection_service import SelectionService
            SelectionService(db).get_selection(selection_id)
        except SelectionNotFoundException as e:
            raise HTTPException(status_code=404, detail=str(e))
            
    return cases
