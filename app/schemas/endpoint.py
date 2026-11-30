from pydantic import BaseModel, ConfigDict, Field, HttpUrl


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
