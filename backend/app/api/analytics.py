from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, case

from app.database import get_db
from app.models.user import User
from app.models.workflow import Workflow
from app.models.execution import Execution
from app.models.prompt_history import PromptHistory
from app.middleware.auth_middleware import get_current_user
from shared.constants import ExecutionStatus

router = APIRouter()


@router.get("/overview")
async def get_analytics_overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # --- Workflow Stats ---
    wf_result = await db.execute(
        select(func.count(Workflow.id)).where(Workflow.user_id == current_user.id)
    )
    total_workflows = wf_result.scalar_one()

    active_wf_result = await db.execute(
        select(func.count(Workflow.id)).where(
            Workflow.user_id == current_user.id,
            Workflow.is_active == True
        )
    )
    active_workflows = active_wf_result.scalar_one()

    # --- Trigger Breakdown ---
    trigger_result = await db.execute(
        select(Workflow.trigger_type, func.count(Workflow.id))
        .where(Workflow.user_id == current_user.id)
        .group_by(Workflow.trigger_type)
    )
    trigger_breakdown = {row[0]: row[1] for row in trigger_result.all()}

    # --- Execution Stats ---
    user_workflow_ids = select(Workflow.id).where(Workflow.user_id == current_user.id)

    exec_total_result = await db.execute(
        select(func.count(Execution.id)).where(
            Execution.workflow_id.in_(user_workflow_ids)
        )
    )
    total_executions = exec_total_result.scalar_one()

    exec_status_result = await db.execute(
        select(Execution.status, func.count(Execution.id))
        .where(Execution.workflow_id.in_(user_workflow_ids))
        .group_by(Execution.status)
    )
    execution_by_status = {row[0]: row[1] for row in exec_status_result.all()}

    success_count = execution_by_status.get(ExecutionStatus.SUCCESS.value, 0)
    failed_count = execution_by_status.get(ExecutionStatus.FAILED.value, 0)
    success_rate = round((success_count / total_executions) * 100, 1) if total_executions > 0 else 0

    # --- Recent Executions (last 10) ---
    recent_exec_result = await db.execute(
        select(
            Execution.id,
            Execution.workflow_id,
            Execution.status,
            Execution.started_at,
            Execution.finished_at,
            Execution.created_at
        )
        .where(Execution.workflow_id.in_(user_workflow_ids))
        .order_by(Execution.created_at.desc())
        .limit(10)
    )
    recent_executions = []
    for row in recent_exec_result.all():
        duration = None
        if row.started_at and row.finished_at:
            duration = round((row.finished_at - row.started_at).total_seconds(), 2)
        recent_executions.append({
            "id": row.id,
            "workflow_id": row.workflow_id,
            "status": row.status,
            "started_at": row.started_at.isoformat() if row.started_at else None,
            "finished_at": row.finished_at.isoformat() if row.finished_at else None,
            "duration_seconds": duration,
            "created_at": row.created_at.isoformat() if row.created_at else None
        })

    # --- Prompt History Stats ---
    prompt_total_result = await db.execute(
        select(func.count(PromptHistory.id)).where(PromptHistory.user_id == current_user.id)
    )
    total_prompts = prompt_total_result.scalar_one()

    prompt_valid_result = await db.execute(
        select(func.count(PromptHistory.id)).where(
            PromptHistory.user_id == current_user.id,
            PromptHistory.is_valid == True
        )
    )
    valid_prompts = prompt_valid_result.scalar_one()

    # --- Action Usage ---
    from app.models.workflow import WorkflowAction
    action_result = await db.execute(
        select(WorkflowAction.action_type, func.count(WorkflowAction.id))
        .where(WorkflowAction.workflow_id.in_(user_workflow_ids))
        .group_by(WorkflowAction.action_type)
        .order_by(func.count(WorkflowAction.id).desc())
        .limit(10)
    )
    top_actions = {row[0]: row[1] for row in action_result.all()}

    return {
        "workflows": {
            "total": total_workflows,
            "active": active_workflows,
            "inactive": total_workflows - active_workflows,
            "trigger_breakdown": trigger_breakdown
        },
        "executions": {
            "total": total_executions,
            "by_status": execution_by_status,
            "success_rate": success_rate,
            "recent": recent_executions
        },
        "prompts": {
            "total_parsed": total_prompts,
            "valid_parsed": valid_prompts,
            "parse_success_rate": round((valid_prompts / total_prompts) * 100, 1) if total_prompts > 0 else 0
        },
        "top_actions": top_actions
    }
