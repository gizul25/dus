import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import HTTPException, status
from datetime import datetime, timedelta, timezone

SERVICE_JWT_ALGORITHM = "RS256"
SERVICE_JWT_EXPIRE_MINUTES = 10

def create_service_token(issuer: str, audience: str, private_key):
    time_now = datetime.now(timezone.utc)

    payload = {
        "iss": issuer,
        "sub": issuer,
        "aud": audience,
        "iat": time_now,
        "exp": time_now + timedelta(minutes=SERVICE_JWT_EXPIRE_MINUTES)
    }

    return jwt.encode(payload, private_key, algorithm=SERVICE_JWT_ALGORITHM)


def verify_service_token(token: str, public_key, expected_issuer: str, expected_audience: str):

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[SERVICE_JWT_ALGORITHM],
            issuer=expected_issuer,
            audience=expected_audience,
            options={"require": ["iss", "sub", "aud", "iat", "exp"]}
        )
        return payload
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service token"
        )

