import os
from dotenv import load_dotenv
from temporalio.client import Client

load_dotenv()

TASK_QUEUE = os.getenv("TEMPORAL_TASK_QUEUE", "annie-scheduler")


async def get_temporal_client() -> Client:
    return await Client.connect(
        os.getenv("TEMPORAL_ADDRESS", "localhost:7233"),
        namespace=os.getenv("TEMPORAL_NAMESPACE", "default"),
    )
