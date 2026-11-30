from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.repositories.account import AccountRepository
from app.repositories.endpoint import EndpointRepository
from app.services.account import AccountService
from app.services.endpoint import EndpointService


async def get_account_service(db: Annotated[AsyncSession, Depends(get_db)]):
    repo = AccountRepository(db)
    return AccountService(repo)


async def get_endpoint_service(db: Annotated[AsyncSession, Depends(get_db)]):
    repo = EndpointRepository(db)
    return EndpointService(repo)
