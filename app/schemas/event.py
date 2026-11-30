from pydantic import BaseModel, ConfigDict, Field


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_type: str = Field(max_length=100)
    payload: dict


class EventResponse(BaseModel):
    id: int
    event_type: str
    payload: dict
