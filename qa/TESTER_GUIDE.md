# BankAPI V1.0 | Postman tester guide

## Connect and import

1. Use Postman Desktop. Import both JSON files from postman/ using Import > Files. Select BankAPI Local and duplicate it privately as BankAPI A or BankAPI B. Keep a private copy of TEST_CASES.csv and DEFECT_REGISTER.csv per tester.
2. On the server PC keep base_url at http://localhost:8000. On another trusted LAN PC use the server's private IPv4 address, for example http://192.168.1.25:8000. Omit the trailing slash and API path. The collection supplies /api/v1 for business operations.
3. The host operator can identify the private address with ipconfig. LAN access requires a listener on the private interface or 0.0.0.0 and inbound TCP 8000 restricted to trusted testers. Never use 0.0.0.0 as the client address. Do not forward ports or expose this HTTP service publicly.
4. Run only the System folder for a read-only connectivity check. If localhost works but LAN fails, check the host address, listener, network isolation and private firewall scope with the operator. Confirm /docs and /openapi.json correspond to the intended demo instance.

## Identity and data isolation

Set teller_username to teller1 for A or teller2 for B. Both use admin_username admin and demo_password DemoBank!42. These are synthetic logins. Do not use personal credentials. Keep environment values local. Never share a populated environment or unredacted Authorization headers, login responses or console logs.

QA-003 starts a new run, clears captured values and generates a unique run_id for registration and email addresses. QA-010 and QA-012 log in and capture teller_token and admin_token respectively. Requests select their own authorization. Leave intentional missing or invalid credentials unchanged. Verify the identities in QA-011 and QA-013. If a token expires, repeat the appropriate successful login and profile check only.

The two Tellers share visibility. Never copy IDs between runs, select existing records from a list, edit seeded customers or reuse another tester's environment. Keep one active run per environment and disable iteration data overrides. The numeric placeholders in raw bodies resolve at send time.

## Execute and record

- The full collection writes data. Run it only on the authorized demo instance. Use one iteration, default order and no parallel requests within a run. For manual execution use Send once per case. Keep variable changes locally if you need to inspect them after the run.
- Use the QA number in each request to find its CSV row. Verify the returned status and post-response tests. Check actual balances against TEST_PLAN.md. Expected 4xx responses count as passes only when the stated rejection and state checks hold.
- QA-027 creates the disposable customer. QA-028 checks Teller denial and QA-029 deletes only that disposable customer as Admin. Before manual deletion confirm disposable_id differs from customer_id. The source Savings account is closed near the end. The Current account retains INR 20.50. The registered Teller, primary customer, accounts and ledger remain in the demo database.
- Stop on a setup failure, unexpected success, wrong owner or balance mismatch. Mark dependent cases Blocked. A timed-out write may have committed. Read the account and history before deciding how to proceed. Never retry a payment blindly. For a clean rerun save your evidence first and start a fresh sequence. Do not reseed or reset the database.
- Record Tester, Actual_Result and Status in your own CSV. Use Passed, Failed or Blocked for assessed cases. Leave untouched rows Not Executed. Include run ID, observed HTTP status, relevant sanitized values and evidence location in Remarks. Preserve the original templates.

## Report defects

Use a unique ID such as A-001 or B-001 and link it to the case in both files. Include the module, concise symptom, host and build, run ID, prerequisites, ordered reproduction steps, sanitized request and response, expected and actual outcomes, reporter and ISO date. Attach redacted evidence and set Status to Open. Use Critical for unauthorized access or money integrity failures, High for blocked core workflows, Medium for limited functional impact and Low for minor presentation issues. Assign priority separately according to urgency. Compare reports after independent execution, link duplicates and retain both sets of evidence. Record fix version and retest outcome before closing.
