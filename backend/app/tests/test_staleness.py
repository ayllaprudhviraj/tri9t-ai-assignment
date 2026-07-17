import unittest
from unittest.mock import MagicMock, patch
from backend.app.services.staleness_service import StalenessService

class TestStalenessService(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        
        # Patch SelectionService inside StalenessService initialization
        self.selection_patcher = patch("backend.app.services.staleness_service.SelectionService")
        self.mock_selection_service_class = self.selection_patcher.start()
        self.mock_selection_service = self.mock_selection_service_class.return_value
        
        # Patch DocumentVersionRepository inside StalenessService initialization
        self.version_repo_patcher = patch("backend.app.services.staleness_service.DocumentVersionRepository")
        self.mock_version_repo_class = self.version_repo_patcher.start()
        self.mock_version_repo = self.mock_version_repo_class.return_value
        
        # Patch DocumentNodeRepository inside StalenessService initialization
        self.node_repo_patcher = patch("backend.app.services.staleness_service.DocumentNodeRepository")
        self.mock_node_repo_class = self.node_repo_patcher.start()
        self.mock_node_repo = self.mock_node_repo_class.return_value
        
        self.staleness_service = StalenessService(self.db)

    def tearDown(self):
        self.selection_patcher.stop()
        self.version_repo_patcher.stop()
        self.node_repo_patcher.stop()

    def test_check_staleness_no_change(self):
        # Selection on Version 1.0
        mock_node = MagicMock()
        mock_node.id = "node_1"
        mock_node.heading = "1. Device Overview"
        mock_node.body = "This is a body text."
        mock_node.content_hash = "hash_abc"
        mock_node.path = "/1. Device Overview"
        mock_node.change_status = "new"
        
        mock_selection = MagicMock()
        mock_selection.document_id = "doc_1"
        mock_selection.version_str = "1.0"
        mock_selection.nodes = [mock_node]
        self.mock_selection_service.get_selection.return_value = mock_selection
        
        # Latest Version is 2.0
        mock_version_1 = MagicMock()
        mock_version_1.id = "v2_id"
        mock_version_1.version_str = "2.0"
        self.mock_version_repo.get_versions_by_document.return_value = [mock_version_1]
        
        # Latest counterpart is identical
        mock_latest_node = MagicMock()
        mock_latest_node.content_hash = "hash_abc"
        mock_latest_node.change_status = "same"
        mock_latest_node.body = "This is a body text."
        self.mock_node_repo.get_by_path.return_value = mock_latest_node
        
        result = self.staleness_service.check_staleness("sel_123")
        self.assertFalse(result["is_stale"])
        self.assertEqual(len(result["stale_nodes"]), 0)

    def test_check_staleness_modified(self):
        # Selection on Version 1.0
        mock_node = MagicMock()
        mock_node.id = "node_1"
        mock_node.heading = "1. Device Overview"
        mock_node.body = "This is a body text."
        mock_node.content_hash = "hash_abc"
        mock_node.path = "/1. Device Overview"
        mock_node.change_status = "new"
        
        mock_selection = MagicMock()
        mock_selection.document_id = "doc_1"
        mock_selection.version_str = "1.0"
        mock_selection.nodes = [mock_node]
        self.mock_selection_service.get_selection.return_value = mock_selection
        
        # Latest Version is 2.0
        mock_version_1 = MagicMock()
        mock_version_1.id = "v2_id"
        mock_version_1.version_str = "2.0"
        self.mock_version_repo.get_versions_by_document.return_value = [mock_version_1]
        
        # Latest counterpart has changed body
        mock_latest_node = MagicMock()
        mock_latest_node.content_hash = "hash_xyz"
        mock_latest_node.change_status = "changed"
        mock_latest_node.body = "This is a modified body text."
        self.mock_node_repo.get_by_path.return_value = mock_latest_node
        
        result = self.staleness_service.check_staleness("sel_123")
        
        self.assertTrue(result["is_stale"])
        self.assertEqual(len(result["stale_nodes"]), 1)
        self.assertEqual(result["stale_nodes"][0]["old_hash"], "hash_abc")
        self.assertEqual(result["stale_nodes"][0]["new_hash"], "hash_xyz")
        self.assertIn("modified", result["stale_nodes"][0]["reason"])
        self.assertIn("-This is a body text.", result["stale_nodes"][0]["diff_summary"])
        self.assertIn("+This is a modified body text.", result["stale_nodes"][0]["diff_summary"])

    def test_check_staleness_deleted(self):
        # Selection on Version 1.0
        mock_node = MagicMock()
        mock_node.id = "node_1"
        mock_node.heading = "1. Device Overview"
        mock_node.body = "This is a body text."
        mock_node.content_hash = "hash_abc"
        mock_node.path = "/1. Device Overview"
        mock_node.change_status = "new"
        
        mock_selection = MagicMock()
        mock_selection.document_id = "doc_1"
        mock_selection.version_str = "1.0"
        mock_selection.nodes = [mock_node]
        self.mock_selection_service.get_selection.return_value = mock_selection
        
        # Latest Version is 2.0
        mock_version_1 = MagicMock()
        mock_version_1.id = "v2_id"
        mock_version_1.version_str = "2.0"
        self.mock_version_repo.get_versions_by_document.return_value = [mock_version_1]
        
        # Latest counterpart is marked deleted (or None)
        mock_latest_node = MagicMock()
        mock_latest_node.change_status = "deleted"
        mock_latest_node.body = ""
        self.mock_node_repo.get_by_path.return_value = mock_latest_node
        
        result = self.staleness_service.check_staleness("sel_123")
        
        self.assertTrue(result["is_stale"])
        self.assertEqual(len(result["stale_nodes"]), 1)
        self.assertEqual(result["stale_nodes"][0]["new_hash"], "")
        self.assertIn("deleted", result["stale_nodes"][0]["reason"])
        self.assertIn("-This is a body text.", result["stale_nodes"][0]["diff_summary"])

if __name__ == "__main__":
    unittest.main()
