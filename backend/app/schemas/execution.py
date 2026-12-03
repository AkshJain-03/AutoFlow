from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class ExecutionResponse(BaseModel):
    id: int
    workflow_id: int
    status: str
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    log: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExecutionListResponse(BaseModel):
    items: List[ExecutionResponse]
    total: int
    page: int
    page_size: int
