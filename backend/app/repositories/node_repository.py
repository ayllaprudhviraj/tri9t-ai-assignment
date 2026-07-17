from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.repositories.base import BaseRepository
from backend.app.models.node import DocumentNode

class DocumentNodeRepository(BaseRepository[DocumentNode]):
    def __init__(self, db: Session):
        super().__init__(DocumentNode, db)

    def get_by_version(self, document_id: str, version_id: str) -> List[DocumentNode]:
        return self.db.query(DocumentNode).filter(
            DocumentNode.document_id == document_id,
            DocumentNode.version_id == version_id
        ).all()

    def get_by_version_str(self, document_id: str, version_str: str) -> List[DocumentNode]:
        return self.db.query(DocumentNode).filter(
            DocumentNode.document_id == document_id,
            DocumentNode.version == version_str
        ).all()

    def search_nodes(self, heading: Optional[str] = None, body: Optional[str] = None, version: Optional[str] = None) -> List[DocumentNode]:
        query = self.db.query(DocumentNode)
        
        # We only want active (non-deleted) nodes in search
        query = query.filter(DocumentNode.change_status != "deleted")
        
        if heading:
            query = query.filter(DocumentNode.heading.ilike(f"%{heading}%"))
        if body:
            query = query.filter(DocumentNode.body.ilike(f"%{body}%"))
        if version:
            query = query.filter(DocumentNode.version == version)
            
        return query.all()

    def get_by_path(self, document_id: str, version_id: str, path: str) -> Optional[DocumentNode]:
        return self.db.query(DocumentNode).filter(
            DocumentNode.document_id == document_id,
            DocumentNode.version_id == version_id,
            DocumentNode.path == path
        ).first()

    def bulk_create(self, nodes: List[DocumentNode]) -> List[DocumentNode]:
        self.db.add_all(nodes)
        self.db.commit()
        for node in nodes:
            self.db.refresh(node)
        return nodes
