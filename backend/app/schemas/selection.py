from datetime import datetime
from typing import List
from pydantic import BaseModel, ConfigDict

class SelectionCreate(BaseModel):
    name: str
    document_id: str
    version_str: str
    node_ids: List[str]

class SelectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    document_id: str
    version_str: str
    created_at: datetime
    node_ids: List[str]
