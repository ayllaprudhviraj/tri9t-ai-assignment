from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.repositories.base import BaseRepository
from backend.app.models.history import HashHistory

class HashHistoryRepository(BaseRepository[HashHistory]):
    def __init__(self, db: Session):
        super().__init__(HashHistory, db)

    def get_by_path(self, node_path: str) -> List[HashHistory]:
        return self.db.query(HashHistory).filter(
            HashHistory.node_path == node_path
        ).order_by(HashHistory.created_at.desc()).all()

    def get_latest_by_path(self, node_path: str) -> Optional[HashHistory]:
        return self.db.query(HashHistory).filter(
            HashHistory.node_path == node_path
        ).order_by(HashHistory.created_at.desc()).first()

    def add_entry(self, node_path: str, version_str: str, content_hash: str) -> HashHistory:
        # Check if this exact entry already exists to avoid duplicates
        existing = self.db.query(HashHistory).filter(
            HashHistory.node_path == node_path,
            HashHistory.version_str == version_str,
            HashHistory.content_hash == content_hash
        ).first()
        if existing:
            return existing
            
        entry = HashHistory(
            node_path=node_path,
            version_str=version_str,
            content_hash=content_hash
        )
        return self.create(entry)
