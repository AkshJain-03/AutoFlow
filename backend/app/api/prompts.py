from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.database import get_db
from app.config import settings
from app.models.user import User
from app.models.prompt_history import PromptHistory
from app.schemas.prompt import (
    PromptRequest,
    PromptResponse,
    PromptHistoryResponse,
    PromptHistoryListResponse
)
from app.services.prompt_service import parse_prompt_to_workflow
from app.services.validator_service import validate_workflow_json
from app.middleware.auth_middleware import get_current_user
from shared.constants import SUPPORTED_OLLAMA_MODELS

router = APIRouter()


@router.post("/parse", response_model=PromptResponse)
async def parse_prompt(
    request_in: PromptRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    model_used = request_in.model or settings.OLLAMA_MODEL

    # 1. Parse prompt via LLM
    parsed_workflow = await parse_prompt_to_workflow(
        user_prompt=request_in.prompt,
        model_name=model_used
    )

    # 2. Validate against JSON Schema
    validation_errors = validate_workflow_json(parsed_workflow)
    is_valid = len(validation_errors) == 0

    # 3. Log to PromptHistory
    history_entry = PromptHistory(
        user_id=current_user.id,
        prompt_text=request_in.prompt,
        model_used=model_used,
        parsed_json=parsed_workflow,
        is_valid=is_valid,
        error_message="; ".join(validation_errors) if validation_errors else None
    )
    db.add(history_entry)
    await db.commit()

    return PromptResponse(
        original_prompt=request_in.prompt,
        model_used=model_used,
        parsed_workflow=parsed_workflow,
        is_valid=is_valid,
        validation_errors=validation_errors
    )


@router.get("/history", response_model=PromptHistoryListResponse)
async def get_prompt_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(PromptHistory).where(PromptHistory.user_id == current_user.id)

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (page - 1) * page_size
    paginated_query = (
        query
        .order_by(PromptHistory.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(paginated_query)
    items = result.scalars().all()

    return PromptHistoryListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/models")
async def list_models(current_user: User = Depends(get_current_user)):
    return {
        "default_model": settings.OLLAMA_MODEL,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "supported_models": SUPPORTED_OLLAMA_MODELS
    }
