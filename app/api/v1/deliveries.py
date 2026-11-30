# app/api/v1/deliveries.py
from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.security import get_current_account
from app.core.dependency import get_delivery_service
from app.models.account import Account
from app.schemas.delivery import DeliveryResponse
from app.services.delivery import DeliveryService

router = APIRouter()


@router.get("", response_model=list[DeliveryResponse], status_code=status.HTTP_200_OK)
async def list_deliveries(
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[DeliveryService, Depends(get_delivery_service)],
):
    return await service.get_deliveries_service(account)


@router.get(
    "/{delivery_id}", response_model=DeliveryResponse, status_code=status.HTTP_200_OK
)
async def get_delivery(
    delivery_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[DeliveryService, Depends(get_delivery_service)],
):
    return await service.get_delivery_service(delivery_id, account)
