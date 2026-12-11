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

@asynccontextmanager
async def _lifespan(_app: FastAPI):
    await fast_mqtt.mqtt_startup()
    yield
    await fast_mqtt.mqtt_shutdown()

bridge_app = FastAPI(lifespan=_lifespan)

loop = asyncio.get_event_loop()

bridge = Bridge(cert_path, loop)

fast_mqtt = bridge.mqtt

latest_payload: dict[str, bytes] = {}
latest:dict[str, SensorReading] = {}


@fast_mqtt.subscribe("pico/+/sensors", qos=1)
async def sensor_reading(client, topic, payload, qos, properties):
    print("Received payload: ", topic, payload)

    pico_board = parse.parse(pico_sensor_topic, topic)[0]
    
    latest_payload[pico_board] = payload

    try:
        fmt = "<fff"
        fmt_size = struct.calcsize(fmt)
        p = SensorPacket()
        p.t, p.h, p.b = struct.unpack(fmt, payload[:fmt_size])
        latest[pico_board] = SensorReading.model_validate({'temperature': p.t, 'humidity': p.h, 'brightness': p.b})
    except ValidationError as e:
        print(e)
        
    print("Sensor reading: ", pico_board, latest[pico_board])


""" @bridge_app.get("/readings")
async def get_readings() -> dict[str, SensorReading]:
    return latest """