from typing import Optional, List
from sqlalchemy.orm import Session, joinedload
from backend.app.repositories.base import BaseRepository
from backend.app.models.selection import Selection

class SelectionRepository(BaseRepository[Selection]):
    def __init__(self, db: Session):
        super().__init__(Selection, db)

    def get_with_nodes(self, selection_id: str) -> Optional[Selection]:
        # Eager load the related document nodes
        return self.db.query(Selection).options(
            joinedload(Selection.nodes)
        ).filter(Selection.id == selection_id).first()

    def get_by_document(self, document_id: str) -> List[Selection]:
        return self.db.query(Selection).filter(
            Selection.document_id == document_id
        ).all()
