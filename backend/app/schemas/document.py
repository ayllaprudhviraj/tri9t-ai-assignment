from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    version_str: str
    file_name: Optional[str]
    parsed_at: datetime

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str]
    created_at: datetime
    versions: List[DocumentVersionResponse] = []
