import asyncio
import logging
import os
from fastapi import FastAPI, Request, Response
from contextlib import asynccontextmanager
from .mqtt_kafka_bridge import Bridge, SensorReading, SensorPacket
from pydantic import ValidationError
import struct
import parse

# cert_path = "app/bridge/certs/dus.test.com"
cert_path = f"app/bridge/certs/{os.environ["MQTT_SERVER"]}"
pico_sensor_topic = "pico/{}/sensors"

logger = logging.getLogger(__name__)

bridge = Bridge(cert_path)
fast_mqtt = bridge.mqtt
publisher = bridge.kafka_producer

@asynccontextmanager
async def _lifespan(_app: FastAPI):
    await fast_mqtt.mqtt_startup()
    await publisher.start()
    yield
    await publisher.stop()
    await fast_mqtt.mqtt_shutdown()

bridge_app = FastAPI(lifespan=_lifespan)

latest_payload: dict[str, bytes] = {}
latest:dict[str, SensorReading] = {}

def payload_decode(payload:bytes):
    fmt = "<fff"
    fmt_size = struct.calcsize(fmt)
    pack = SensorPacket()
    pack.t, pack.h, pack.b = struct.unpack(fmt, payload[:fmt_size])
    return pack


@fast_mqtt.subscribe("pico/+/sensors", qos=1)
async def sensor_reading(client, topic, payload, qos, properties):
    print("Received payload: ", topic, payload)
    
    latest_payload[topic] = payload
    try:
        p = payload_decode(latest_payload)
        latest[topic] = SensorReading.model_validate({'temperature': p.t, 
                                                      'humidity': p.h, 
                                                      'brightness': p.b})
    except ValidationError as e:
        logger.warning(e)
        
    print("Sensor reading: ", topic, latest[topic])

@fast_mqtt.on_message()
async def message(client, topic, payload, qos, properties):
    try:
        if latest[topic] is not None and latest_payload[topic] == payload:
            pico_board = parse.parse(pico_sensor_topic, topic)[0]
            await publisher.send_and_wait(pico_board, latest[topic]) if pico_board is not None else print('Unable to parse pico board name: no value')
    except Exception as err:
        print(f"Some Kafka error: {err}")

@bridge_app.get("/readings")
async def get_readings() -> dict[str, SensorReading]:
    return latest # should instead make a query through database entries

"""@bridge_app.post("/readings")
async def store_readings(payload, request: Request) -> dict:
    document = {
        "_id":
        "pico_id":
        "received_at": 
        "payload":
        "humidity":
        "brightness":
        "light":
    }
    request.app.db.sensor_readings.insert(document)""" # haven't managed to finish in time, was trying to reference how it was done in telemetry because the implementation was good