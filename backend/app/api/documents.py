import os
import shutil
from typing import List
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.services.document_service import DocumentService
from backend.app.services.parser_service import ParserService
from backend.app.schemas.document import DocumentResponse, DocumentVersionResponse
from backend.app.core.exceptions import DuplicateVersionException

router = APIRouter()

@router.post("/documents/upload", response_model=dict, status_code=201)
def upload_document(
    document_name: str = Form(..., description="The name of the document"),
    version: str = Form(..., description="The version string (e.g., 1.0)"),
    file: UploadFile = File(..., description="The PDF file to upload and parse"),
    db: Session = Depends(get_db)
):
    """
    Uploads a technical manual PDF, parses its content, reconstructs heading hierarchy,
    and runs version matching against any prior version.
    """
    # Verify file is a PDF
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    # Define temporary file path in data dir
    temp_dir = "backend/data/temp"
    os.makedirs(temp_dir, exist_ok=True)
    temp_file_path = os.path.join(temp_dir, f"{file.filename}")
    
    try:
        # Save uploaded file temporarily
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        parser_service = ParserService(db)
        result = parser_service.parse_and_store_document(
            file_path=temp_file_path,
            document_name=document_name,
            version_str=version,
            file_name=file.filename
        )
        return result
        
    except DuplicateVersionException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse and store document: {str(e)}")
    finally:
        # Clean up temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    """Lists all documents parsed in the system."""
    doc_service = DocumentService(db)
    return doc_service.list_documents()

@router.get("/versions", response_model=List[DocumentVersionResponse])
def list_versions(db: Session = Depends(get_db)):
    """Lists all parsed versions across all documents."""
    doc_service = DocumentService(db)
    return doc_service.list_versions()

@router.get("/documents/{id}", response_model=DocumentResponse)
def get_document(id: str, db: Session = Depends(get_db)):
    """Retrieves document details and its versions."""
    doc_service = DocumentService(db)
    doc = doc_service.get_document_by_id(id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document with ID '{id}' not found.")
    return doc
