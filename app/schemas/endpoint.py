from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class EndpointBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: HttpUrl
    subscribed_events: list[str] = Field(default_factory=list)


class EndpointCreate(EndpointBase):
    pass


class EndpointCreateResponse(EndpointBase):
    id: int
    secret_key: str


class EndpointSecretResponse(BaseModel):
    id: int
    secret_key: str


class EndpointResponse(EndpointBase):
    id: int
    is_active: bool


class EndpointUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: HttpUrl | None = None
    subscribed_events: list[str] | None = None
    is_active: bool | None = None


EventName = Annotated[str, Field(min_length=1, max_length=100)]


def _normalize(v: list[str]) -> list[str]:
    seen: list[str] = []
    for name in v:
        name = name.strip()
        if name and name not in seen:
            seen.append(name)
    return seen


class SubscriptionsAdd(BaseModel):
    events: list[EventName] = Field(min_length=1, max_length=100)

    @field_validator("events")
    @classmethod
    def normalize(cls, v: list[str]) -> list[str]:
        return _normalize(v)


class SubscriptionsReplace(BaseModel):
    events: list[EventName] = Field(default_factory=list, max_length=100)

    @field_validator("events")
    @classmethod
    def normalize(cls, v: list[str]) -> list[str]:
        return _normalize(v)
