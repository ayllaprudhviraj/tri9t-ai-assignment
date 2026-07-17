from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.core.exceptions import SelectionNotFoundException, NodeNotFoundException
from backend.app.models.selection import Selection
from backend.app.repositories.selection_repository import SelectionRepository
from backend.app.repositories.node_repository import DocumentNodeRepository

class SelectionService:
    def __init__(self, db: Session):
        self.db = db
        self.selection_repo = SelectionRepository(db)
        self.node_repo = DocumentNodeRepository(db)

    def create_selection(
        self,
        name: str,
        document_id: str,
        version_str: str,
        node_ids: List[str]
    ) -> Selection:
        """
        Creates an immutable selection of document nodes for a specific document version.
        Validates that all nodes belong to the specified document and version.
        """
        # Load and validate nodes
        nodes = []
        for nid in node_ids:
            node = self.node_repo.get(nid)
            if not node:
                raise NodeNotFoundException(f"Document node with ID '{nid}' not found.")
                
            # Verify node aligns with specified document and version
            if node.document_id != document_id or node.version != version_str:
                raise ValueError(
                    f"Node '{node.heading}' (ID: {nid}) does not belong to "
                    f"document '{document_id}' or version '{version_str}'."
                )
                
            if node.change_status == "deleted":
                raise ValueError(f"Cannot select a deleted node '{node.heading}'.")
                
            nodes.append(node)

        # Create named Selection
        selection = Selection(
            name=name,
            document_id=document_id,
            version_str=version_str
        )
        
        # Link selected nodes (SQLAlchemy handles relationship insertion in selection_nodes)
        selection.nodes = nodes

        # Save to database
        return self.selection_repo.create(selection)

    def get_selection(self, selection_id: str) -> Selection:
        """Retrieves selection details and its linked nodes, raising Exception if not found."""
        selection = self.selection_repo.get_with_nodes(selection_id)
        if not selection:
            raise SelectionNotFoundException(f"Selection with ID '{selection_id}' not found.")
        return selection
