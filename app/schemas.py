from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Status = Literal["Active", "Frozen", "Closed"]
Type = Literal["Savings", "Current"]
Kind = Literal["deposit", "withdraw", "transfer"]
Name = Annotated[str, Field(min_length=2, max_length=100, examples=["Anita Rao"])]
Phone = Annotated[str, Field(pattern=r"^[6-9][0-9]{9}$", examples=["9000000001"])]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(Payload):
    username: str = Field(pattern=r"^[a-zA-Z0-9_]{3,40}$", examples=["teller1"])
    password: str = Field(min_length=8, max_length=128, examples=["DemoBank!42"])


class Profile(BaseModel):
    id: int
    username: str
    role: Literal["Admin", "Teller"]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CustomerInput(Payload):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: Name
    email: EmailStr
    phone: Phone


class Changes(Payload):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: Name | None = None
    email: EmailStr | None = None
    phone: Phone | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        if not self.model_fields_set or None in self.model_dump(exclude_unset=True).values():
            raise ValueError("Supply at least one field and omit nulls")
        return self


class CustomerOut(CustomerInput):
    id: int


class OpenAccount(Payload):
    customer_id: int = Field(gt=0, examples=[1])
    account_type: Type


class StatusChange(Payload):
    status: Status


class Payment(Payload):
    account_id: int = Field(gt=0, examples=[1])
    amount: Decimal = Field(gt=0, max_digits=15, decimal_places=2, examples=["125.50"],
                            description="INR with at most two fractional digits")


class Transfer(Payment):
    to_account_id: int = Field(gt=0, examples=[2])


class Money(BaseModel):
    currency: Literal["INR"] = "INR"

    @field_validator("balance", "amount", mode="before", check_fields=False)
    @classmethod
    def rupees(cls, value):
        return f"{Decimal(value) / 100:.2f}"


class Balance(Money):
    id: int
    balance: str


class AccountOut(Balance):
    customer_id: int
    account_number: str
    account_type: Type
    status: Status


class TransactionOut(Money):
    id: int
    reference: str
    kind: Kind
    account_id: int
    to_account_id: int | None
    amount: str
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def utc(cls, value):
        return value.replace(tzinfo=timezone.utc)


class Error(BaseModel):
    detail: str
