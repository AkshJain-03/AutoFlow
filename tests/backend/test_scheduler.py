import pytest
from unittest.mock import MagicMock
from app.scheduler.manager import WorkflowScheduler
from shared.constants import TriggerType


@pytest.fixture
async def scheduler_instance():
    s = WorkflowScheduler()
    await s.start()
    yield s
    if s.scheduler.running:
        await s.shutdown()


def create_mock_workflow(wf_id: int, trigger_type: str, config: dict = None, is_active: bool = True):
    wf = MagicMock()
    wf.id = wf_id
    wf.is_active = is_active
    wf.trigger_type = trigger_type
    wf.trigger_config = config or {}
    return wf


def test_scheduler_daily_job_registered(scheduler_instance):
    wf = create_mock_workflow(101, TriggerType.DAILY.value, {"time": "09:30"})
    scheduler_instance.schedule_workflow(wf)

    job = scheduler_instance.scheduler.get_job("workflow_101")
    assert job is not None
    assert job.id == "workflow_101"


def test_scheduler_weekly_job_registered(scheduler_instance):
    wf = create_mock_workflow(102, TriggerType.WEEKLY.value, {"day_of_week": "friday", "time": "18:00"})
    scheduler_instance.schedule_workflow(wf)

    job = scheduler_instance.scheduler.get_job("workflow_102")
    assert job is not None


def test_scheduler_monthly_job_registered(scheduler_instance):
    wf = create_mock_workflow(103, TriggerType.MONTHLY.value, {"day_of_month": 15, "time": "12:00"})
    scheduler_instance.schedule_workflow(wf)

    job = scheduler_instance.scheduler.get_job("workflow_103")
    assert job is not None


def test_scheduler_manual_job_not_registered(scheduler_instance):
    wf = create_mock_workflow(104, TriggerType.MANUAL.value)
    scheduler_instance.schedule_workflow(wf)

    job = scheduler_instance.scheduler.get_job("workflow_104")
    assert job is None


def test_scheduler_job_removed(scheduler_instance):
    wf = create_mock_workflow(105, TriggerType.DAILY.value, {"time": "08:00"})
    scheduler_instance.schedule_workflow(wf)
    assert scheduler_instance.scheduler.get_job("workflow_105") is not None

    scheduler_instance.remove_workflow_job(105)
    assert scheduler_instance.scheduler.get_job("workflow_105") is None


def test_scheduler_inactive_workflow_skipped(scheduler_instance):
    wf = create_mock_workflow(106, TriggerType.DAILY.value, {"time": "10:00"}, is_active=False)
    scheduler_instance.schedule_workflow(wf)

    job = scheduler_instance.scheduler.get_job("workflow_106")
    assert job is None


def test_scheduler_replace_existing_job(scheduler_instance):
    wf1 = create_mock_workflow(107, TriggerType.DAILY.value, {"time": "08:00"})
    scheduler_instance.schedule_workflow(wf1)

    wf2 = create_mock_workflow(107, TriggerType.WEEKLY.value, {"day_of_week": "mon", "time": "10:00"})
    scheduler_instance.schedule_workflow(wf2)

    job = scheduler_instance.scheduler.get_job("workflow_107")
    assert job is not None
