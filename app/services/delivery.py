from app.core.exceptions import (
    ConflictException,
    FieldNotFoundException,
    NotFoundException,
)
from app.models.delivery import DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.event import EventRepository
from app.tasks.tasks import process_webhook_delivery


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
            raise FieldNotFoundException("delivery", str(delivery_id))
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

        if delivery.status != DeliveryStatus.FAILED:
            raise ConflictException(
                f"Only failed deliveries can be retried "
                f"(current status: {delivery.status.value})"
            )

        reset = await self.delivery_repo.reset_for_retry(delivery_id, account.id)
        if not reset:
            await self.delivery_repo.rollback()
            raise ConflictException(
                "Delivery state changed concurrently; refresh and try again"
            )

        await self.delivery_repo.commit()

        process_webhook_delivery.delay(delivery_id)  # type: ignore

        return await self.delivery_repo.get_by_id_and_account(delivery_id, account.id)
