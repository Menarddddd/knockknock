import hashlib
import ipaddress
import logging
import secrets
import socket
from typing import Annotated
from urllib.parse import urlparse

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


# ---------------------------------------------------------------------------
# SSRF guard
# ---------------------------------------------------------------------------


class UnsafeEndpointURL(Exception):
    """Raised when an endpoint URL could be used for server-side request
    forgery: non-HTTP scheme, unresolvable host, or an address in a private,
    loopback, link-local, reserved, multicast or unspecified range."""


def validate_endpoint_url(url: str, *, allow_local: bool = False) -> None:
    """Reject URLs that resolve to addresses the worker must not reach.

    Called at two points:
      1. Endpoint create/update -- fail fast, 400 to the client.
      2. Worker, immediately before the outbound request -- catches DNS
         rebinding, where a hostname that was public at registration later
         resolves to a private address.

    allow_local=True is for local development only. It permits loopback,
    RFC1918 and link-local targets so 127.0.0.1:9000 (the mock receiver)
    and host.docker.internal keep working. Set ALLOW_LOCAL_ENDPOINTS=false
    in any deployed environment.

    Note: socket.getaddrinfo is synchronous and can block the event loop for
    up to the resolver timeout. Acceptable at this call frequency; an async
    resolver is future work.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise UnsafeEndpointURL("Only http and https URLs are allowed")
    if not parsed.hostname:
        raise UnsafeEndpointURL("URL must include a hostname")

    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror:
        raise UnsafeEndpointURL("Hostname could not be resolved")

    if not infos:
        raise UnsafeEndpointURL("Hostname could not be resolved")

    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            # Not an address we can reason about -- be conservative.
            raise UnsafeEndpointURL(f"Could not interpret resolved address: {addr}")

        if allow_local and (ip.is_loopback or ip.is_private or ip.is_link_local):
            continue

        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise UnsafeEndpointURL(f"URL resolves to a disallowed address: {ip}")
