import difflib
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.models.node import DocumentNode
from backend.app.repositories.node_repository import DocumentNodeRepository
from backend.app.repositories.history_repository import HashHistoryRepository

class VersionService:
    def __init__(self, db: Session):
        self.db = db
        self.node_repo = DocumentNodeRepository(db)
        self.history_repo = HashHistoryRepository(db)

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate string similarity ratio using difflib."""
        return difflib.SequenceMatcher(None, text1, text2).ratio()

    def compare_versions(
        self,
        v1_nodes: List[DocumentNode],
        v2_nodes_raw: List[Dict[str, Any]],
        v2_version_id: str
    ) -> List[DocumentNode]:
        """
        Compare Version 1 nodes with Version 2 nodes.
        Returns a list of DocumentNode objects (including created deleted-placeholders)
        ready to be saved for Version 2.
        """
        matched_v1_ids = set()
        matched_v2_indices = set()
        v2_nodes: List[DocumentNode] = []
        
        # Map to find matching parent ID in V2 for V1 parent
        # v1_node_id -> v2_node_id
        v1_to_v2_id_map = {}

        # Pre-convert raw V2 nodes to DocumentNode models for manipulation
        v2_models = []
        for n in v2_nodes_raw:
            node = DocumentNode(
                id=n["id"],
                document_id=n["document_id"],
                version_id=n["version_id"],
                version=n["version"],
                heading=n["heading"],
                heading_level=n["heading_level"],
                parent_id=n["parent_id"],
                body=n["body"],
                content_hash=n["content_hash"],
                path=n["path"],
                change_status="new"
            )
            v2_models.append(node)

        # ----------------------------------------------------
        # Step 1: Path + Heading Match
        # ----------------------------------------------------
        for idx, v2_node in enumerate(v2_models):
            # Look for exact path match in V1
            v1_match = None
            for v1_node in v1_nodes:
                if v1_node.id not in matched_v1_ids and v1_node.path == v2_node.path:
                    v1_match = v1_node
                    break
            
            if v1_match:
                matched_v1_ids.add(v1_match.id)
                matched_v2_indices.add(idx)
                v1_to_v2_id_map[v1_match.id] = v2_node.id
                
                if v2_node.content_hash == v1_match.content_hash:
                    v2_node.change_status = "same"
                else:
                    v2_node.change_status = "changed"

        # ----------------------------------------------------
        # Step 2: Hash Match (for unmatched V2 nodes)
        # ----------------------------------------------------
        for idx, v2_node in enumerate(v2_models):
            if idx in matched_v2_indices:
                continue
                
            v1_match = None
            for v1_node in v1_nodes:
                if v1_node.id not in matched_v1_ids and v1_node.content_hash == v2_node.content_hash:
                    v1_match = v1_node
                    break
                    
            if v1_match:
                matched_v1_ids.add(v1_match.id)
                matched_v2_indices.add(idx)
                v1_to_v2_id_map[v1_match.id] = v2_node.id
                v2_node.change_status = "changed"  # Heading or path changed, body is identical

        # ----------------------------------------------------
        # Step 3: Fuzzy Match (for unmatched V2 nodes)
        # ----------------------------------------------------
        for idx, v2_node in enumerate(v2_models):
            if idx in matched_v2_indices:
                continue
                
            best_match = None
            best_score = 0.0
            
            for v1_node in v1_nodes:
                if v1_node.id not in matched_v1_ids:
                    # Calculate similarity on heading & body
                    heading_sim = self.calculate_similarity(v1_node.heading, v2_node.heading)
                    body_sim = self.calculate_similarity(v1_node.body, v2_node.body)
                    # Weighted score: 30% heading, 70% body
                    score = (0.3 * heading_sim) + (0.7 * body_sim)
                    
                    if score > best_score:
                        best_score = score
                        best_match = v1_node
            
            if best_match and best_score > 0.7:
                matched_v1_ids.add(best_match.id)
                matched_v2_indices.add(idx)
                v1_to_v2_id_map[best_match.id] = v2_node.id
                v2_node.change_status = "changed"

        # ----------------------------------------------------
        # Step 4: Resolve parent_ids in V2
        # ----------------------------------------------------
        # We need to map parent_ids from the raw parse UUIDs to the correct resolved V2 IDs
        # (This is handled because raw parse generates a tree. But for deleted placeholders
        # we will need resolved parent IDs as well).
        
        # Add all active V2 nodes to our list
        v2_nodes.extend(v2_models)

        # ----------------------------------------------------
        # Step 5: Deleted Nodes
        # ----------------------------------------------------
        # Any V1 node not matched is inserted into V2's tree as a placeholder marked "deleted"
        for v1_node in v1_nodes:
            if v1_node.id not in matched_v1_ids:
                # Find if its parent was mapped to any V2 node
                v2_parent_id = None
                if v1_node.parent_id and v1_node.parent_id in v1_to_v2_id_map:
                    v2_parent_id = v1_to_v2_id_map[v1_node.parent_id]
                
                deleted_node = DocumentNode(
                    id=v1_node.id,  # Preserve the V1 ID for reference
                    document_id=v1_node.document_id,
                    version_id=v2_version_id,
                    version=v2_nodes_raw[0]["version"] if v2_nodes_raw else v1_node.version,
                    heading=v1_node.heading,
                    heading_level=v1_node.heading_level,
                    parent_id=v2_parent_id,
                    body="",  # Empty body for deleted nodes
                    content_hash=v1_node.content_hash,  # Keep old hash for history / comparison
                    path=v1_node.path,
                    change_status="deleted"
                )
                v2_nodes.append(deleted_node)

        # ----------------------------------------------------
        # Step 6: Hash History updates
        # ----------------------------------------------------
        for node in v2_nodes:
            if node.change_status != "deleted":
                self.history_repo.add_entry(
                    node_path=node.path,
                    version_str=node.version,
                    content_hash=node.content_hash
                )

        return v2_nodes
