from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(default="Teller")


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(index=True)
    email: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    phone: Mapped[str]


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint("balance BETWEEN 0 AND 999999999999999"),
        CheckConstraint("status IN ('Active','Frozen','Closed')"),
        CheckConstraint("account_type IN ('Savings','Current')"),
        CheckConstraint("status != 'Closed' OR balance = 0"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    account_number: Mapped[str] = mapped_column(unique=True, default=lambda: uuid4().hex[:16].upper())
    account_type: Mapped[str]
    status: Mapped[str] = mapped_column(default="Active", index=True)
    balance: Mapped[int] = mapped_column(default=0)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (CheckConstraint("amount > 0"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(unique=True, default=lambda: uuid4().hex)
    kind: Mapped[str] = mapped_column(index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    to_account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), index=True)
    amount: Mapped[int]
    timestamp: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), index=True)

