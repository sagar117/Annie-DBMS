from datetime import timedelta
from temporalio.client import (
    Schedule, ScheduleActionStartWorkflow, ScheduleOverlapPolicy, SchedulePolicy,
    ScheduleSpec, ScheduleState, ScheduleUpdate,
    ScheduleAlreadyRunningError,
)
from app.temporal.client import get_temporal_client, TASK_QUEUE
from app.temporal.workflows import OrganizationCallInput, OrganizationCallWorkflow


def schedule_id(org_id: int) -> str:
    return f"annie-org-schedule-{org_id}"


def build_schedule(row) -> Schedule:
    hour, minute = (int(part) for part in row.local_time.split(":"))
    days = ",".join(str(day) for day in sorted(int(x) for x in row.days_of_week.split(",")))
    workflow_input = OrganizationCallInput(
        org_id=row.org_id,
        agent=row.agent,
        patient_scope=row.patient_scope,
        timezone=row.timezone,
        call_spacing_seconds=row.call_spacing_seconds,
    )
    return Schedule(
        action=ScheduleActionStartWorkflow(
            OrganizationCallWorkflow.run,
            workflow_input,
            id=f"annie-org-run-{row.org_id}",
            task_queue=TASK_QUEUE,
        ),
        spec=ScheduleSpec(
            cron_expressions=[f"{minute} {hour} * * {days}"],
            time_zone_name=row.timezone,
        ),
        policy=SchedulePolicy(
            overlap=ScheduleOverlapPolicy.SKIP,
            catchup_window=timedelta(minutes=5),
        ),
        state=ScheduleState(paused=not row.enabled),
    )


async def upsert_schedule(row) -> None:
    client = await get_temporal_client()
    schedule = build_schedule(row)
    try:
        await client.create_schedule(schedule_id(row.org_id), schedule)
    except ScheduleAlreadyRunningError:
        handle = client.get_schedule_handle(schedule_id(row.org_id))
        await handle.update(lambda _: ScheduleUpdate(schedule=schedule))


async def trigger_schedule(org_id: int) -> None:
    client = await get_temporal_client()
    await client.get_schedule_handle(schedule_id(org_id)).trigger()


async def get_schedule_status(org_id: int) -> dict:
    client = await get_temporal_client()
    description = await client.get_schedule_handle(schedule_id(org_id)).describe()
    running = [
        {"workflow_id": action.workflow_id, "run_id": action.first_execution_run_id}
        for action in description.info.running_actions
        if hasattr(action, "workflow_id")
    ]
    return {
        "running": bool(running),
        "runs": running,
        "next_run_at": description.info.next_action_times[0].isoformat()
        if description.info.next_action_times else None,
    }


async def stop_running_schedule(org_id: int) -> int:
    client = await get_temporal_client()
    description = await client.get_schedule_handle(schedule_id(org_id)).describe()
    stopped = 0
    for action in description.info.running_actions:
        if hasattr(action, "workflow_id"):
            handle = client.get_workflow_handle(
                action.workflow_id, run_id=action.first_execution_run_id
            )
            await handle.cancel()
            stopped += 1
    return stopped
