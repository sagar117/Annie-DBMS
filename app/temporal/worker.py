import asyncio
from concurrent.futures import ThreadPoolExecutor
from temporalio.worker import Worker
from app.temporal.client import get_temporal_client, TASK_QUEUE
from app.temporal.workflows import OrganizationCallWorkflow
from app.temporal.activities import load_eligible_patients, initiate_scheduled_call


async def main():
    client = await get_temporal_client()
    worker = Worker(client, task_queue=TASK_QUEUE,
                    activity_executor=ThreadPoolExecutor(max_workers=10),
                    workflows=[OrganizationCallWorkflow],
                    activities=[load_eligible_patients, initiate_scheduled_call])
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
