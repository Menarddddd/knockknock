import logging
import secrets
from app.core.settings import settings
from app.core.security import UnsafeEndpointURL, validate_endpoint_url
from app.models.account import Account
from app.models.endpoint import Endpoint
from app.repositories.endpoint import EndpointRepository
from app.schemas.endpoint import EndpointCreate, EndpointUpdate
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    FieldNotFoundException,
)

logger = logging.getLogger(__name__)


class EndpointService:
    def __init__(self, repo: EndpointRepository) -> None:
        self.repo = repo

    async def create_endpoint_service(
        self, data: EndpointCreate, account: Account
    ) -> dict:
        url_str = str(data.url)

        try:
            validate_endpoint_url(url_str, allow_local=settings.ALLOW_LOCAL_ENDPOINTS)
        except UnsafeEndpointURL as exc:
            raise BadRequestException(str(exc))

        existing = await self.repo.get_active_by_url(url_str, account.id)
        if existing:
            raise ConflictException(
                f"An active endpoint with this URL already exists (id={existing.id}). "
                f"Update its subscribed_events instead of creating a duplicate."
            )

        raw_secret = f"sec_{secrets.token_hex(32)}"

        to_create = Endpoint(
            account_id=account.id,
            url=url_str,
            subscribed_events=data.subscribed_events,
            secret_key=raw_secret,
        )
        new_endpoint = await self.repo.create_endpoint(to_create)
        logger.info("Endpoint created for account_id=%s", account.id)

        return {
            "id": new_endpoint.id,
            "url": new_endpoint.url,
            "subscribed_events": new_endpoint.subscribed_events,
            "secret_key": raw_secret,
        }

    async def get_endpoints_service(self, account: Account) -> list[Endpoint]:
        return await self.repo.get_all_by_account(account.id)

    async def get_endpoint_service(
        self, endpoint_id: int, account: Account
    ) -> Endpoint:
        endpoint = await self.repo.get_by_id_and_account(endpoint_id, account.id)
        if not endpoint:
            raise FieldNotFoundException("endpoint", str(endpoint_id))
        return endpoint

    async def update_endpoint_service(
        self, endpoint_id: int, data: EndpointUpdate, account: Account
    ) -> Endpoint:
        endpoint = await self.get_endpoint_service(endpoint_id, account)

        to_update = data.model_dump(exclude_unset=True)

        target_url = endpoint.url
        if "url" in to_update and to_update["url"] is not None:
            target_url = str(to_update["url"])
            try:
                validate_endpoint_url(
                    target_url, allow_local=settings.ALLOW_LOCAL_ENDPOINTS
                )
            except UnsafeEndpointURL as exc:
                raise BadRequestException(str(exc))

        target_is_active = to_update.get("is_active", endpoint.is_active)

        if target_is_active:
            clash = await self.repo.get_active_by_url_excluding(
                target_url, account.id, endpoint_id
            )
            if clash:
                raise ConflictException(
                    f"Another active endpoint already uses this URL "
                    f"(id={clash.id}). Deactivate or update that one first."
                )

        for key, val in to_update.items():
            if key == "url" and val is not None:
                val = str(val)
            setattr(endpoint, key, val)

        updated_endpoint = await self.repo.update_endpoint(endpoint)
        logger.info("Updated endpoint for endpoint_id=%s", endpoint.id)
        return updated_endpoint

    async def delete_endpoint_service(self, endpoint_id: int, account: Account) -> None:
        endpoint = await self.get_endpoint_service(endpoint_id, account)
        await self.repo.delete_endpoint(endpoint)
        logger.info("Endpoint %s deleted for account_id=%s", endpoint_id, account.id)

    async def rotate_secret_service(self, endpoint_id: int, account: Account) -> dict:
        endpoint = await self.get_endpoint_service(endpoint_id, account)
        new_secret = f"sec_{secrets.token_hex(32)}"
        endpoint.secret_key = new_secret
        await self.repo.update_endpoint(endpoint)
        logger.info("Endpoint secret key rotated for endpoint_id=%s", endpoint.id)
        return {"id": endpoint.id, "secret_key": new_secret}

    async def add_subscriptions_service(
        self, endpoint_id: int, events: list[str], account: Account
    ) -> Endpoint:
        endpoint = await self.get_endpoint_service(endpoint_id, account)
        updated = await self.repo.add_subscriptions(endpoint, events)
        logger.info(
            "Added subscriptions to endpoint_id=%s (n=%s)", endpoint_id, len(events)
        )
        return updated

    async def remove_subscription_service(
        self, endpoint_id: int, event_type: str, account: Account
    ) -> Endpoint:
        endpoint = await self.get_endpoint_service(endpoint_id, account)
        updated = await self.repo.remove_subscription(endpoint, event_type)
        logger.info(
            "Removed subscription %r from endpoint_id=%s", event_type, endpoint_id
        )
        return updated

    async def replace_subscriptions_service(
        self, endpoint_id: int, events: list[str], account: Account
    ) -> Endpoint:
        endpoint = await self.get_endpoint_service(endpoint_id, account)
        updated = await self.repo.replace_subscriptions(endpoint, events)
        logger.info(
            "Replaced subscriptions for endpoint_id=%s (n=%s)",
            endpoint_id,
            len(events),
        )
        return updated
