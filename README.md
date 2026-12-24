# BankAPI V1.0

**BankAPI is an educational banking simulation using synthetic data. It is not a production banking system.** Use it to practice REST API development and independent QA testing. Never enter real customer details, move real money or expose the local development configuration to the public internet.

## Features

- 23 local HTTP operations for authentication, customers, accounts, payments and service health.
- JWT bearer authentication and Argon2 password hashing. Local registration creates Tellers. Production disables registration. Only Admins can delete customers or manage account status.
- Savings and Current accounts with Active, Frozen and Closed states. The API rejects overdrafts, self-transfers and transactions involving inactive accounts.
- Atomic INR transfers, integer paise storage, timestamped history and searchable, paginated lists.
- A repeatable seed dataset, isolated pytest suite and Postman package for two testers.

## Architecture

| Component | Responsibility |
| --- | --- |
| [FastAPI entry point](app/main.py) and [routers](app/routers/) | Route requests, handle errors and publish OpenAPI documentation |
| [Schemas](app/schemas.py) | Validate inputs and format responses with Pydantic |
| [Security](app/security.py), [configuration](app/config.py) and [dependencies](app/dependencies.py) | Load local settings, issue tokens, check roles and manage request sessions |
| [Ledger](app/services/ledger.py) | Check banking rules and stage balance changes and transaction records together |
| [Database](app/database.py) and [models](app/models.py) | Map relational tables through SQLAlchemy and serialize SQLite writes before balance checks |

## Install with Python 3.12

From the project root, choose one environment. For PowerShell with Conda, skip the create command if bankapi already exists.

```powershell
conda create -n bankapi python=3.12
conda activate bankapi
```

Alternatively, use a Python 3.12 virtual environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux use `python3.12 -m venv .venv` followed by `source .venv/bin/activate`.

Install the runtime and test dependencies. Generate a private JWT secret once per local installation. The second command creates a new file and refuses to overwrite an existing one.

```shell
python -m pip install -r requirements.txt
python -c "import secrets; open('.env','x').write('JWT_SECRET='+secrets.token_hex(32))"
```

See [.env.example](.env.example) for configuration. Set `TOKEN_MINUTES` to a positive integer to override the 60-minute default. Keep `.env`, `bank.db`, tokens and populated Postman exports private.

## Seed and start the server

```shell
python -m scripts.seed_data
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Seeding creates tables and inserts 3 users, 100 customers, 150 accounts and 500 transactions atomically. Subsequent runs recognize BANK-DEMO-0001, preserve edits and check all balances. Seed before registering demo usernames.

Open [Swagger](http://localhost:8000/docs), [ReDoc](http://localhost:8000/redoc) or [health](http://localhost:8000/health). Import http://localhost:8000/openapi.json into Postman. Stop with Ctrl+C.

For trusted LAN testing only, use this command in place of the localhost command.

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Use ipconfig to find the host's private IPv4 address. The other tester uses http://<host-ip>:8000/docs and http://<host-ip>:8000/api/v1. Restrict inbound TCP 8000 to the tester on the private network. Do not forward ports, expose publicly or use real passwords. HTTP is unencrypted and public registration grants Teller access.

## Render hosting for an educational simulation

Use one Linux Python 3.12 web service with a writable project directory. Keep all data synthetic. The production setting restricts access to three preconfigured users. It does not make this application suitable for real banking. Use HTTPS for every remote request. The API has no built-in login rate limiter. Restrict access and apply login rate limits at the network edge before public exposure.

### Environment

Set these values in the service environment before starting. Keep secrets out of source control, build commands, screenshots and shared Postman exports.

| Variable | Production setting |
| --- | --- |
| `APP_ENV` | `production`. Startup fails if the Render marker `RENDER` is present without production mode. |
| `JWT_SECRET` | A unique random signing key. Generate one with `python -c "import secrets; print(secrets.token_hex(32))"` on a trusted machine. At least 32 characters and 12 distinct characters are required. |
| `ADMIN_PASSWORD` | Private password for admin |
| `TELLER1_PASSWORD` | Private password for teller1 |
| `TELLER2_PASSWORD` | Private password for teller2 |
| `TOKEN_MINUTES` | Optional positive integer, default 60 |

Generate each password independently with a password manager. Use 16 to 128 characters, at least eight distinct characters and three of uppercase, lowercase, digits and symbols. Whitespace, the demo password prefix DemoBank, duplicate passwords and reuse of the signing key are rejected. Production selected via the service environment skips the local .env file.

### Build and start

Build command

```sh
python -m pip install -r requirements.txt
```

Start command

```sh
python -m scripts.seed_data && exec python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --workers 1
```

Set the health check path to `/health`. Seed at runtime on every start so the database is created on the same filesystem as the server. A failed seed stops the command before Uvicorn starts.

Production uses `bank.production.db`, separate from local `bank.db`. **Ephemeral storage can lose all changes when an instance restarts or is replaced.** An empty database receives fresh synthetic data. Do not scale across instances or rely on this storage for durable records. If the file survives, seeding preserves banking data and updates changed passwords. Startup verifies the three accounts, roles and passwords. Rotate JWT_SECRET as well to invalidate outstanding tokens after a credential change.

For a hosted smoke check, confirm `GET /health` returns HTTP 200, registration is absent from `/docs` and `POST /api/v1/auth/register` returns 404. Use a private credential for `POST /api/v1/auth/login`, then verify the role with `GET /api/v1/auth/me`. The full Postman workflow assumes local registration and demo credentials. Run it only in development.

## Local demo credentials

Local seeding uses the following defaults when the corresponding password variables are empty. Override them before the first seed to customize local passwords. Rerunning a local seed preserves existing users.

**These credentials are public. Never use them in a public deployment or reuse them for other services.** Anyone with access to the demo can log in as Admin.

| Username | Role | Demo password |
| --- | --- | --- |
| admin | Admin | DemoBank!42 |
| teller1 | Teller | DemoBank!42 |
| teller2 | Teller | DemoBank!42 |

## Postman and manual QA

1. Import the [collection](postman/BankAPI.postman_collection.json) and [environment](postman/BankAPI_Local.postman_environment.json) in Postman Desktop. Use the supplied collection for scripted checks. Importing OpenAPI alone omits the QA scripts.
2. Each tester selects a separate private copy of BankAPI Local. Keep `base_url` at `http://localhost:8000` or use the trusted LAN host without a path or trailing slash. Set `teller_username` to `teller1` or `teller2`.
3. Run System for a read-only smoke check. On an authorized demo database, run all 82 requests once in order. Registration initializes a unique run. The login scripts capture Teller and Admin tokens automatically. The full run writes synthetic data, deletes a disposable customer and permanently closes a test account.
4. Follow the [tester guide](qa/TESTER_GUIDE.md) and [test plan](qa/TEST_PLAN.md). Save private copies of the [82 test cases](qa/TEST_CASES.csv) and [defect register](qa/DEFECT_REGISTER.csv). Record observed results and redact credentials and tokens from evidence.

