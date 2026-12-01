import asyncio
import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone

import httpx

from app.core.celery import TASK_PROCESS_DELIVERY, celery_app
from app.core.security import UnsafeEndpointURL, validate_endpoint_url
from app.core.settings import settings
from app.tasks.db import CelerySessionLocal
from app.models.delivery import DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.endpoint import EndpointRepository
from app.repositories.event import EventRepository

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=5, name=TASK_PROCESS_DELIVERY)
def process_webhook_delivery(self, delivery_id: int):
    try:
        asyncio.run(_process_delivery(delivery_id))
    except Exception as exc:
        if self.request.retries >= self.max_retries:
            logger.error(f"Delivery {delivery_id} permanently failed: {exc}")
            asyncio.run(_mark_permanently_failed(delivery_id, str(exc)))
            return

        countdown = 10 * (2**self.request.retries)
        logger.warning(
            f"Delivery {delivery_id} failed (attempt {self.request.retries + 1}). "
            f"Retrying in {countdown}s"
        )
        raise self.retry(exc=exc, countdown=countdown)


async def _process_delivery(delivery_id: int):
    async with CelerySessionLocal() as db:
        delivery_repo = DeliveryRepository(db)
        endpoint_repo = EndpointRepository(db)
        event_repo = EventRepository(db)

        delivery = await delivery_repo.get_by_id(delivery_id)
        if not delivery:
            logger.warning(f"Delivery {delivery_id} not found, skipping")
            return

        if delivery.status == DeliveryStatus.SUCCESS:
            logger.info(f"Delivery {delivery_id} already succeeded, skipping")
            return

        endpoint = await endpoint_repo.get_by_id(delivery.endpoint_id)
        event = await event_repo.get_by_id(delivery.event_id)

        # Permanent failures: retrying cannot fix a deleted row.
        if not endpoint or not event:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = "Endpoint or event missing"
            await delivery_repo.update_delivery(delivery)
            logger.error(f"Delivery {delivery_id} failed: endpoint or event missing")
            return

        if not endpoint.is_active:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = "Endpoint deactivated before delivery"
            await delivery_repo.update_delivery(delivery)
            logger.info(
                f"Endpoint {endpoint.id} is inactive, "
                f"marking delivery {delivery_id} failed"
            )
            return

        # SSRF guard, send time. A hostname that resolved to a public address
        # at registration can resolve to a private one now. Blocked URLs are
        # terminal: retrying cannot make the address safe.
        try:
            validate_endpoint_url(
                endpoint.url, allow_local=settings.ALLOW_LOCAL_ENDPOINTS
            )
        except UnsafeEndpointURL as exc:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = str(exc)[:500]
            await delivery_repo.update_delivery(delivery)
            logger.error(f"Delivery {delivery_id} blocked by SSRF guard: {exc}")
            return

        timestamp = str(int(time.time()))
        payload_str = json.dumps(event.payload)
        signed_message = f"{timestamp}.{payload_str}"

        signature = hmac.new(
            endpoint.secret_key.encode("utf-8"),
            signed_message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Event-ID": str(event.id),
            "X-Webhook-Timestamp": timestamp,
            "X-Webhook-Signature": signature,
        }

        delivery.attempt_count += 1
        delivery.last_attempt_at = datetime.now(timezone.utc)

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    endpoint.url,
                    content=payload_str,
                    headers=headers,
                )

            delivery.response_status_code = response.status_code

            if 200 <= response.status_code < 300:
                delivery.status = DeliveryStatus.SUCCESS
                delivery.error_message = None
                await delivery_repo.update_delivery(delivery)
                logger.info(
                    f"Delivery {delivery_id} succeeded ({response.status_code})"
                )
                return

            delivery.status = DeliveryStatus.RETRYING
            delivery.error_message = response.text[:500]
            await delivery_repo.update_delivery(delivery)
            raise Exception(f"Webhook returned {response.status_code}")

        except httpx.RequestError as exc:
            delivery.status = DeliveryStatus.RETRYING
            delivery.error_message = str(exc)[:500]
            delivery.response_status_code = None  # no response was received
            await delivery_repo.update_delivery(delivery)
            raise exc


async def _mark_permanently_failed(delivery_id: int, error: str):
    async with CelerySessionLocal() as db:
        repo = DeliveryRepository(db)
        delivery = await repo.get_by_id(delivery_id)
        if delivery:
            delivery.status = DeliveryStatus.FAILED
            delivery.error_message = error[:500]
            await repo.update_delivery(delivery)
            logger.error(f"Delivery {delivery_id} marked as FAILED permanently")
