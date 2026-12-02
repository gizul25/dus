from pymongo import Database

def does_timestamp_belongs_to(timestamp: Timestamp, instance_id: int, instance_count: int) -> bool:
        timestamp_instance_id = get_timestamp_instance_id(timestamp, instance_count)
        return timestamp_instance_id == instance_id

def get_timestamp_instance_id(timestamp: Timestamp, instance_count: int) -> int:
        return int(timestamp) % instance_count

class TimerEntity(BaseModel):
    id: str = Field(default_factory=uuid.uuid4, alias="_id")
    trigger_timestamp: str = Field(...)
    triggered: bool = Field(...)

# Fully responsible for timers which hash to specified instance_id. It also fully controls the database for those timestamps.
# If there are inconsistent states where no instances own a timer, or if more instances more timers, it might cause issues. there is some resiliency over duplicate timers, but none for abandoned timers, so it is better to register timers to more instances on the edge cases.
class TimerInstance:
    def __init__(db: Database, instance_id: int, instance_count: int):
        self.instance_id = instance_id
        self.instance_count = instance_count
        self.timers = {}
        self.db = db
    
    def add_timer_db(self, id, timestamp):
        
        self.add_timer_nodb(id, timestamp)

    def add_timer_nodb(self, id, timestamp):
        self.timers[id] = timestamp
    
    def _remove_timer(self, id):
        pass
    
    def on_rescale(self):
        pass

    def on_init(self):
        pass
    
    def on_timer_triggered(self, id):
        # validate if timer already triggered before by another instance
        pass
    
class Timer
    