from app.core.exceptions import ConflictException, NotFoundException
from app.models.delivery import DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.event import EventRepository
from app.core.celery import TASK_PROCESS_DELIVERY, celery_app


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
        # Lazy import: same circular-import reason as event.py
        from app.tasks.tasks import process_webhook_delivery

        delivery = await self.delivery_repo.get_by_id_and_account(
            delivery_id, account.id
        )
        if delivery is None:
            raise NotFoundException("Delivery not found")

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

        celery_app.send_task(TASK_PROCESS_DELIVERY, args=[delivery_id])

        return await self.delivery_repo.get_by_id_and_account(delivery_id, account.id)
