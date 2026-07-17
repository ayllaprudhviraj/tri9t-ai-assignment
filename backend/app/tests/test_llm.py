import unittest
from unittest.mock import MagicMock, patch
from backend.app.services.llm_service import LLMService
from backend.app.core.exceptions import LLMGenerationException

class TestLLMService(unittest.TestCase):
    def setUp(self):
        self.db = MagicMock()
        
        # Mock Selection and Nodes
        self.mock_node = MagicMock()
        self.mock_node.heading = "1. Device Overview"
        self.mock_node.body = "This is a body text."
        self.mock_node.path = "/1. Device Overview"
        
        self.mock_selection = MagicMock()
        self.mock_selection.nodes = [self.mock_node]
        
        # Patch SelectionService inside LLMService initialization
        self.selection_patcher = patch("backend.app.services.llm_service.SelectionService")
        self.mock_selection_service_class = self.selection_patcher.start()
        self.mock_selection_service = self.mock_selection_service_class.return_value
        self.mock_selection_service.get_selection.return_value = self.mock_selection
        
        # Patch NoSQLRepository inside LLMService initialization
        self.nosql_patcher = patch("backend.app.services.llm_service.NoSQLRepository")
        self.mock_nosql_repo_class = self.nosql_patcher.start()
        self.mock_nosql_repo = self.mock_nosql_repo_class.return_value
        self.mock_nosql_repo.get_qa_cases.return_value = None
        
        self.llm_service = LLMService(self.db)

    def tearDown(self):
        self.selection_patcher.stop()
        self.nosql_patcher.stop()

    def test_generate_testcases_success(self):
        # Setup mock return value of _call_gemini (success on first attempt)
        success_json = """{
            "test_cases": [
                {
                    "Title": "Test Title",
                    "Purpose": "Test Purpose",
                    "Steps": ["Step 1", "Step 2"],
                    "ExpectedResult": "Expected Result",
                    "Priority": "High",
                    "RequirementTraceability": "/1. Device Overview"
                }
            ]
        }"""
        
        with patch.object(self.llm_service, "_call_gemini", return_value=success_json) as mock_call:
            result = self.llm_service.generate_testcases_for_selection("sel_123")
            
            # Assertions
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["Title"], "Test Title")
            self.assertEqual(result[0]["Priority"], "High")
            mock_call.assert_called_once()
            self.mock_nosql_repo.save_qa_cases.assert_called_once_with("sel_123", result)

    def test_generate_testcases_retry_success(self):
        # Setup mock responses: first malformed, second correct
        malformed_json = "{ malformed json }!!!"
        success_json = """{
            "test_cases": [
                {
                    "Title": "Corrected Title",
                    "Purpose": "Corrected Purpose",
                    "Steps": ["Step 1"],
                    "ExpectedResult": "Expected Result",
                    "Priority": "Medium",
                    "RequirementTraceability": "/1. Device Overview"
                }
            ]
        }"""
        
        with patch.object(self.llm_service, "_call_gemini", side_effect=[malformed_json, success_json]) as mock_call:
            result = self.llm_service.generate_testcases_for_selection("sel_123")
            
            # Assertions
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0]["Title"], "Corrected Title")
            self.assertEqual(mock_call.call_count, 2)
            self.mock_nosql_repo.save_qa_cases.assert_called_once_with("sel_123", result)

    def test_generate_testcases_failure_limit(self):
        # Setup mock response: always malformed
        malformed_json = "{ malformed json }!!!"
        
        with patch.object(self.llm_service, "_call_gemini", return_value=malformed_json) as mock_call:
            with self.assertRaises(LLMGenerationException):
                self.llm_service.generate_testcases_for_selection("sel_123")
            
            # Verify it retried 3 times
            self.assertEqual(mock_call.call_count, 3)
            self.mock_nosql_repo.save_qa_cases.assert_not_called()

if __name__ == "__main__":
    unittest.main()
