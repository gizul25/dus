from datetime import datetime, timezone
import os
import random
import threading
from pymongo import MongoClient

import itertools
import threading
import time
import sys

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db_name = os.environ["DBNAME"]
db = mongo_client[db_name]

now = datetime.now(timezone.utc)
desks = list(db["desks"].find())


def animate() -> None:
    for c in itertools.cycle(["⢿", "⣻", "⣽", "⣾", "⣷", "⣯", "⣟", "⡿"]):
        sys.stdout.write('\r\033[93m' + c + '\033[0m Spam ctrl + c to stop simulation')
        sys.stdout.flush()
        time.sleep(0.1)


def seed() -> None:
    env_list: list[dict] = []
    for desk in desks:
        data: dict = {
            "desk_id": desk["_id"],
            "timestamp": now,
            "light": 0.50 + random.random() * 0.5,
            "humidity": 75 + round(random.random() * 25),
            "temperature": 16 + round(random.random() * 8),
        }
        env_list.append(data)
    db["env_data"].insert_many(env_list)
    time.sleep(5)
    seed()
    

def main() -> None:
    threading.Thread(target=animate).start()
    seed()

main()

