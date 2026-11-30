from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.delivery import Delivery
from app.models.event import Event


class DeliveryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ---- Used by EventService (already working) ----
    async def create_many(self, deliveries: list[Delivery]) -> None:
        self.db.add_all(deliveries)

    # ---- Used by Celery Worker ----
    async def get_by_id(self, delivery_id: int) -> Delivery | None:
        # No account check here — Celery is internal, it trusts itself
        stmt = select(Delivery).where(Delivery.id == delivery_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_delivery(self, delivery: Delivery) -> Delivery:
        await self.db.commit()
        await self.db.refresh(delivery)
        return delivery

    # ---- Used by the API (IDOR protected) ----
    async def get_by_id_and_account(
        self, delivery_id: int, account_id: int
    ) -> Delivery | None:
        stmt = (
            select(Delivery)
            .join(Event, Delivery.event_id == Event.id)
            .where(
                Delivery.id == delivery_id,
                Event.account_id == account_id,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_by_account(
        self, account_id: int, limit: int = 50
    ) -> list[Delivery]:
        stmt = (
            select(Delivery)
            .join(Event, Delivery.event_id == Event.id)
            .where(Event.account_id == account_id)
            .order_by(Delivery.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def commit(self) -> None:
        await self.db.commit()

    async def rollback(self) -> None:
        await self.db.rollback()
