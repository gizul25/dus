from service_auth import create_service_token, verify_service_token
from tools.generate_service_keys import load_keys



private_key, public_key = load_keys("health_reminder_service")

token = create_service_token(
    issuer="health_reminder_service",
    audience="something_service",
    private_key=private_key
)

# payload = verify_service_token(
#     token=token,
#     public_key=public_key,
#     expected_issuer="user_service",
#     expected_audience="timer_service"
# )

print(token)
# print(payload)
