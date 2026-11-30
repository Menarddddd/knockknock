from datetime import datetime
from pydantic import BaseModel, ConfigDict
from app.models.delivery import DeliveryStatus


class DeliveryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    endpoint_id: int
    status: DeliveryStatus
    attempt_count: int
    response_status_code: int | None
    error_message: str | None
    last_attempt_at: datetime | None
    created_at: datetime
