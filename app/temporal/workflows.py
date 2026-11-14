from dataclasses import dataclass
from datetime import timedelta
from temporalio import workflow


@dataclass
class OrganizationCallInput:
    org_id: int
    agent: str
    patient_scope: str
    timezone: str
    call_spacing_seconds: int


@workflow.defn
class OrganizationCallWorkflow:
    @workflow.run
    async def run(self, data: OrganizationCallInput) -> dict:
        patient_ids = await workflow.execute_activity(
            "load_eligible_patients",
            data,
            start_to_close_timeout=timedelta(minutes=2),
        )
        succeeded = failed = 0
        for index, patient_id in enumerate(patient_ids):
            result = await workflow.execute_activity(
                "initiate_scheduled_call",
                {"org_id": data.org_id, "patient_id": patient_id, "agent": data.agent},
                start_to_close_timeout=timedelta(minutes=1),
            )
            if result.get("success"):
                succeeded += 1
            else:
                failed += 1
            if index < len(patient_ids) - 1 and data.call_spacing_seconds:
                await workflow.sleep(data.call_spacing_seconds)
        return {"total": len(patient_ids), "succeeded": succeeded, "failed": failed}
