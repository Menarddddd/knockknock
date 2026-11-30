from typing import Annotated

from fastapi import APIRouter, Depends, Query, status as http_status

from app.core.dependency import get_delivery_service
from app.core.security import get_current_account
from app.models.account import Account
from app.models.delivery import DeliveryStatus
from app.schemas.delivery import DeliveryResponse
from app.services.delivery import DeliveryService

router = APIRouter()


@router.get(
    "", response_model=list[DeliveryResponse], status_code=http_status.HTTP_200_OK
)
async def list_deliveries(
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[DeliveryService, Depends(get_delivery_service)],
    delivery_status: Annotated[DeliveryStatus | None, Query(alias="status")] = None,
    event_id: Annotated[int | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    return await service.get_deliveries_service(
        account, status=delivery_status, event_id=event_id, limit=limit
    )


@router.get(
    "/{delivery_id}",
    response_model=DeliveryResponse,
    status_code=http_status.HTTP_200_OK,
)
async def get_delivery(
    delivery_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[DeliveryService, Depends(get_delivery_service)],
):
    return await service.get_delivery_service(delivery_id, account)


@router.post(
    "/{delivery_id}/retry",
    response_model=DeliveryResponse,
    status_code=http_status.HTTP_202_ACCEPTED,
)
async def retry_delivery(
    delivery_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[DeliveryService, Depends(get_delivery_service)],
):
    return await service.retry_delivery_service(delivery_id, account)
