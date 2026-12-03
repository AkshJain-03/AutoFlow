from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field
from shared.constants import TriggerType, ActionType


class TriggerConfigSchema(BaseModel):
    time: Optional[str] = Field(None, description="HH:MM format")
    day_of_week: Optional[str] = Field(None, description="monday, tuesday, etc.")
    day_of_month: Optional[int] = Field(None, ge=1, le=31)
    specific_datetime: Optional[str] = Field(None, description="ISO datetime format")


class ActionSchema(BaseModel):
    action_type: ActionType
    params: Dict[str, Any] = Field(default_factory=dict)
    order: Optional[int] = 0


class WorkflowActionResponse(BaseModel):
    id: int
    order: int
    action_type: str
    params: Dict[str, Any]

    model_config = ConfigDict(from_attributes=True)


class WorkflowCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: TriggerType
    trigger_config: Optional[Dict[str, Any]] = None
    actions: List[ActionSchema] = Field(..., min_length=1)


class WorkflowUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    trigger_type: Optional[TriggerType] = None
    trigger_config: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    actions: Optional[List[ActionSchema]] = None


class WorkflowResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str] = None
    trigger_type: str
    trigger_config: Optional[Dict[str, Any]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    actions: List[WorkflowActionResponse] = []

    model_config = ConfigDict(from_attributes=True)


class WorkflowListResponse(BaseModel):
    items: List[WorkflowResponse]
    total: int
    page: int
    page_size: int
