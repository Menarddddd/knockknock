from typing import Annotated
from fastapi import status, Depends
from fastapi.routing import APIRouter

from app.core.dependency import get_account_service
from app.core.security import get_current_account
from app.models.account import Account
from app.schemas.account import (
    AccountCreate,
    AccountCreateResponse,
    AccountResponse,
    AccountUpdate,
    AccountAPIKeyResponse,
)
from app.services.account import AccountService

router = APIRouter()


@router.post(
    "/signup", response_model=AccountCreateResponse, status_code=status.HTTP_201_CREATED
)
async def create_account(
    data: AccountCreate,
    service: Annotated[AccountService, Depends(get_account_service)],
):
    return await service.create_account_service(data)


@router.get("/me", response_model=AccountResponse, status_code=status.HTTP_200_OK)
async def get_my_account(
    account: Annotated[Account, Depends(get_current_account)],
):
    return account


@router.patch("/me", response_model=AccountResponse, status_code=status.HTTP_200_OK)
async def update_account(
    data: AccountUpdate,
    service: Annotated[AccountService, Depends(get_account_service)],
    account: Annotated[Account, Depends(get_current_account)],
):
    return await service.update_account_service(data, account)


@router.post(
    "/me/rotate-key",
    response_model=AccountAPIKeyResponse,
    status_code=status.HTTP_200_OK,
)
async def rotate_api_key(
    service: Annotated[AccountService, Depends(get_account_service)],
    account: Annotated[Account, Depends(get_current_account)],
):
    return await service.rotate_api_key_service(account)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    service: Annotated[AccountService, Depends(get_account_service)],
    account: Annotated[Account, Depends(get_current_account)],
):
    await service.delete_account_service(account)
