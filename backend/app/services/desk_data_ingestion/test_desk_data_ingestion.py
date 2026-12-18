from datetime import datetime
import os

from pymongo import MongoClient
import pytest

from .desk_data_ingestion import DeskDataIngestion, DeskDataIngestionIntegration

# Kafka, integration with other modules tested manually

@pytest.fixture
def db():
    with MongoClient(os.environ['MONGODB_URL']) as mongo:
        mongo.drop_database('testdb')
        yield mongo['testdb']

class MockIntegration(DeskDataIngestionIntegration):
    def __init__(self):
        self.timer_id = 0
        self.desks = {
            'test1': 'aa:bb:cc',
            'test2': 'dd:ee:ff'
        }
        self.example_data = {
            "config": {
                "name": "DESK 4486",
                "manufacturer": "Desk-O-Matic Co."
            },
            "state": {
                "position_mm": 958,
                "speed_mms": 0,
                "status": "Collision",
                "isPositionLost": False,
                "isOverloadProtectionUp": False,
                "isOverloadProtectionDown": False,
                "isAntiCollision": True
            },
            "usage": {
                "activationsCounter": 68,
                "sitStandCounter": 16
            },
            "lastErrors": [
                {
                    "time_s": 3669,
                    "errorCode": 93
                },
                {
                    "time_s": 2871,
                    "errorCode": 93
                },
                {
                    "time_s": 2760,
                    "errorCode": 93
                },
                {
                    "time_s": 2635,
                    "errorCode": 93
                },
                {
                    "time_s": 2043,
                    "errorCode": 93
                },
                {
                    "time_s": 1928,
                    "errorCode": 93
                },
                {
                    "time_s": 1806,
                    "errorCode": 93
                },
                {
                    "time_s": 1003,
                    "errorCode": 93
                },
                {
                    "time_s": 869,
                    "errorCode": 93
                },
                {
                    "time_s": 847,
                    "errorCode": 93
                }
            ]
        }
    
    async def create_timer(self, timestamp: datetime):
        self.timer_id += 1
        return str(self.timer_id)
    
    async def get_desk_rest_id(self, desk_id: str):
        return self.desks[desk_id]
    
    async def get_desk_data(self, desk_rest_id: str):
        raise NotImplementedError

@pytest.fixture
def test_setup(db):
    db.last_desk_api_fetch.insert_one({
        '_id': 'test1',
        'next_realtime_desk_fetch_timer_id': '12',
        'next_periodic_desk_fetch_timer_id': '34',
        'desk_last_fetched_error_time_s': None
    })
    db.last_desk_api_fetch.insert_one({
        '_id': 'test2',
        'next_realtime_desk_fetch_timer_id': '56',
        'next_periodic_desk_fetch_timer_id': '78',
        'desk_last_fetched_error_time_s': 22
    })

    integration = MockIntegration()
    desk_data_ingestion = DeskDataIngestion(db, integration)

    return db, integration, desk_data_ingestion

@pytest.mark.anyio
def test_get_timer_data(test_setup):
    db, integration, desk_data_ingestion = test_setup

    assert desk_data_ingestion.get_timer_data('12') == ('realtime', 'test1')
    assert desk_data_ingestion.get_timer_data('00') == (None, None)
    assert desk_data_ingestion.get_timer_data('34') == ('periodic', 'test1')
    assert desk_data_ingestion.get_timer_data('56') == ('realtime', 'test2')

@pytest.mark.anyio
async def test_init_desk_new(test_setup):
    db, integration, desk_data_ingestion = test_setup

    await desk_data_ingestion.init_desk('test3')
    db_entity = db.last_desk_api_fetch.find_one({'_id': 'test3'})
    
    assert integration.timer_id == 2
    assert db_entity['_id'] == 'test3'
    assert db_entity['next_realtime_desk_fetch_timer_id'] == '1'
    assert db_entity['next_periodic_desk_fetch_timer_id'] == '2'
    assert db_entity['desk_last_fetched_error_time_s'] == None

@pytest.mark.anyio
async def test_init_desk_override(test_setup):
    db, integration, desk_data_ingestion = test_setup

    await desk_data_ingestion.init_desk('test3')
    db_entity = db.last_desk_api_fetch.find_one({'_id': 'test3'})
    
    assert integration.timer_id == 2
    assert db_entity['_id'] == 'test3'
    assert db_entity['next_realtime_desk_fetch_timer_id'] == '1'
    assert db_entity['next_periodic_desk_fetch_timer_id'] == '2'
    assert db_entity['desk_last_fetched_error_time_s'] == None

    await desk_data_ingestion.init_desk('test3')
    db_entity = db.last_desk_api_fetch.find_one({'_id': 'test3'})
    
    assert integration.timer_id == 4
    assert db_entity['_id'] == 'test3'
    assert db_entity['next_realtime_desk_fetch_timer_id'] == '3'
    assert db_entity['next_periodic_desk_fetch_timer_id'] == '4'
    assert db_entity['desk_last_fetched_error_time_s'] == None

@pytest.mark.anyio
async def test_realtime_desk_fetch(test_setup, monkeypatch):
    db, integration, desk_data_ingestion = test_setup

    async def get_desk_data(_desk_rest_id):
        return integration.example_data

    monkeypatch.setattr(integration, 'get_desk_data', get_desk_data)
    await desk_data_ingestion.realtime_desk_fetch('test1')

    db_entity = db.realtime_desk_api_data.find_one({'desk_id': 'test1'})
    assert db_entity['timestamp'] != None
    assert db_entity['desk_height_mm'] == 958
    assert db_entity['speed_mms'] == 0

@pytest.mark.anyio
async def test_periodic_desk_fetch(test_setup, monkeypatch):
    db, integration, desk_data_ingestion = test_setup

    async def get_desk_data(_desk_rest_id):
        return integration.example_data

    monkeypatch.setattr(integration, 'get_desk_data', get_desk_data)
    await desk_data_ingestion.periodic_desk_fetch('test1')

    db_entity = db.periodic_desk_api_data.find_one({'desk_id': 'test1'})
    assert db_entity['timestamp'] != None
    assert db_entity['device_name'] == 'DESK 4486'
    assert db_entity['status'] == 'Collision'
    assert 'desk_height_mm' not in db_entity