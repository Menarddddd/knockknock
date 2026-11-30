from typing import Annotated
from pydantic import (
    BaseModel,
    AfterValidator,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
)

NormalizedEmail = Annotated[
    EmailStr,
    BeforeValidator(lambda v: v.strip() if isinstance(v, str) else v),
    AfterValidator(lambda v: v.lower()),
    Field(min_length=8, max_length=255),
]


class AccountBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(max_length=100)
    email: NormalizedEmail


class AccountCreate(AccountBase):
    pass


class AccountCreateResponse(AccountBase):
    id: int
    api_key: str


class AccountResponse(AccountBase):
    id: int


class AccountAPIKeyResponse(BaseModel):
    api_key: str


class AccountUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, max_length=100)
    email: NormalizedEmail | None = None


class AccountDelete(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: NormalizedEmail
