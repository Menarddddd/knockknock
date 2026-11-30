from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account


class AccountRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, id: int) -> Account | None:
        stmt = select(Account).where(Account.id == id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_api_key(self, api_key_hash: str) -> Account | None:
        stmt = select(Account).where(Account.api_key_hash == api_key_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Account | None:
        stmt = select(Account).where(Account.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_account(self, account: Account) -> Account:
        self.db.add(account)
        await self.db.commit()
        await self.db.refresh(account)
        return account

    async def update_account(self, account: Account) -> Account:
        await self.db.commit()
        await self.db.refresh(account)
        return account

    async def delete_account(self, account: Account) -> None:
        await self.db.delete(account)
        await self.db.commit()
