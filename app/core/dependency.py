from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.repositories.account import AccountRepository
from app.repositories.delivery import DeliveryRepository
from app.repositories.endpoint import EndpointRepository
from app.repositories.event import EventRepository
from app.services.account import AccountService
from app.services.delivery import DeliveryService
from app.services.endpoint import EndpointService
from app.services.event import EventService


def get_account_service(db: Annotated[AsyncSession, Depends(get_db)]) -> AccountService:
    repo = AccountRepository(db)
    return AccountService(repo)


def get_endpoint_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> EndpointService:
    repo = EndpointRepository(db)
    return EndpointService(repo)


def get_event_service(db: Annotated[AsyncSession, Depends(get_db)]) -> EventService:
    event_repo = EventRepository(db)
    endpoint_repo = EndpointRepository(db)
    delivery_repo = DeliveryRepository(db)
    return EventService(event_repo, endpoint_repo, delivery_repo)


def get_delivery_service(db: AsyncSession = Depends(get_db)) -> DeliveryService:
    return DeliveryService(DeliveryRepository(db), EventRepository(db))
