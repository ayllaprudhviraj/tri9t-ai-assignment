import unittest
from unittest.mock import MagicMock
from backend.app.models.node import DocumentNode
from backend.app.services.version_service import VersionService

class TestVersionService(unittest.TestCase):
    def setUp(self):
        # We will mock the database session and repositories
        self.db = MagicMock()
        self.version_service = VersionService(self.db)

    def test_compare_versions(self):
        # Mock V1 nodes (from DB)
        v1_nodes = [
            DocumentNode(
                id="v1_node_1",
                document_id="doc_1",
                version_id="v1",
                version="1.0",
                heading="1. Device Overview",
                heading_level=1,
                parent_id=None,
                body="The CardioTrack CT-200 is a great device.",
                content_hash="hash_1",
                path="/1. Device Overview"
            ),
            DocumentNode(
                id="v1_node_2",
                document_id="doc_1",
                version_id="v1",
                version="1.0",
                heading="1.1 Intended Use",
                heading_level=2,
                parent_id="v1_node_1",
                body="Intended for home use only.",
                content_hash="hash_2",
                path="/1. Device Overview/1.1 Intended Use"
            ),
            DocumentNode(
                id="v1_node_3",
                document_id="doc_1",
                version_id="v1",
                version="1.0",
                heading="2. Specifications",
                heading_level=1,
                parent_id=None,
                body="Old specifications text.",
                content_hash="hash_3",
                path="/2. Specifications"
            ),
            DocumentNode(
                id="v1_node_6",
                document_id="doc_1",
                version_id="v1",
                version="1.0",
                heading="3. Old Info",
                heading_level=1,
                parent_id=None,
                body="This information is obsolete.",
                content_hash="hash_6",
                path="/3. Old Info"
            )
        ]

        # Mock V2 raw parsed nodes (from parser)
        # We will simulate:
        # - "1. Device Overview": Same heading, same path, same content -> 'same'
        # - "1.1 Intended Use": Same heading, same path, changed content -> 'changed'
        # - "1.2 Indications": New node -> 'new'
        # - "3. Old Info": Missing -> 'deleted' (V1 node 6 will be marked deleted)
        # - "2. Specs": Changed heading, same content -> Hash Match -> 'changed' (represents 2. Specifications)
        
        v2_raw_nodes = [
            {
                "id": "v2_node_1",
                "document_id": "doc_1",
                "version_id": "v2",
                "version": "2.0",
                "heading": "1. Device Overview",
                "heading_level": 1,
                "parent_id": None,
                "body": "The CardioTrack CT-200 is a great device.",
                "content_hash": "hash_1",  # Same as V1 Node 1
                "path": "/1. Device Overview"
            },
            {
                "id": "v2_node_2",
                "document_id": "doc_1",
                "version_id": "v2",
                "version": "2.0",
                "heading": "1.1 Intended Use",
                "heading_level": 2,
                "parent_id": "v2_node_1",
                "body": "Intended for home use and clinical use.", # Changed body
                "content_hash": "hash_2_new",
                "path": "/1. Device Overview/1.1 Intended Use"
            },
            {
                "id": "v2_node_4",
                "document_id": "doc_1",
                "version_id": "v2",
                "version": "2.0",
                "heading": "1.2 Indications",
                "heading_level": 2,
                "parent_id": "v2_node_1",
                "body": "No indications or contraindications.",
                "content_hash": "hash_4",
                "path": "/1. Device Overview/1.2 Indications"
            },
            {
                "id": "v2_node_5",
                "document_id": "doc_1",
                "version_id": "v2",
                "version": "2.0",
                "heading": "2. Specs",  # Renamed heading from "2. Specifications"
                "heading_level": 1,
                "parent_id": None,
                "body": "Old specifications text.",  # Same body as V1 Node 3
                "content_hash": "hash_3",  # Same hash
                "path": "/2. Specs"
            }
        ]

        # Call compare_versions
        # We need to mock the history repository add_entry call so it doesn't try to access database
        self.version_service.history_repo.add_entry = MagicMock()

        results = self.version_service.compare_versions(
            v1_nodes=v1_nodes,
            v2_nodes_raw=v2_raw_nodes,
            v2_version_id="v2"
        )

        # Check results
        results_by_heading = {r.heading: r for r in results}
        
        # 1. Device Overview should be 'same'
        self.assertEqual(results_by_heading["1. Device Overview"].change_status, "same")
        
        # 1.1 Intended Use should be 'changed'
        self.assertEqual(results_by_heading["1.1 Intended Use"].change_status, "changed")
        
        # 1.2 Indications should be 'new'
        self.assertEqual(results_by_heading["1.2 Indications"].change_status, "new")
        
        # 2. Specs should be 'changed' (matched by Hash to v1_node_3)
        self.assertEqual(results_by_heading["2. Specs"].change_status, "changed")
        
        # 3. Old Info should be 'deleted' (placeholder created)
        self.assertEqual(results_by_heading["3. Old Info"].change_status, "deleted")
        self.assertEqual(results_by_heading["3. Old Info"].body, "")

if __name__ == "__main__":
    unittest.main()
