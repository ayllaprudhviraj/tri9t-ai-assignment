import difflib
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from backend.app.repositories.document_repository import DocumentVersionRepository
from backend.app.repositories.node_repository import DocumentNodeRepository
from backend.app.services.selection_service import SelectionService

class StalenessService:
    def __init__(self, db: Session):
        self.db = db
        self.selection_service = SelectionService(db)
        self.version_repo = DocumentVersionRepository(db)
        self.node_repo = DocumentNodeRepository(db)

    def generate_text_diff(self, text1: str, text2: str) -> str:
        """Generates a lightweight unified diff between two text blocks."""
        lines1 = text1.splitlines()
        lines2 = text2.splitlines()
        diff = difflib.unified_diff(
            lines1,
            lines2,
            fromfile="Original (Selection)",
            tofile="Latest Version",
            lineterm=""
        )
        return "\n".join(list(diff))

    def check_staleness(self, selection_id: str) -> Dict[str, Any]:
        """
        Compares selection nodes with their matched counterparts in the latest version.
        Detects if content hashes differ or sections have been deleted.
        """
        # 1. Load Selection details and its nodes
        selection = self.selection_service.get_selection(selection_id)
        document_id = selection.document_id
        
        # 2. Identify the latest version parsed for this document
        versions = self.version_repo.get_versions_by_document(document_id)
        if not versions:
            return {
                "selection_id": selection_id,
                "is_stale": False,
                "details": [],
                "message": "No versions found for the document."
            }
            
        latest_version = versions[0]  # Ordered by parsed_at DESC
        latest_version_id = latest_version.id
        latest_version_str = latest_version.version_str

        # If selection version matches latest version, nothing can be stale
        if selection.version_str == latest_version_str:
            return {
                "selection_id": selection_id,
                "selection_version": selection.version_str,
                "latest_version": latest_version_str,
                "is_stale": False,
                "details": []
            }

        stale_nodes = []
        is_selection_stale = False

        # 3. Check each node in the selection
        for sel_node in selection.nodes:
            # Skip checking nodes that were already deleted in the selection's own version
            if sel_node.change_status == "deleted":
                continue
                
            # Find the node's counterpart in the latest version by its path
            latest_node = self.node_repo.get_by_path(
                document_id=document_id,
                version_id=latest_version_id,
                path=sel_node.path
            )

            node_stale = False
            reason = "Up to date"
            diff_summary = ""
            new_hash = sel_node.content_hash

            if not latest_node or latest_node.change_status == "deleted":
                node_stale = True
                is_selection_stale = True
                reason = f"Section '{sel_node.heading}' was deleted in version {latest_version_str}."
                new_hash = ""
                diff_summary = self.generate_text_diff(sel_node.body, "")
            elif sel_node.content_hash != latest_node.content_hash:
                node_stale = True
                is_selection_stale = True
                reason = f"Content in section '{sel_node.heading}' was modified in version {latest_version_str}."
                new_hash = latest_node.content_hash
                diff_summary = self.generate_text_diff(sel_node.body, latest_node.body)

            # Record details for the node
            node_detail = {
                "node_id": sel_node.id,
                "heading": sel_node.heading,
                "path": sel_node.path,
                "status": "stale" if node_stale else "up_to_date",
                "old_hash": sel_node.content_hash,
                "new_hash": new_hash,
                "reason": reason,
                "diff_summary": diff_summary
            }
            
            if node_stale:
                stale_nodes.append(node_detail)

        return {
            "selection_id": selection_id,
            "selection_version": selection.version_str,
            "latest_version": latest_version_str,
            "is_stale": is_selection_stale,
            "stale_nodes": stale_nodes
        }
