from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.services.selection_service import SelectionService
from backend.app.schemas.selection import SelectionCreate, SelectionResponse
from backend.app.core.exceptions import SelectionNotFoundException, NodeNotFoundException

router = APIRouter()

@router.post("", response_model=SelectionResponse, status_code=201)
def create_selection(selection_in: SelectionCreate, db: Session = Depends(get_db)):
    """
    Creates an immutable named selection of nodes for a document version.
    Validates that all nodes align with the specified document and version.
    """
    try:
        selection_service = SelectionService(db)
        selection = selection_service.create_selection(
            name=selection_in.name,
            document_id=selection_in.document_id,
            version_str=selection_in.version_str,
            node_ids=selection_in.node_ids
        )
        
        # Format response
        return SelectionResponse(
            id=selection.id,
            name=selection.name,
            document_id=selection.document_id,
            version_str=selection.version_str,
            created_at=selection.created_at,
            node_ids=[n.id for n in selection.nodes]
        )
        
    except (NodeNotFoundException, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{id}", response_model=SelectionResponse)
def get_selection(id: str, db: Session = Depends(get_db)):
    """Retrieves selection details and list of selected node IDs."""
    try:
        selection_service = SelectionService(db)
        selection = selection_service.get_selection(id)
        return SelectionResponse(
            id=selection.id,
            name=selection.name,
            document_id=selection.document_id,
            version_str=selection.version_str,
            created_at=selection.created_at,
            node_ids=[n.id for n in selection.nodes]
        )
    except SelectionNotFoundException as e:
        raise HTTPException(status_code=404, detail=str(e))
