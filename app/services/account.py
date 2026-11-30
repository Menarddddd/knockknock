import logging
from typing import Any

from app.core.exceptions import BadRequestException
from app.core.security import generate_api_key
from app.models.account import Account
from app.repositories.account import AccountRepository
from app.schemas.account import AccountCreate, AccountUpdate

logger = logging.getLogger(__name__)


class AccountService:
    def __init__(self, repo: AccountRepository) -> None:
        self.repo = repo

    async def _check_if_email_exists(
        self, email: str, exclude_id: int | None = None
    ) -> None:
        account = await self.repo.get_by_email(email)
        if account and account.id != exclude_id:
            logger.warning("Account action failed: email already exists")
            raise BadRequestException("Invalid or unavailable email")

    async def create_account_service(self, data: AccountCreate) -> dict[str, Any]:
        await self._check_if_email_exists(data.email)

        raw_key, hashed_key = generate_api_key()

        to_create = Account(name=data.name, email=data.email, api_key_hash=hashed_key)
        new_account = await self.repo.create_account(to_create)
        logger.info("Account created successfully for account_id=%s", new_account.id)

        return {
            "id": new_account.id,
            "name": new_account.name,
            "email": new_account.email,
            "api_key": raw_key,
        }

    async def rotate_api_key_service(self, account: Account) -> dict[str, str]:
        new_raw_key, new_hashed_key = generate_api_key()
        account.api_key_hash = new_hashed_key
        await self.repo.update_account(account)
        logger.info("Created new api key for account_id=%s", account.id)
        return {"api_key": new_raw_key}

    async def update_account_service(
        self, data: AccountUpdate, account: Account
    ) -> Account:
        to_update = data.model_dump(exclude_unset=True)

        if not to_update:
            logger.warning(
                "Account update failed: no fields to update for account_id=%s",
                account.id,
            )
            raise BadRequestException("No fields to update")

        if "email" in to_update and to_update["email"] is not None:
            await self._check_if_email_exists(to_update["email"], exclude_id=account.id)

        for key, val in to_update.items():
            setattr(account, key, val)

        updated_account = await self.repo.update_account(account)
        logger.info(
            "Account updated successfully for account_id=%s", updated_account.id
        )
        return updated_account

    async def delete_account_service(self, account: Account) -> None:
        await self.repo.delete_account(account)
        logger.info("Account deleted successfully for account_id=%s", account.id)
