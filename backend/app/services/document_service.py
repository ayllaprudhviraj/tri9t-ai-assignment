from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.core.exceptions import NodeNotFoundException
from backend.app.models.document import Document, DocumentVersion
from backend.app.models.node import DocumentNode
from backend.app.repositories.document_repository import DocumentRepository, DocumentVersionRepository
from backend.app.repositories.node_repository import DocumentNodeRepository

class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.version_repo = DocumentVersionRepository(db)
        self.node_repo = DocumentNodeRepository(db)

    def list_documents(self) -> List[Document]:
        """Lists all documents."""
        return self.doc_repo.get_all()

    def get_document_by_id(self, document_id: str) -> Optional[Document]:
        """Retrieves a document with its parsed versions."""
        return self.doc_repo.get(document_id)

    def list_versions(self) -> List[DocumentVersion]:
        """Lists all document versions in the system."""
        return self.version_repo.get_all()

    def search_nodes(
        self,
        heading: Optional[str] = None,
        body: Optional[str] = None,
        version: Optional[str] = None
    ) -> List[DocumentNode]:
        """Searches document nodes using optional filters."""
        return self.node_repo.search_nodes(heading=heading, body=body, version=version)

    def get_node_details(self, node_id: str) -> dict:
        """Retrieves detailed information for a node, including its immediate children."""
        node = self.node_repo.get(node_id)
        if not node:
            raise NodeNotFoundException(f"Document node with ID '{node_id}' not found.")
            
        # Get active immediate children of this node
        active_children = [c for c in node.children if c.change_status != "deleted"]
        
        return {
            "id": node.id,
            "heading": node.heading,
            "body": node.body,
            "parent_id": node.parent_id,
            "children": active_children,
            "content_hash": node.content_hash,
            "version": node.version,
            "change_status": node.change_status,
            "path": node.path
        }
