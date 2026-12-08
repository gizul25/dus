import uvicorn

uvicorn.run(
    "app:backend_app",
    host="0.0.0.0",
    port=8000,
    # reload=True,
    # reload_dirs=["/app/backend/app"],
    log_level="trace"
)