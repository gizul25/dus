import asyncio
import logging
import traceback

logger = logging.getLogger(__name__)


class TaskHandler:
    def __init__(self):
        self.tasks = set()

    def create_task(self, coro, **kwargs):
        task = asyncio.create_task(coro, **kwargs)
        self.tasks.add(task)

        def on_task_done(task):
            self.tasks.discard(task)
            try:
                res = task.result()
            except Exception as e:
                logger.error(f"Exception while processing task {task}: {e}")
                traceback.print_exception(e)
                return
            
            logger.debug(f"task {task} completed with result {res}")

        task.add_done_callback(on_task_done)
        return task
