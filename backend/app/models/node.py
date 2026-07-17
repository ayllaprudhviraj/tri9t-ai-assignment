import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.database.session import Base

class DocumentNode(Base):
    __tablename__ = "document_nodes"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    version_id = Column(String(36), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False)
    version = Column(String(50), nullable=False)
    heading = Column(String(255), nullable=False)
    heading_level = Column(Integer, nullable=False)
    parent_id = Column(String(36), ForeignKey("document_nodes.id", ondelete="CASCADE"), nullable=True)
    body = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False)
    change_status = Column(String(50), default="same")  # same, changed, new, deleted
    path = Column(String(1024), nullable=False)  # e.g., "/1. Device Overview/1.1 Intended Use"
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="nodes")
    version_ref = relationship("DocumentVersion", back_populates="nodes")
    
    # Self-referential hierarchy
    parent = relationship("DocumentNode", remote_side=[id], back_populates="children")
    children = relationship("DocumentNode", back_populates="parent", cascade="all, delete-orphan")
    
    # Selection association
    selections = relationship("Selection", secondary="selection_nodes", back_populates="nodes")
