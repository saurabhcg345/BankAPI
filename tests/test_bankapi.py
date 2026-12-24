import os
import secrets
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

os.environ["JWT_SECRET"] = secrets.token_hex(32)

from app.database import writer
from app.main import create_app
from app.models import User
from app.security import passwords

V = "/api/v1"
C, A, T = [V + p for p in ("/customers", "/accounts", "/transactions")]
LOGIN = {"username": "tester", "password": "TestOnly!42"}
PERSON = {"name": "Anita Rao", "email": "anita@example.com", "phone": "9000000001"}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "test.db")) as c:
        yield c


def login(c, username):
    result = c.post(V + "/auth/login", json={**LOGIN, "username": username})
    assert result.status_code == 200
    c.headers["Authorization"] = "Bearer " + result.json()["access_token"]


@pytest.fixture
def bank(client):
    with writer(client.app.state.engine) as db:
        db.add(User(username="admin", role="Admin", password_hash=passwords.hash(LOGIN["password"])))
        db.commit()
    login(client, "admin")
    assert client.post(C, json=PERSON).status_code == 201
    for kind in ("Savings", "Current"):
        r = client.post(A, json={"customer_id": 1, "account_type": kind})
        assert r.status_code == 201 and r.json()["balance"] == "0.00"
    return client


def pay(c, kind, amount, target=2):
    data = {"account_id": 1, "amount": amount}
    if kind == "transfer":
        data["to_account_id"] = target
    return c.post(T + "/" + kind, json=data)


def balances(c):
    return [c.get(f"{A}/{i}/balance").json()["balance"] for i in (1, 2)]


def test_smoke(client):
    for path in ("/", "/health", "/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 200
    for path in (A, C, T, V + "/auth/me"):
        assert client.get(path).status_code == 401


def test_auth(client):
    url = V + "/auth/register"
    assert client.post(url, json={**LOGIN, "role": "Admin"}).status_code == 422
    r = client.post(url, json=LOGIN)
    assert r.status_code == 201 and "password" not in r.text
    assert client.post(url, json=LOGIN).status_code == 409
    assert client.post(V + "/auth/login", json={**LOGIN, "password": "incorrect"}).status_code == 401
    login(client, "tester")
    assert client.get(V + "/auth/me").json()["role"] == "Teller"
    assert client.post(C, json=PERSON).status_code == 201
    assert client.delete(C + "/1").status_code == 403
    assert client.patch(A + "/1/status", json={"status": "Frozen"}).status_code == 403


def test_customers(bank):
    assert bank.post(C, json={**PERSON, "email": "ANITA@example.com"}).status_code == 409
    assert bank.delete(C + "/1").status_code == 409
    assert bank.patch(C + "/1", json={"name": "Maya Rao"}).json()["name"] == "Maya Rao"
    assert bank.get(C + "?search=maya&size=1").json()[0]["id"] == 1
    assert bank.put(C + "/1", json=PERSON).status_code == 200
    assert len(bank.get(C + "/1/accounts").json()) == 2
    assert bank.get(A + "?page=2&size=1").json()[0]["id"] == 2
    assert bank.post(C, json={**PERSON, "email": "b@example.com"}).status_code == 201
    assert bank.delete(C + "/2").status_code == 204
    assert bank.get(C + "/2").status_code == 404


def test_payments(bank):
    assert pay(bank, "deposit", "100.51").status_code == 201
    assert pay(bank, "withdraw", 10).status_code == 201
    entry = pay(bank, "transfer", "20.50").json()
    assert entry["amount"] == "20.50"
    assert bank.get(T + "/3").json() == entry
    assert bank.get(A + "/2/transactions").json() == [entry]
    assert bank.get(T, params={"reference": entry["reference"]}).json() == [entry]
    for kind in ("withdraw", "transfer"):
        assert pay(bank, kind, 71).status_code == 400
    assert pay(bank, "transfer", 1, 1).status_code == 400
    assert pay(bank, "transfer", 1, 999).status_code == 404
    assert len(bank.get(T).json()) == 3
    assert balances(bank) == ["70.01", "20.50"]


def test_invalid_amounts(bank):
    for kind in ("deposit", "withdraw", "transfer"):
        for amount in (0, -1, "0.001", "NaN", True):
            assert pay(bank, kind, amount).status_code == 422
    assert bank.get(T).json() == []


def test_status(bank):
    pay(bank, "deposit", 5)
    assert bank.patch(A + "/1/status", json={"status": "Closed"}).status_code == 409
    for status in ("Frozen", "Closed"):
        assert bank.patch(A + "/2/status", json={"status": status}).status_code == 200
        assert pay(bank, "transfer", 3).status_code == 400
        assert bank.post(T + "/deposit", json={"account_id": 2, "amount": 1}).status_code == 400
    assert balances(bank) == ["5.00", "0.00"]


def test_concurrent_withdrawals(bank):
    pay(bank, "deposit", 100)
    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda _: pay(bank, "withdraw", 40).status_code, range(5)))
    assert sorted(codes) == [201, 201, 400, 400, 400]
    assert balances(bank) == ["20.00", "0.00"]
