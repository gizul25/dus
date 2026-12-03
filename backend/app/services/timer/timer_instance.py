import asyncio
import datetime as dt
from datetime import datetime

class TimerInstance:
    def __init__(on_triggered):
        self.timers = {}
        self.tasks = {}
        self.on_triggered = on_triggered
    
    def timer_create(self, id, timestamp: datetime):
        self.timers[id] = (timestamp, task)
        self.tasks[id] = asyncio.create_task(self._timer_fn(id, timestamp))

    async def _timer_fn(id, timestamp: datetime, callback):
        timedelta = timestamp - datetime.now(timezone.utc)
        delta_s = timedelta.total_seconds()
        if delta_s <= 0:
            self._on_timeout(id)
            return
        
        print('Timer started')
        await asyncio.sleep(delta_s)
        print('Timer done')
        self._on_timeout(id)
    
    async def _on_timeout(self, id):
        self.timer_delete(id)
        await self.on_triggered(id)

    def timer_delete(self, id):
        if id in self.timers:
            del self.timers[id]
        
        if id in self.tasks:
            del self.tasks[id]
    