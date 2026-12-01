from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.dependency import get_endpoint_service
from app.core.security import get_current_account
from app.models.account import Account
from app.schemas.endpoint import (
    EndpointCreate,
    EndpointCreateResponse,
    EndpointResponse,
    EndpointSecretResponse,
    EndpointUpdate,
    SubscriptionsAdd,
    SubscriptionsReplace,
)
from app.services.endpoint import EndpointService

router = APIRouter()


@router.post(
    "", response_model=EndpointCreateResponse, status_code=status.HTTP_201_CREATED
)
async def create_endpoint(
    data: EndpointCreate,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.create_endpoint_service(data, account)


@router.get("", response_model=list[EndpointResponse], status_code=status.HTTP_200_OK)
async def list_endpoints(
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.get_endpoints_service(account)


@router.get(
    "/{endpoint_id}", response_model=EndpointResponse, status_code=status.HTTP_200_OK
)
async def get_endpoint(
    endpoint_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.get_endpoint_service(endpoint_id, account)


@router.patch(
    "/{endpoint_id}", response_model=EndpointResponse, status_code=status.HTTP_200_OK
)
async def update_endpoint(
    endpoint_id: int,
    data: EndpointUpdate,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.update_endpoint_service(endpoint_id, data, account)


@router.delete(
    "/{endpoint_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_endpoint(
    endpoint_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    await service.delete_endpoint_service(endpoint_id, account)


@router.post(
    "/{endpoint_id}",
    response_model=EndpointSecretResponse,
    status_code=status.HTTP_200_OK,
)
async def rotate_secret(
    endpoint_id: int,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.rotate_secret_service(endpoint_id, account)


@router.post(
    "/{endpoint_id}/subscriptions",
    response_model=EndpointResponse,
    status_code=status.HTTP_200_OK,
)
async def add_subscriptions(
    endpoint_id: int,
    data: SubscriptionsAdd,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.add_subscriptions_service(endpoint_id, data.events, account)


@router.put(
    "/{endpoint_id}/subscriptions",
    response_model=EndpointResponse,
    status_code=status.HTTP_200_OK,
)
async def replace_subscriptions(
    endpoint_id: int,
    data: SubscriptionsReplace,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.replace_subscriptions_service(
        endpoint_id, data.events, account
    )


@router.delete(
    "/{endpoint_id}/subscriptions/{event_type}",
    response_model=EndpointResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_subscription(
    endpoint_id: int,
    event_type: str,
    account: Annotated[Account, Depends(get_current_account)],
    service: Annotated[EndpointService, Depends(get_endpoint_service)],
):
    return await service.remove_subscription_service(endpoint_id, event_type, account)
