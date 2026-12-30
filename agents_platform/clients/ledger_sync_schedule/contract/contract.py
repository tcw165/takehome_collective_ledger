"""Stable Ledgerly sync Schedule identity and tick spec."""

from datetime import timedelta
from typing import Final, Literal

SCHEDULE_ID: Final[Literal["ledgerly-sync"]] = "ledgerly-sync"
TASK_QUEUE: Final[Literal["ledgerly_sync"]] = "ledgerly_sync"
WORKFLOW_NAME: Final[Literal["LedgerlySyncWorkflow"]] = "LedgerlySyncWorkflow"
WORKFLOW_ID: Final[Literal["ledgerly-sync-workflow"]] = "ledgerly-sync-workflow"
INTERVAL: Final[timedelta] = timedelta(seconds=30)
