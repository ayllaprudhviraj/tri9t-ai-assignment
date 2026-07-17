from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.services.document_service import DocumentService
from backend.app.schemas.node import NodeResponse, NodeDetailResponse
from backend.app.core.exceptions import NodeNotFoundException

router = APIRouter()

@router.get("", response_model=List[NodeResponse])
def search_nodes(
    heading: Optional[str] = Query(None, description="Partial match for node heading"),
    body: Optional[str] = Query(None, description="Partial match for node body content"),
    version: Optional[str] = Query(None, description="Specific document version string"),
    db: Session = Depends(get_db)
):
    """
    Search document nodes. Allows partial text matching in heading and body text,
    and filtering by document version.
    """
    doc_service = DocumentService(db)
    return doc_service.search_nodes(heading=heading, body=body, version=version)

@router.get("/{id}", response_model=NodeDetailResponse)
def get_node(id: str, db: Session = Depends(get_db)):
    """Retrieves node details, including its immediate children and hierarchy details."""
    try:
        doc_service = DocumentService(db)
        return doc_service.get_node_details(id)
    except NodeNotFoundException as e:
        raise HTTPException(status_code=404, detail=str(e))
