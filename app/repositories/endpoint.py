from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.endpoint import Endpoint


class EndpointRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_by_url(self, url: str, account_id: int) -> Endpoint | None:
        stmt = select(Endpoint).where(
            Endpoint.url == url,
            Endpoint.account_id == account_id,
            Endpoint.is_active.is_(True),
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_active_by_url_excluding(
        self, url: str, account_id: int, exclude_id: int
    ) -> Endpoint | None:
        stmt = select(Endpoint).where(
            Endpoint.url == url,
            Endpoint.account_id == account_id,
            Endpoint.is_active.is_(True),
            Endpoint.id != exclude_id,
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def get_all_by_account(self, account_id: int) -> list[Endpoint]:
        stmt = select(Endpoint).where(Endpoint.account_id == account_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id_and_account(
        self, endpoint_id: int, account_id: int
    ) -> Endpoint | None:
        stmt = select(Endpoint).where(
            Endpoint.id == endpoint_id, Endpoint.account_id == account_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id(self, endpoint_id: int) -> Endpoint | None:
        stmt = select(Endpoint).where(Endpoint.id == endpoint_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_endpoint(self, endpoint: Endpoint) -> Endpoint:
        self.db.add(endpoint)
        await self.db.commit()
        await self.db.refresh(endpoint)
        return endpoint

    async def update_endpoint(self, endpoint: Endpoint) -> Endpoint:
        await self.db.commit()
        await self.db.refresh(endpoint)
        return endpoint

    async def delete_endpoint(self, endpoint: Endpoint) -> None:
        await self.db.delete(endpoint)
        await self.db.commit()
