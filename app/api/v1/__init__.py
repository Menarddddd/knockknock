from fastapi.routing import APIRouter
from app.api.v1 import accounts, endpoints, events, deliveries

api_router = APIRouter()


api_router.include_router(accounts.router, prefix="/accounts", tags=["accounts"])
api_router.include_router(endpoints.router, prefix="/endpoints", tags=["endpoints"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(deliveries.router, prefix="/deliveries", tags=["deliveries"])
