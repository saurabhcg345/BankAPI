from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select

from .. import schemas as s
from ..dependencies import DB, Page, admin, current, get, listing, save
from ..models import Account, Customer, Transaction
from ..services.ledger import history, post

router = APIRouter(dependencies=[Depends(current)])
customers = APIRouter(prefix="/customers", tags=["Customers"])
accounts = APIRouter(prefix="/accounts", tags=["Accounts"])
transactions = APIRouter(prefix="/transactions", tags=["Transactions"])
restricted = [Depends(admin)]


@customers.get("", response_model=list[s.CustomerOut])
def list_customers(db: DB, page: Page, search: str = ""):
    """Search names, email addresses and phone numbers."""
    query = select(Customer).order_by(Customer.id)
    if search:
        query = query.where(or_(*(field.icontains(search, autoescape=True)
                                  for field in (Customer.name, Customer.email, Customer.phone))))
    return listing(db, query, page)


@customers.get("/{customer_id}", response_model=s.CustomerOut)
def customer(customer_id: int, db: DB):
    """Look up a customer by ID."""
    return get(db, Customer, customer_id)


@customers.post("", response_model=s.CustomerOut, status_code=201)
def create_customer(data: s.CustomerInput, db: DB):
    """Create a customer with a unique email and an Indian mobile number."""
    return save(db, Customer(**data.model_dump()))


def update(db, customer_id, data):
    obj = get(db, Customer, customer_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(obj, field, value)
    return save(db, obj)


@customers.put("/{customer_id}", response_model=s.CustomerOut)
def replace_customer(customer_id: int, data: s.CustomerInput, db: DB):
    """Replace all three customer fields."""
    return update(db, customer_id, data)


@customers.patch("/{customer_id}", response_model=s.CustomerOut)
def edit_customer(customer_id: int, data: s.Changes, db: DB):
    """Update one or more fields. Nulls are rejected."""
    return update(db, customer_id, data)


@customers.delete("/{customer_id}", status_code=204, dependencies=restricted)
def delete_customer(customer_id: int, db: DB):
    """Admin only. Customers with any accounts cannot be removed."""
    obj = get(db, Customer, customer_id)
    if db.scalar(select(Account.id).where(Account.customer_id == customer_id)):
        raise HTTPException(409, "Customer has existing accounts")
    db.delete(obj)
    db.commit()


@customers.get("/{customer_id}/accounts", response_model=list[s.AccountOut])
def customer_accounts(customer_id: int, db: DB, page: Page):
    """List all account types for this customer."""
    get(db, Customer, customer_id)
    return listing(db, select(Account).where(Account.customer_id == customer_id).order_by(Account.id), page)


@accounts.get("", response_model=list[s.AccountOut])
def list_accounts(db: DB, page: Page, status: s.Status | None = None,
                  account_type: s.Type | None = None, search: str = ""):
    """Filter by status, type and partial account number."""
    query = select(Account).order_by(Account.id)
    if status:
        query = query.where(Account.status == status)
    if account_type:
        query = query.where(Account.account_type == account_type)
    if search:
        query = query.where(Account.account_number.icontains(search, autoescape=True))
    return listing(db, query, page)


@accounts.post("", response_model=s.AccountOut, status_code=201)
def open_account(data: s.OpenAccount, db: DB):
    """Open an Active account with zero balance."""
    get(db, Customer, data.customer_id)
    return save(db, Account(**data.model_dump()))


@accounts.get("/{account_id}", response_model=s.AccountOut)
def account(account_id: int, db: DB):
    """Read an account and its current balance."""
    return get(db, Account, account_id)


@accounts.get("/{account_id}/balance", response_model=s.Balance)
def balance(account_id: int, db: DB):
    """Return the balance in rupees."""
    return get(db, Account, account_id)


@accounts.patch("/{account_id}/status", response_model=s.AccountOut, dependencies=restricted)
def change_status(account_id: int, data: s.StatusChange, db: DB):
    """Admin only. Closure is permanent and requires zero balance."""
    obj = get(db, Account, account_id)
    if obj.status == "Closed" and data.status != "Closed":
        raise HTTPException(409, "Closed accounts cannot be reopened")
    if data.status == "Closed" and obj.balance:
        raise HTTPException(409, "Balance must be zero")
    obj.status = data.status
    return save(db, obj)


@accounts.get("/{account_id}/transactions", response_model=list[s.TransactionOut])
def account_history(account_id: int, db: DB, page: Page, kind: s.Kind | None = None):
    """Include incoming and outgoing transfers, newest first."""
    get(db, Account, account_id)
    return listing(db, history(account_id, kind), page)


def record(db, kind, data):
    entry = post(db, kind, data.account_id, int(data.amount * 100), getattr(data, "to_account_id", None))
    db.commit()
    return entry


@transactions.post("/deposit", response_model=s.TransactionOut, status_code=201)
def deposit(data: s.Payment, db: DB):
    """Credit an Active account."""
    return record(db, "deposit", data)


@transactions.post("/withdraw", response_model=s.TransactionOut, status_code=201)
def withdraw(data: s.Payment, db: DB):
    """Debit available funds from an Active account."""
    return record(db, "withdraw", data)


@transactions.post("/transfer", response_model=s.TransactionOut, status_code=201)
def transfer(data: s.Transfer, db: DB):
    """Atomically move INR from account_id to to_account_id."""
    return record(db, "transfer", data)


@transactions.get("", response_model=list[s.TransactionOut])
def ledger(db: DB, page: Page, account_id: int | None = None,
           kind: s.Kind | None = None, reference: str | None = None):
    """Filter newest entries by account, kind or exact reference."""
    return listing(db, history(account_id, kind, reference), page)


@transactions.get("/{transaction_id}", response_model=s.TransactionOut)
def transaction(transaction_id: int, db: DB):
    """Retrieve one recorded transaction."""
    return get(db, Transaction, transaction_id)


for group in (customers, accounts, transactions):
    router.include_router(group)
