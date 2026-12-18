import os
import jwt
from datetime import datetime, timedelta, timezone

SERVICE_JWT_SECRET = os.environ["SERVICE_JWT_SECRET"]\
SERVICE_JWT_ALGORITHM = "HS256"
SERVICE_JWT_EXPIRE_MINUTES = 10