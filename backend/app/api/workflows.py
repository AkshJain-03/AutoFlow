from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, delete
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.user import User
from app.models.workflow import Workflow, WorkflowAction
from app.schemas.workflow import (
    WorkflowCreate,
    WorkflowUpdate,
    WorkflowResponse,
    WorkflowListResponse
)
from app.schemas.execution import ExecutionResponse
from app.engine.executor import WorkflowExecutor
from app.scheduler import workflow_scheduler
from app.middleware.auth_middleware import get_current_user

router = APIRouter()


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    workflow_in: WorkflowCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    new_workflow = Workflow(
        user_id=current_user.id,
        title=workflow_in.title,
        description=workflow_in.description,
        trigger_type=workflow_in.trigger_type.value,
        trigger_config=workflow_in.trigger_config,
        is_active=True
    )
    db.add(new_workflow)
    await db.flush()

    for idx, act in enumerate(workflow_in.actions):
        action_row = WorkflowAction(
            workflow_id=new_workflow.id,
            order=act.order if act.order is not None else idx,
            action_type=act.action_type.value,
            params=act.params
        )
        db.add(action_row)

    await db.commit()

    # Re-fetch with actions relationship loaded
    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == new_workflow.id)
    )
    fetched_wf = result.scalars().first()
    workflow_scheduler.schedule_workflow(fetched_wf)
    return fetched_wf


@router.get("", response_model=WorkflowListResponse)
async def list_workflows(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    trigger_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Workflow).where(Workflow.user_id == current_user.id)

    if trigger_type:
        query = query.where(Workflow.trigger_type == trigger_type)
    if is_active is not None:
        query = query.where(Workflow.is_active == is_active)
    if search:
        query = query.where(Workflow.title.ilike(f"%{search}%"))

    # Count total matching items
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Execute paginated query
    offset = (page - 1) * page_size
    paginated_query = (
        query
        .options(selectinload(Workflow.actions))
        .order_by(Workflow.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(paginated_query)
    items = result.scalars().all()

    return WorkflowListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(
    workflow_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    workflow = result.scalars().first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )
    return workflow


@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int,
    workflow_in: WorkflowCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    workflow = result.scalars().first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    workflow.title = workflow_in.title
    workflow.description = workflow_in.description
    workflow.trigger_type = workflow_in.trigger_type.value
    workflow.trigger_config = workflow_in.trigger_config

    # Replace actions
    await db.execute(delete(WorkflowAction).where(WorkflowAction.workflow_id == workflow.id))

    for idx, act in enumerate(workflow_in.actions):
        action_row = WorkflowAction(
            workflow_id=workflow.id,
            order=act.order if act.order is not None else idx,
            action_type=act.action_type.value,
            params=act.params
        )
        db.add(action_row)

    await db.commit()
    await db.refresh(workflow)

    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id)
    )
    updated_wf = result.scalars().first()
    workflow_scheduler.schedule_workflow(updated_wf)
    return updated_wf


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def partial_update_workflow(
    workflow_id: int,
    workflow_in: WorkflowUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    workflow = result.scalars().first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    if workflow_in.title is not None:
        workflow.title = workflow_in.title
    if workflow_in.description is not None:
        workflow.description = workflow_in.description
    if workflow_in.trigger_type is not None:
        workflow.trigger_type = workflow_in.trigger_type.value
    if workflow_in.trigger_config is not None:
        workflow.trigger_config = workflow_in.trigger_config
    if workflow_in.is_active is not None:
        workflow.is_active = workflow_in.is_active

    if workflow_in.actions is not None:
        await db.execute(delete(WorkflowAction).where(WorkflowAction.workflow_id == workflow.id))

        for idx, act in enumerate(workflow_in.actions):
            action_row = WorkflowAction(
                workflow_id=workflow.id,
                order=act.order if act.order is not None else idx,
                action_type=act.action_type.value,
                params=act.params
            )
            db.add(action_row)

    await db.commit()
    await db.refresh(workflow)

    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id)
    )
    updated_wf = result.scalars().first()
    if not updated_wf.is_active:
        workflow_scheduler.remove_workflow_job(workflow_id)
    else:
        workflow_scheduler.schedule_workflow(updated_wf)
    return updated_wf


@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(
    workflow_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    workflow = result.scalars().first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    workflow_scheduler.remove_workflow_job(workflow_id)
    await db.delete(workflow)
    await db.commit()
    return None


@router.post("/{workflow_id}/execute", response_model=ExecutionResponse)
async def execute_workflow(
    workflow_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Workflow)
        .options(selectinload(Workflow.actions))
        .where(Workflow.id == workflow_id, Workflow.user_id == current_user.id)
    )
    workflow = result.scalars().first()
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workflow not found"
        )

    if not workflow.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot execute an inactive workflow"
        )

    executor = WorkflowExecutor(db)
    execution = await executor.run(workflow)
    return execution
