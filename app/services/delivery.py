import logging
from app.models.account import Account
from app.models.delivery import Delivery
from app.repositories.delivery import DeliveryRepository
from app.core.exceptions import FieldNotFoundException

logger = logging.getLogger(__name__)


class DeliveryService:
    def __init__(self, repo: DeliveryRepository) -> None:
        self.repo = repo

    async def get_deliveries_service(self, account: Account) -> list[Delivery]:
        return await self.repo.get_all_by_account(account.id)

    async def get_delivery_service(
        self, delivery_id: int, account: Account
    ) -> Delivery:
        delivery = await self.repo.get_by_id_and_account(delivery_id, account.id)
        if not delivery:
            raise FieldNotFoundException("delivery", str(delivery_id))
        return delivery
