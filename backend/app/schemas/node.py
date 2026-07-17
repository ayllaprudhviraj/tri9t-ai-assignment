from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict

class NodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    version_id: str
    version: str
    heading: str
    heading_level: int
    parent_id: Optional[str]
    body: str
    content_hash: str
    change_status: str
    path: str
    created_at: datetime

class NodeDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    heading: str
    body: str
    parent_id: Optional[str]
    children: List[NodeResponse] = []
    content_hash: str
    version: str
    change_status: str
    path: str
