# BankAPI V1.0 | QA test plan

## Objective and scope

Verify all 23 operations against the running FastAPI contract and detect unauthorized access, invalid state changes, missing history and incorrect INR balances. Each tester runs all 82 cases independently. The CSV is the execution record. A passing automated backend suite is supporting evidence only.

Use Postman Desktop, a private local environment per tester, the seeded SQLite demo host on port 8000 and the same application revision. Record the host, revision, Postman version, date and run ID. No production data, public exposure, load testing, direct database edits or automated resets are in scope.

## Entry criteria

- The owner has authorized a write-enabled demo run. Both testers have confirmed the host and agreed on a time window without resets or deployments.
- GET /health returns 200 and status ok. GET /openapi.json identifies BankAPI version 1.0. Both demo Tellers and the demo Admin are available.
- Each tester has a fresh environment, separate results file and permission to create synthetic records. Check that token and ID fields are empty.

## Coverage and responsibilities

| Cases | Coverage | Review lead |
| --- | --- | --- |
| QA-001 to 002 | Service identity and database readiness | Both |
| QA-003 to 013 | Teller-only registration, duplicate and invalid credentials, JWT capture, profile exposure and role checks | A |
| QA-014 to 030 | Customer lifecycle, case-insensitive email uniqueness, mobile validation, search, pagination, partial updates and deletion permissions | A |
| QA-031 to 046 | Account ownership, unique numbers, filters, zero opening balance, Admin controls and frozen account restrictions | B |
| QA-047 to 082 | Ledger access, precision, overdrafts, transfers, reconciliation, history and permanent closure | B |

A uses teller1 and B uses teller2. Each logs in separately as Admin for restricted cases. Both execute the complete sequence against their own records before comparing results. Review leads triage discrepancies in their areas. The other tester independently reproduces each fix on fresh data.

## Method and decision rules

Run in numeric order. Check status, JSON fields and types, exact monetary strings, identifiers and stated business outcomes. For expected failures, verify the error detail and subsequent state. A rejection with a changed balance fails the test. A 204 deletion must return no body. A 401 indicates missing or invalid authentication and a 403 indicates insufficient permissions.

Reconcile in paise. Starting from zero, credit 10051 and debit 1001. Rejected operations must leave 9050 and 0. Moving 2050 must produce 7000 and 2050, with the same transfer reference in both histories. Withdrawing 7000 leaves 0 and 2050. Closing the empty account must prevent reopening and incoming funds. These checks cover observable outcomes. They do not prove isolation under simultaneous writes to the same account.

## Exit criteria

- Both testers account for all cases with recorded evidence. Blocked cases require a rerun before sign-off.
- Both runs reconcile, role restrictions hold, and no Critical or High defects remain open. Lower-severity issues have a documented disposition and owner.
- Retest fixes and affected workflows. Compare both reports by case ID, reconcile disagreements and record the release decision. No pass may be inferred from another tester's results.
