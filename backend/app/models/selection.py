import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Table
from sqlalchemy.orm import relationship
from backend.app.database.session import Base

# Join Table for Selection -> DocumentNode (many-to-many)
selection_nodes = Table(
    "selection_nodes",
    Base.metadata,
    Column("selection_id", String(36), ForeignKey("selections.id", ondelete="CASCADE"), primary_key=True),
    Column("node_id", String(36), ForeignKey("document_nodes.id", ondelete="CASCADE"), primary_key=True)
)

class Selection(Base):
    __tablename__ = "selections"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    document_id = Column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    version_str = Column(String(50), nullable=False)  # Version string selection was created from
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="selections")
    nodes = relationship("DocumentNode", secondary=selection_nodes, back_populates="selections")
