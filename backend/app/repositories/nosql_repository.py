import os
import json
from typing import List, Dict, Any, Optional
from backend.app.core.config import settings

class NoSQLRepository:
    def __init__(self, storage_dir: str = settings.QA_STORAGE_DIR):
        self.storage_dir = storage_dir
        os.makedirs(self.storage_dir, exist_ok=True)

    def _get_file_path(self, selection_id: str) -> str:
        return os.path.join(self.storage_dir, f"{selection_id}.json")

    def save_qa_cases(self, selection_id: str, qa_cases: List[Dict[str, Any]]) -> None:
        file_path = self._get_file_path(selection_id)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(qa_cases, f, ensure_ascii=False, indent=4)

    def get_qa_cases(self, selection_id: str) -> Optional[List[Dict[str, Any]]]:
        file_path = self._get_file_path(selection_id)
        if not os.path.exists(file_path):
            return None
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def delete_qa_cases(self, selection_id: str) -> bool:
        file_path = self._get_file_path(selection_id)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                return True
            except OSError:
                return False
        return False
