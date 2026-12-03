from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class PromptRequest(BaseModel):
    prompt: str = Field(..., min_length=5, max_length=2000, description="Natural language prompt description")
    model: Optional[str] = Field(None, description="Optional Ollama model override e.g. llama3, mistral, qwen")


class PromptResponse(BaseModel):
    original_prompt: str
    model_used: str
    parsed_workflow: Dict[str, Any]
    is_valid: bool
    validation_errors: List[str] = []


class PromptHistoryResponse(BaseModel):
    id: int
    user_id: int
    prompt_text: str
    model_used: str
    parsed_json: Optional[Dict[str, Any]] = None
    is_valid: bool
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PromptHistoryListResponse(BaseModel):
    items: List[PromptHistoryResponse]
    total: int
    page: int
    page_size: int
