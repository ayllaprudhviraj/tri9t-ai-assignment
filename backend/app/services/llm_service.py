import json
import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session
import google.generativeai as genai
from pydantic import ValidationError
from backend.app.core.config import settings
from backend.app.core.exceptions import LLMGenerationException
from backend.app.repositories.nosql_repository import NoSQLRepository
from backend.app.services.selection_service import SelectionService
from backend.app.prompts.qa_prompts import get_qa_prompt, get_retry_prompt
from backend.app.schemas.qa import QAList

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, db: Session):
        self.db = db
        self.selection_service = SelectionService(db)
        self.nosql_repo = NoSQLRepository()
        self.api_key = settings.GEMINI_API_KEY
        if self.api_key:
            genai.configure(api_key=self.api_key)
            
    def _call_gemini(self, prompt: str) -> str:
        """Invokes the Google Gemini API to generate structured content."""
        if not self.api_key:
            raise LLMGenerationException("GEMINI_API_KEY is not configured in the environment.")
        try:
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            # Enforce structured JSON response
            response = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            return response.text.strip()
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            raise LLMGenerationException(f"Gemini API error: {e}")

    def generate_testcases_for_selection(self, selection_id: str) -> List[Dict[str, Any]]:
        """
        Loads the selected nodes, reconstructs the text flow, 
        prompts Gemini, validates structured output, and stores it in NoSQL JSON storage.
        Includes self-correcting retry logic for malformed schema returns.
        """
        # Load selection details and linked nodes
        selection = self.selection_service.get_selection(selection_id)
        
        # Sort nodes hierarchically by their materialized paths
        sorted_nodes = sorted(selection.nodes, key=lambda n: n.path)
        
        # Reconstruct selected text flow
        text_parts = []
        for node in sorted_nodes:
            text_parts.append(f"Heading: {node.heading}")
            text_parts.append(f"Content:\n{node.body}\n")
        selected_text = "\n".join(text_parts).strip()
        
        if not selected_text:
            raise ValueError("The selected nodes do not contain any text.")
            
        original_prompt = get_qa_prompt(selected_text)
        current_prompt = original_prompt
        
        last_output = ""
        last_error = ""
        
        # Self-correcting retry loop: 3 attempts
        for attempt in range(1, 4):
            try:
                output_str = self._call_gemini(current_prompt)
                last_output = output_str
                
                # Parse JSON response
                data = json.loads(output_str)
                # Validate against Pydantic V2 schema
                validated_qa = QAList.model_validate(data)
                
                # Success! Convert to dictionary format
                cases_dict = [case.model_dump() for case in validated_qa.test_cases]
                
                # Save to file-based NoSQL storage
                self.nosql_repo.save_qa_cases(selection_id, cases_dict)
                return cases_dict
                
            except (json.JSONDecodeError, ValidationError, Exception) as e:
                last_error = str(e)
                logger.warning(f"LLM attempt {attempt} failed validation: {last_error}")
                # Update prompt with error details for self-correction
                current_prompt = get_retry_prompt(original_prompt, last_output, last_error)
                
        raise LLMGenerationException(
            f"Failed to generate structured test cases after 3 attempts. "
            f"Last Error: {last_error}. Last Output: {last_output}"
        )

    def get_testcases(self, selection_id: str) -> List[Dict[str, Any]]:
        """Retrieves generated QA test cases from JSON NoSQL storage."""
        cases = self.nosql_repo.get_qa_cases(selection_id)
        if cases is None:
            # Return empty list if cases haven't been generated yet
            return []
        return cases
