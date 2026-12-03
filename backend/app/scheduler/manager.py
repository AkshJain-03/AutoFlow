import logging
from datetime import datetime
from typing import Dict, Any, Optional
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database import AsyncSessionLocal
from app.models.workflow import Workflow
from app.engine.executor import WorkflowExecutor
from shared.constants import TriggerType

logger = logging.getLogger("autoflow.scheduler")


async def _scheduled_workflow_runner(workflow_id: int):
    """Async callback function invoked when an APScheduler job fires."""
    logger.info(f"[Scheduler Callback] Triggered job for Workflow ID: {workflow_id}")
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Workflow)
            .options(selectinload(Workflow.actions))
            .where(Workflow.id == workflow_id)
        )
        workflow = result.scalars().first()
        if not workflow or not workflow.is_active:
            logger.warning(f"[Scheduler Callback] Workflow {workflow_id} not found or inactive. Skipping.")
            return

        executor = WorkflowExecutor(db)
        execution = await executor.run(workflow)
        logger.info(f"[Scheduler Callback] Workflow {workflow_id} executed. Status: {execution.status}")


class WorkflowScheduler:
    """
    Singleton manager wrapping APScheduler AsyncIOScheduler.
    Manages active workflow background jobs.
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    async def start(self):
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("[WorkflowScheduler] Started AsyncIOScheduler.")

    async def shutdown(self):
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("[WorkflowScheduler] Shut down AsyncIOScheduler.")

    def _parse_trigger(self, trigger_type: str, config: Optional[Dict[str, Any]]):
        config = config or {}
        time_str = config.get("time", "00:00")
        try:
            hour, minute = map(int, time_str.split(":"))
        except ValueError:
            hour, minute = 0, 0

        if trigger_type == TriggerType.DAILY.value:
            return CronTrigger(hour=hour, minute=minute)

        elif trigger_type == TriggerType.WEEKLY.value:
            day_of_week = config.get("day_of_week", "mon")[:3].lower()
            return CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute)

        elif trigger_type == TriggerType.MONTHLY.value:
            day_of_month = config.get("day_of_month", 1)
            return CronTrigger(day=day_of_month, hour=hour, minute=minute)

        elif trigger_type == TriggerType.SPECIFIC_DATE.value:
            dt_str = config.get("specific_datetime")
            if dt_str:
                try:
                    run_date = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                    return DateTrigger(run_date=run_date)
                except ValueError:
                    pass
            return DateTrigger(run_date=datetime.now())

        return None

    def schedule_workflow(self, workflow: Workflow):
        job_id = f"workflow_{workflow.id}"
        self.remove_workflow_job(workflow.id)

        if not workflow.is_active or workflow.trigger_type == TriggerType.MANUAL.value:
            return

        trigger = self._parse_trigger(workflow.trigger_type, workflow.trigger_config)

        if workflow.trigger_type == TriggerType.ON_STARTUP.value:
            self.scheduler.add_job(
                _scheduled_workflow_runner,
                args=[workflow.id],
                id=job_id,
                replace_existing=True
            )
            logger.info(f"[WorkflowScheduler] Registered on_startup job: {job_id}")
        elif trigger:
            self.scheduler.add_job(
                _scheduled_workflow_runner,
                trigger=trigger,
                args=[workflow.id],
                id=job_id,
                replace_existing=True
            )
            logger.info(f"[WorkflowScheduler] Registered job {job_id} with trigger: {workflow.trigger_type}")

    def remove_workflow_job(self, workflow_id: int):
        job_id = f"workflow_{workflow_id}"
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            logger.info(f"[WorkflowScheduler] Removed job: {job_id}")

    async def sync_all_workflows(self, db: AsyncSession):
        """Fetch all active workflows from DB and register their jobs with APScheduler."""
        result = await db.execute(
            select(Workflow).where(Workflow.is_active == True)
        )
        active_workflows = result.scalars().all()
        synced_count = 0

        for wf in active_workflows:
            if wf.trigger_type != TriggerType.MANUAL.value:
                self.schedule_workflow(wf)
                synced_count += 1

        logger.info(f"[WorkflowScheduler] Synced {synced_count} active scheduled workflow(s).")


workflow_scheduler = WorkflowScheduler()
