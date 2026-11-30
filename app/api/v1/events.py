from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.dependency import get_event_service
from app.core.security import get_current_account
from app.models.account import Account
from app.schemas.event import EventCreate, EventResponse
from app.services.event import EventService

router = APIRouter()


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def create_event(
    data: EventCreate,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EventService, Depends(get_event_service)],
):
    return await service.create_event_service(data, account)


@router.get("", response_model=list[EventResponse], status_code=status.HTTP_200_OK)
async def list_events(
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EventService, Depends(get_event_service)],
):
    return await service.get_events_service(account)
