import logging
import hashlib
import secrets
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.exceptions import CredentialsException
from app.repositories.account import AccountRepository
from app.models.account import Account

logger = logging.getLogger(__name__)


security_scheme = HTTPBearer(auto_error=False)


async def get_current_account(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Account:
    if not credentials:
        logger.warning("Missing API key in authorization headers")
        raise CredentialsException("Missing API key")

    raw_key = credentials.credentials
    hashed_key = hash_api_key(raw_key)

    account_repo = AccountRepository(db)
    account = await account_repo.get_by_api_key(hashed_key)

    if not account:
        masked_key = f"{raw_key[:10]}..." if len(raw_key) > 10 else "unknown"
        logger.warning("Authentication failed for API key prefix: %s", masked_key)
        raise CredentialsException("Invalid API key")

    return account


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def generate_api_key() -> tuple[str, str]:
    raw_key = f"wh_live_{secrets.token_urlsafe(32)}"
    hashed_key = hash_api_key(raw_key)
    return raw_key, hashed_key
