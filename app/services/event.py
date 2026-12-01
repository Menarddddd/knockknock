import logging

from app.models.account import Account
from app.models.event import Event
from app.models.delivery import Delivery, DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.event import EventRepository
from app.repositories.endpoint import EndpointRepository
from app.schemas.event import EventCreate
from app.core.celery import TASK_PROCESS_DELIVERY, celery_app

logger = logging.getLogger(__name__)


class EventService:
    def __init__(
        self,
        event_repo: EventRepository,
        endpoint_repo: EndpointRepository,
        delivery_repo: DeliveryRepository,
    ):
        self.event_repo = event_repo
        self.endpoint_repo = endpoint_repo
        self.delivery_repo = delivery_repo

    async def create_event_service(self, data: EventCreate, account: Account) -> dict:
        # Imported here (not at module top) to avoid a circular import:
        # tasks.py -> core.dependency -> services.event -> tasks.py
        from app.tasks.tasks import process_webhook_delivery

        new_event = Event(
            account_id=account.id, event_type=data.event_type, payload=data.payload
        )
        await self.event_repo.create_event(new_event)

        endpoints = await self.endpoint_repo.get_all_by_account(account.id)

        deliveries_to_create = []
        for endpoint in endpoints:
            if not endpoint.is_active:
                continue
            if (
                not endpoint.subscribed_events
                or data.event_type in endpoint.subscribed_events
            ):
                delivery = Delivery(
                    event_id=new_event.id,
                    endpoint_id=endpoint.id,
                    status=DeliveryStatus.PENDING,
                )
                deliveries_to_create.append(delivery)

        enqueued = 0
        failed_ids: list[int] = []

        if deliveries_to_create:
            await self.delivery_repo.create_many(deliveries_to_create)
            await self.delivery_repo.commit()

            for delivery in deliveries_to_create:
                try:
                    celery_app.send_task(TASK_PROCESS_DELIVERY, args=[delivery.id])
                    enqueued += 1
                except Exception as exc:
                    failed_ids.append(delivery.id)
                    logger.error(f"Failed to enqueue delivery {delivery.id}: {exc}")

            if failed_ids:
                await self.delivery_repo.mark_enqueue_failed(
                    failed_ids,
                    "Broker unavailable — task was never enqueued",
                )

        noun = "deliveries" if len(deliveries_to_create) != 1 else "delivery"

        if failed_ids:
            message = (
                f"Event accepted. {enqueued} queued, "
                f"{len(failed_ids)} failed to enqueue."
            )
        else:
            message = f"Event accepted. {enqueued} {noun} queued."

        logger.info(f"Event {new_event.id} created. {message}")

        return {"event_id": new_event.id, "message": message}

    async def get_events_service(self, account: Account) -> list[Event]:
        return await self.event_repo.get_all_by_account(account.id)