## Try individual requests

For these standalone examples only, define `base` as `http://localhost:8000/api/v1`. Keep the supplied collection's `base_url` unchanged.

1. POST {{base}}/auth/login with JSON `{"username":"teller1","password":"DemoBank!42"}`. Local usernames are admin (Admin), teller1 and teller2 (Teller). All three use DemoBank!42.
2. Copy access_token into Postman's Bearer Token field or Swagger's Authorize dialog. GET {{base}}/auth/me verifies your role. POST /auth/register uses the same JSON shape and creates Tellers only.
3. POST /customers with `{"name":"Anita Rao","email":"qa1@example.com","phone":"9000000001"}`. Use a different email for each tester. PUT replaces all fields and PATCH accepts a subset.
4. POST /accounts with `{"customer_id":101,"account_type":"Savings"}`. Substitute the returned customer ID. Open a second account with type Current. Use returned numeric IDs in the following examples.
5. POST /transactions/deposit with `{"account_id":151,"amount":"100.50"}`. Use the same format for /transactions/withdraw.
6. POST /transactions/transfer with `{"account_id":151,"to_account_id":152,"amount":"25.25"}`. Check GET /accounts/151/balance and /accounts/152/transactions. A single transfer appears in both histories. Repeating a successful POST moves funds again.
7. Only admin can PATCH /accounts/151/status with `{"status":"Frozen"}` or DELETE /customers/{customer_id}. Active restores a frozen account. Closed is permanent and requires zero balance. Even closed accounts prevent customer deletion.

Amounts are stored as integer paise and returned as fixed two-place INR strings. Send decimal strings for exact input. Maximum balance and payment are 9999999999999.99 INR. Timestamps use UTC. SQLite serializes writes before balance checks. Session close rolls back uncommitted changes.

Lists accept page (default 1) and size (default 20, maximum 100). Try /customers?search=rao, /accounts?status=Active&account_type=Savings or /transactions?account_id=1&kind=transfer. Accounts also support partial account number search and transactions accept exact reference. Errors use `{"detail":"Insufficient balance"}` with the corresponding HTTP status.

## Automated tests

Run the consolidated suite from the project root with the environment active. Each test uses a temporary SQLite database and a test secret. A running server and seeded database are unnecessary.

```shell
python -m pytest -q tests/test_bankapi.py
```

## License

Released under the [MIT License](LICENSE).
