import asyncio
import logging
from datetime import datetime, timezone

from ..task_handler import TaskHandler

logger = logging.getLogger(__name__)


async def cancel_and_wait(task):
    task.cancel()
    try:
        return await task
    except asyncio.CancelledError:
        pass


class TimerInstance:
    def __init__(self, on_triggered):
        self.tasks = {}
        self.on_triggered = on_triggered

    def timer_create(self, task_handler: TaskHandler, id, timestamp: datetime):
        # Not sure about asyncio semantics, but hopefully task doesn't get triggered before getting assigned to `self.tasks`
        # TODO: test how error handling propagates from the task
        self.tasks[id] = task_handler.create_task(self._timer_fn(id, timestamp))
        logger.debug(f"Timer {id} created")

    async def _timer_fn(self, id, timestamp: datetime):
        logger.debug(
            f"_timer_fn {id} called {timestamp}, {type(timestamp)}, {datetime.now(timezone.utc)}"
        )
        timedelta = timestamp - datetime.now(timezone.utc)
        delta_s = timedelta.total_seconds()
        if delta_s <= 0:
            logger.info(f"Timer {id} triggered immediately")
            await self._on_timeout(id)
            return

        logger.info(f"Timer {id} started ({delta_s} s)")
        await asyncio.sleep(delta_s)
        logger.info(f"Timer {id} done")
        await self._on_timeout(id)

    async def _on_timeout(self, id):
        self.timer_delete(id)
        await self.on_triggered(id)

    async def cleanup(self):
        for id in self.tasks:
            task = self.tasks[id]
            logger.info(f"cancelling task {id}")
            await cancel_and_wait(task)

    def timer_delete(self, id):
        if id in self.tasks:
            # It is a bit problematic, because it is called from a task, and cancelling task would stop deletion too
            # Technically just deleting task from dict will not affect much, but at least it will prevent it from triggering Kafka event,
            # as this is called either from REST API or later called to `on_triggered`.
            del self.tasks[id]
