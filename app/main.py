from fastapi import FastAPI

from app.api.v1 import api_v1_router

app = FastAPI(title="Task Manager API")


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Проверка живости приложения."""
    return {"status": "ok"}


app.include_router(api_v1_router, prefix="/api/v1")
