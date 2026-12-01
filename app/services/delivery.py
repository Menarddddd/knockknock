import logging

from app.core.celery import TASK_PROCESS_DELIVERY, celery_app
from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    ServiceUnavailableException,
)
from app.models.delivery import DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.event import EventRepository

logger = logging.getLogger(__name__)


class DeliveryService:
    def __init__(self, delivery_repo: DeliveryRepository, event_repo: EventRepository):
        self.delivery_repo = delivery_repo
        self.event_repo = event_repo

    async def get_deliveries_service(
        self,
        account,
        *,
        status: DeliveryStatus | None = None,
        event_id: int | None = None,
        limit: int = 50,
    ):
        return await self.delivery_repo.get_all_by_account(
            account.id, status=status, event_id=event_id, limit=limit
        )

    async def get_delivery_service(self, delivery_id: int, account):
        delivery = await self.delivery_repo.get_by_id_and_account(
            delivery_id, account.id
        )
        if delivery is None:
            raise NotFoundException("Delivery not found")
        return delivery

    async def get_event_deliveries_service(self, event_id: int, account):
        event = await self.event_repo.get_by_id(event_id)
        if event is None or event.account_id != account.id:
            raise NotFoundException("Event not found")
        return await self.delivery_repo.get_all_by_event(event_id, account.id)

    async def retry_delivery_service(self, delivery_id: int, account):
        delivery = await self.delivery_repo.get_by_id_and_account(
            delivery_id, account.id
        )
        if delivery is None:
            raise NotFoundException("Delivery not found")

        # Fast rejects for clear messages. The real concurrency guard is the
        # atomic UPDATE inside reset_for_retry.
        if delivery.status in (DeliveryStatus.SUCCESS, DeliveryStatus.RETRYING):
            raise ConflictException(
                f"Only failed or stale pending deliveries can be retried "
                f"(current status: {delivery.status.value})"
            )
        if delivery.status == DeliveryStatus.PENDING and delivery.attempt_count > 0:
            raise ConflictException(
                "Delivery is currently being processed; wait before retrying."
            )

        reset = await self.delivery_repo.reset_for_retry(delivery_id, account.id)
        if not reset:
            await self.delivery_repo.rollback()
            raise ConflictException(
                "Delivery is still pending and was queued recently. "
                "Wait a few minutes before forcing a retry."
            )

        await self.delivery_repo.commit()

        # Enqueue only AFTER the row is committed as PENDING again.
        # If the broker is down, the row would otherwise sit PENDING with no
        # task behind it until STALE_AFTER elapses. Surface it as FAILED
        # immediately so the user can retry the moment Redis is back.
        try:
            celery_app.send_task(TASK_PROCESS_DELIVERY, args=[delivery_id])
        except Exception as exc:
            logger.error(f"Failed to enqueue retry for delivery {delivery_id}: {exc}")
            await self.delivery_repo.mark_enqueue_failed(
                [delivery_id],
                "Broker unavailable — retry was not enqueued",
            )
            raise ServiceUnavailableException(
                "Broker unavailable; delivery was not re-queued. "
                "Try again when the broker is back."
            )

        return await self.delivery_repo.get_by_id_and_account(delivery_id, account.id)
