from fastapi import HTTPException
from sqlalchemy import or_, select

from ..dependencies import get
from ..models import Account, Transaction


def post(db, kind, account_id, paise, to_account_id=None):
    """Stage one ledger entry and its balance changes in the caller's transaction."""
    if paise <= 0:
        raise HTTPException(400, "Amount must be positive")
    if account_id == to_account_id:
        raise HTTPException(400, "Choose two different accounts")
    source = get(db, Account, account_id)
    target = get(db, Account, to_account_id) if kind == "transfer" else None
    if source.status != "Active" or (target and target.status != "Active"):
        raise HTTPException(400, "All accounts must be Active")
    if kind != "deposit" and source.balance < paise:
        raise HTTPException(400, "Insufficient balance")
    credit = source if kind == "deposit" else target
    if credit and credit.balance + paise > 999999999999999:
        raise HTTPException(400, "Balance limit exceeded")
    if kind != "deposit":
        source.balance -= paise
    if credit:
        credit.balance += paise
    entry = Transaction(kind=kind, account_id=account_id, to_account_id=to_account_id, amount=paise)
    db.add(entry)
    return entry


def history(account_id=None, kind=None, reference=None):
    query = select(Transaction).order_by(Transaction.timestamp.desc(), Transaction.id.desc())
    if account_id is not None:
        query = query.where(or_(Transaction.account_id == account_id,
                                Transaction.to_account_id == account_id))
    if kind:
        query = query.where(Transaction.kind == kind)
    if reference:
        query = query.where(Transaction.reference == reference)
    return query
