from sqlalchemy.orm import Session
from backend.app.core.exceptions import DuplicateVersionException
from backend.app.models.document import Document, DocumentVersion
from backend.app.models.node import DocumentNode
from backend.app.repositories.document_repository import DocumentRepository, DocumentVersionRepository
from backend.app.repositories.node_repository import DocumentNodeRepository
from backend.app.repositories.history_repository import HashHistoryRepository
from backend.app.parser.pdf_parser import PDFParser
from backend.app.services.version_service import VersionService

class ParserService:
    def __init__(self, db: Session):
        self.db = db
        self.doc_repo = DocumentRepository(db)
        self.version_repo = DocumentVersionRepository(db)
        self.node_repo = DocumentNodeRepository(db)
        self.history_repo = HashHistoryRepository(db)
        self.pdf_parser = PDFParser()
        self.version_service = VersionService(db)

    def parse_and_store_document(
        self,
        file_path: str,
        document_name: str,
        version_str: str,
        file_name: str
    ) -> dict:
        """Parses a document PDF, compares with prior version, and stores node hierarchy."""
        # 1. Retrieve or create Document
        doc = self.doc_repo.get_by_name(document_name)
        if not doc:
            doc = Document(name=document_name, description=f"Technical manual for {document_name}")
            doc = self.doc_repo.create(doc)

        # 2. Check if this version was already parsed
        existing_version = self.version_repo.get_version(doc.id, version_str)
        if existing_version:
            raise DuplicateVersionException(
                f"Version '{version_str}' for document '{document_name}' already exists."
            )

        # 3. Create DocumentVersion record
        version = DocumentVersion(
            document_id=doc.id,
            version_str=version_str,
            file_name=file_name
        )
        version = self.version_repo.create(version)

        # 4. Parse PDF into raw node dicts
        raw_nodes = self.pdf_parser.parse(
            pdf_path=file_path,
            document_id=doc.id,
            version_str=version_str,
            version_id=version.id
        )

        # 5. Fetch prior versions of the same document to find the latest previous version
        versions = self.version_repo.get_versions_by_document(doc.id)
        # Exclude the current new version we just added
        prior_versions = [v for v in versions if v.id != version.id]

        final_nodes = []
        if prior_versions:
            # Find the most recently parsed version before this one
            # The repository returns them ordered by parsed_at DESC
            latest_prior_version = prior_versions[0]
            
            # Fetch all nodes belonging to the prior version
            v1_nodes = self.node_repo.get_by_version(doc.id, latest_prior_version.id)
            
            # Perform version comparison and resolve change statuses (and deleted placeholders)
            final_nodes = self.version_service.compare_versions(
                v1_nodes=v1_nodes,
                v2_nodes_raw=raw_nodes,
                v2_version_id=version.id
            )
        else:
            # First version: all nodes are 'new'
            for rn in raw_nodes:
                node = DocumentNode(
                    id=rn["id"],
                    document_id=rn["document_id"],
                    version_id=rn["version_id"],
                    version=rn["version"],
                    heading=rn["heading"],
                    heading_level=rn["heading_level"],
                    parent_id=rn["parent_id"],
                    body=rn["body"],
                    content_hash=rn["content_hash"],
                    path=rn["path"],
                    change_status="new"
                )
                final_nodes.append(node)
                
                # Add to HashHistory
                self.history_repo.add_entry(
                    node_path=node.path,
                    version_str=node.version,
                    content_hash=node.content_hash
                )

        # 6. Bulk save all nodes
        self.node_repo.bulk_create(final_nodes)

        # Calculate counts by status
        status_counts = {"new": 0, "same": 0, "changed": 0, "deleted": 0}
        for node in final_nodes:
            status_counts[node.change_status] = status_counts.get(node.change_status, 0) + 1

        return {
            "document_id": doc.id,
            "document_name": doc.name,
            "version_id": version.id,
            "version_str": version_str,
            "total_nodes": len(final_nodes),
            "status_breakdown": status_counts,
            "status": "success"
        }
