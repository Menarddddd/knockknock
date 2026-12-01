from datetime import timedelta

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.delivery import Delivery, DeliveryStatus
from app.models.event import Event

# A delivery stuck in PENDING with attempt_count == 0 and older than this
# was never picked up by a worker (broker was down at enqueue time, or the
# process died between commit and .delay). Safe to force-retry.
STALE_AFTER = timedelta(minutes=5)


class DeliveryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_many(self, deliveries: list[Delivery]) -> None:
        self.db.add_all(deliveries)

    async def get_by_id(self, delivery_id: int) -> Delivery | None:
        stmt = select(Delivery).where(Delivery.id == delivery_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_delivery(self, delivery: Delivery) -> Delivery:
        await self.db.commit()
        await self.db.refresh(delivery)
        return delivery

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

    async def commit(self) -> None:
        await self.db.commit()

    async def rollback(self) -> None:
        await self.db.rollback()

    async def get_all_by_account(
        self,
        account_id: int,
        *,
        status: DeliveryStatus | None = None,
        event_id: int | None = None,
        limit: int = 50,
    ) -> list[Delivery]:
        stmt = (
            select(Delivery)
            .join(Event, Delivery.event_id == Event.id)
            .where(Event.account_id == account_id)
        )
        if status is not None:
            stmt = stmt.where(Delivery.status == status)
        if event_id is not None:
            stmt = stmt.where(Delivery.event_id == event_id)

        stmt = stmt.order_by(Delivery.id.desc()).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_all_by_event(self, event_id: int, account_id: int) -> list[Delivery]:
        stmt = (
            select(Delivery)
            .join(Event, Delivery.event_id == Event.id)
            .where(Delivery.event_id == event_id, Event.account_id == account_id)
            .order_by(Delivery.id.asc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def mark_enqueue_failed(self, ids: list[int], message: str) -> None:
        """Flip PENDING -> FAILED for deliveries whose enqueue raised.
        Restricted to still-PENDING rows so it can't stomp a worker that
        already picked the delivery up."""
        if not ids:
            return
        stmt = (
            update(Delivery)
            .where(
                Delivery.id.in_(ids),
                Delivery.status == DeliveryStatus.PENDING,
            )
            .values(
                status=DeliveryStatus.FAILED,
                error_message=message[:500],
            )
            .execution_options(synchronize_session=False)
        )
        await self.db.execute(stmt)
        await self.db.commit()

    async def reset_for_retry(self, delivery_id: int, account_id: int) -> bool:
        """Atomically flip FAILED (or stale PENDING) -> PENDING.
        Returns False if the row was not in a retryable state.
        RETURNING is required: an UPDATE without it yields no rows, so
        scalar_one_or_none() would always be None."""
        stmt = (
            update(Delivery)
            .where(
                Delivery.id == delivery_id,
                Delivery.event_id.in_(
                    select(Event.id).where(Event.account_id == account_id)
                ),
                or_(
                    Delivery.status == DeliveryStatus.FAILED,
                    and_(
                        Delivery.status == DeliveryStatus.PENDING,
                        Delivery.attempt_count == 0,
                        Delivery.created_at < func.now() - STALE_AFTER,
                    ),
                ),
            )
            .values(
                status=DeliveryStatus.PENDING,
                attempt_count=0,
                response_status_code=None,
                error_message=None,
                last_attempt_at=None,
            )
            .returning(Delivery.id)
            .execution_options(synchronize_session=False)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None
