from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.search import router as search_router
from app.services.hello import get_welcome_message
from app.api.analytics import router as analytics_router

app = FastAPI(
    title="FiXA Document Intelligence",
    description="Property Management Document Processing API",
    version="1.0.0"
)
app.include_router(health_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(analytics_router)
@app.get("/")
def root():

    return {
        "message": get_welcome_message()
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }
 