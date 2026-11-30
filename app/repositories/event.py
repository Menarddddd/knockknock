from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.event import Event


class EventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, event_id: int) -> Event | None:
        stmt = select(Event).where(Event.id == event_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_event(self, event: Event) -> Event:
        self.db.add(event)
        await self.db.flush()
        return event

    async def get_all_by_account(self, account_id: int, limit: int = 50) -> list[Event]:
        stmt = (
            select(Event)
            .where(Event.account_id == account_id)
            .order_by(Event.created_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
