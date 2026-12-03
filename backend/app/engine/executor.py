from datetime import datetime, timezone
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workflow import Workflow
from app.models.execution import Execution
from app.engine.dispatcher import dispatch_action
from app.engine.exceptions import ActionExecutionError
from shared.constants import ExecutionStatus


class WorkflowExecutor:
    """
    Core Workflow Execution Engine.
    Runs each WorkflowAction step in order, logs console output, and updates Execution model status.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def run(self, workflow: Workflow) -> Execution:
        execution = Execution(
            workflow_id=workflow.id,
            status=ExecutionStatus.PENDING.value,
            created_at=datetime.now(timezone.utc)
        )
        self.db.add(execution)
        await self.db.flush()

        execution.status = ExecutionStatus.RUNNING.value
        execution.started_at = datetime.now(timezone.utc)

        log_lines: List[str] = [
            f"=== AutoFlow Execution Started for Workflow '{workflow.title}' (ID: {workflow.id}) ===",
            f"Started At: {execution.started_at.isoformat()}",
            f"Total Actions: {len(workflow.actions)}",
            "--------------------------------------------------------------------------------"
        ]

        failed = False
        error_msg = None

        # Execute actions ordered by 'order'
        ordered_actions = sorted(workflow.actions, key=lambda a: a.order)

        for idx, act in enumerate(ordered_actions, 1):
            log_lines.append(f"\n[Step {idx}/{len(ordered_actions)}] Action: {act.action_type}")
            log_lines.append(f"Params: {act.params}")

            try:
                result_log = await dispatch_action(act.action_type, act.params)
                log_lines.append(f"Result: ✓ {result_log}")
            except (ActionExecutionError, Exception) as e:
                failed = True
                error_msg = str(e)
                log_lines.append(f"Result: ✗ FAILED - {error_msg}")
                log_lines.append(f"\nExecution aborted at step {idx} due to failure.")
                break

        execution.finished_at = datetime.now(timezone.utc)
        duration_sec = (execution.finished_at - execution.started_at).total_seconds()

        if failed:
            execution.status = ExecutionStatus.FAILED.value
            execution.error_message = error_msg
            log_lines.append("\n================================================================================")
            log_lines.append(f"=== Execution FAILED after {duration_sec:.2f}s ===")
        else:
            execution.status = ExecutionStatus.SUCCESS.value
            log_lines.append("\n================================================================================")
            log_lines.append(f"=== Execution COMPLETED SUCCESSFULLY in {duration_sec:.2f}s ===")

        execution.log = "\n".join(log_lines)
        await self.db.commit()
        await self.db.refresh(execution)

        return execution
