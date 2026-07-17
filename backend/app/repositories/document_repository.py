from typing import Optional, List
from sqlalchemy.orm import Session
from backend.app.repositories.base import BaseRepository
from backend.app.models.document import Document, DocumentVersion

class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: Session):
        super().__init__(Document, db)

    def get_by_name(self, name: str) -> Optional[Document]:
        return self.db.query(Document).filter(Document.name == name).first()


class DocumentVersionRepository(BaseRepository[DocumentVersion]):
    def __init__(self, db: Session):
        super().__init__(DocumentVersion, db)

    def get_version(self, document_id: str, version_str: str) -> Optional[DocumentVersion]:
        return self.db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id,
            DocumentVersion.version_str == version_str
        ).first()

    def get_versions_by_document(self, document_id: str) -> List[DocumentVersion]:
        return self.db.query(DocumentVersion).filter(
            DocumentVersion.document_id == document_id
        ).order_by(DocumentVersion.parsed_at.desc()).all()
