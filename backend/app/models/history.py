from datetime import datetime
from sqlalchemy import Column, String, Integer, DateTime
from backend.app.database.session import Base

class HashHistory(Base):
    __tablename__ = "hash_history"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    node_path = Column(String(1024), nullable=False)
    version_str = Column(String(50), nullable=False)
    content_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
