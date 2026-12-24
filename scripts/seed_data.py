from datetime import datetime, timedelta, timezone
from random import Random

from faker import Faker
from sqlalchemy import func, select

from app.config import DATABASE, PRODUCTION
from app.database import Base, connect, writer
from app.models import Account, Customer, Transaction, User
from app.security import SEED_ROLES, passwords, seed_credentials
from app.services.ledger import post


def seed(db):
    credentials = seed_credentials()
    if db.scalar(select(Transaction.id).where(Transaction.reference == "BANK-DEMO-0001")):
        if PRODUCTION:
            users = {user.username: user for user in db.scalars(select(User))}
            if {name: user.role for name, user in users.items()} != SEED_ROLES:
                raise RuntimeError("Unexpected production user set")
            for name, user in users.items():
                if not passwords.verify(credentials[name], user.password_hash):
                    user.password_hash = passwords.hash(credentials[name])
            db.commit()
        return
    fake = Faker("en_IN")
    fake.seed_instance(42)
    rng = Random(42)
    for username, role in SEED_ROLES.items():
        db.add(User(username=username, role=role,
                    password_hash=passwords.hash(credentials[username])))
    customers = [Customer(name=fake.name(), email=f"demo{i}@example.com", phone=str(9000000000 + i))
                 for i in range(100)]
    db.add_all(customers)
    db.flush()
    accounts = [Account(customer_id=customers[i % 100].id,
                        account_type="Savings" if i < 100 else "Current")
                for i in range(150)]
    db.add_all(accounts)
    db.flush()
    start = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=501)
    for i in range(500):
        if i < 150:
            entry = post(db, "deposit", accounts[i].id, rng.randint(1000000, 5000000))
        else:
            source, target = rng.sample(accounts, 2)
            kind = rng.choice(["deposit", "withdraw", "transfer"]) if source.balance else "deposit"
            amount = rng.randint(1, 50000)
            if kind != "deposit":
                amount = min(amount, source.balance)
            entry = post(db, kind, source.id, amount, target.id if kind == "transfer" else None)
        entry.timestamp = start + timedelta(hours=i)
        entry.reference = f"BANK-DEMO-{i+1:04d}"
    db.commit()


def verify(db):
    balances = {key: 0 for key in db.scalars(select(Account.id))}
    for entry in db.scalars(select(Transaction).order_by(Transaction.id)):
        balances[entry.account_id] += entry.amount if entry.kind == "deposit" else -entry.amount
        if entry.kind == "transfer":
            balances[entry.to_account_id] += entry.amount
    for account in db.scalars(select(Account)):
        if account.balance != balances[account.id]:
            raise RuntimeError(f"Balance mismatch for account {account.id}")
    print("All balances reconcile.")
    for model in (User, Customer, Account, Transaction):
        print(model.__tablename__, db.scalar(select(func.count()).select_from(model)))


if __name__ == "__main__":
    engine = connect(DATABASE)
    Base.metadata.create_all(engine)
    with writer(engine) as db:
        seed(db)
        verify(db)
