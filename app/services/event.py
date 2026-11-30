import logging
from app.tasks.tasks import process_webhook_delivery
from app.models.account import Account
from app.models.event import Event
from app.models.delivery import Delivery, DeliveryStatus
from app.repositories.delivery import DeliveryRepository
from app.repositories.event import EventRepository
from app.repositories.endpoint import EndpointRepository
from app.schemas.event import EventCreate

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

        if deliveries_to_create:
            await self.delivery_repo.create_many(deliveries_to_create)
            await self.delivery_repo.commit()

            for delivery in deliveries_to_create:
                process_webhook_delivery.delay(delivery.id)  # type: ignore

        noun = "deliveries" if len(deliveries_to_create) > 1 else "delivery"

        logger.info(
            f"Event {new_event.id} created. Queued {len(deliveries_to_create)} {noun}."
        )

        return {
            "event_id": new_event.id,
            "message": f"Event accepted. {len(deliveries_to_create)} {noun} queued.",
        }

    async def get_events_service(self, account: Account) -> list[Event]:
        return await self.event_repo.get_all_by_account(account.id)
