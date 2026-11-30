from sqlalchemy.ext.asyncio import AsyncSession
from app.models.delivery import Delivery


class DeliveryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_many(self, deliveries: list[Delivery]) -> None:
        self.db.add_all(deliveries)

    async def commit(self) -> None:
        await self.db.commit()

    async def rollback(self) -> None:
        await self.db.rollback()
