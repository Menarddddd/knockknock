from fastapi.routing import APIRouter
from app.api.v1 import account

api_router = APIRouter()


api_router.include_router(account.router, prefix="/accounts", tags=["accounts"])
