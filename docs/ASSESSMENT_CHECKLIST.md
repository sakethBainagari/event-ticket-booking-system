# Assessment submission checklist

Audited on 13 December 2026 against the requirements supplied in the project conversation and the final submission brief. The original Incubyte assignment document or official link was unavailable. Exact conformity to its wording, original submission format, and any additional requirements remains open. The executable results below refer to the working-tree candidate described in the [test report](TEST_REPORT.md).

## Application requirements

| Requirement | Status | Evidence |
|---|---|---|
| Python/FastAPI REST backend and validation | Verified | FastAPI routes, Pydantic request schemas, strict quantity validation and API tests in `backend/`. |
| Persistent database and schema management | Verified | SQLAlchemy, SQLite file, per-connection foreign keys, three Alembic migrations, fresh install and full migration round trip. |
| Registration — POST /api/auth/register | Verified | Normalized unique email, required fields, password validation, Argon2id hashing, public response, and rejection of client-assigned role; registration tests. |
| Login — POST /api/auth/login | Verified | Signed JWT with expiration, same invalid-credential response, and public identity for regular users and admins; login and login-contract tests. |
| Current user, roles and admin provisioning | Verified | 401 on missing/invalid/expired tokens, owner checks, 403 on forbidden admin actions, admin CLI with hidden input; current-user, admin access and CLI tests. |
| Event creation — POST /api/events | Verified | Admin-only; required fields and unique code; rejects invalid event data without writes. |
| Event listing — GET /api/events | Verified | Requires authentication, excludes past events, sorts by UTC event date then ID. |
| Search — GET /api/events/search | Verified | All seven filters, combined conditions, literal wildcard characters, range validation and empty results; search tests. |
| Event update — PUT /api/events/{id} | Verified | Full update, unique code, authorized caller, 404 for missing event, optional atomic seat-count precondition, preserved draft on 409. |
| Event deletion — DELETE /api/events/{id} | Verified | 204 for eligible removal; 409 and restrictive FK preserve confirmed and cancelled booking history. |
| Seat additions — POST /api/events/{id}/add-seats | Verified | Admin-only positive whole-number increment in a SQL update, no lost concurrent additions. |
| Ticket booking — POST /api/events/{id}/book | Verified | Positive integer quantity, authenticated owner, server-calculated paise total and historical unit price, rejection of sold-out, insufficient, started and nonexistent events. Exact-capacity booking succeeds. |
| Booking history — GET /api/bookings/me | Verified | Own records only, both statuses, event details, original monetary amounts, UTC timestamps and stable newest-first order. |
| Cancellation — POST /api/bookings/{id}/cancel | Verified | Owner only, once before the event starts, cancelled timestamp, retained record and exact seat restoration. |
| Inventory and failures | Verified for tested cases | Concurrent booking/cancellation, addition/booking and deletion/booking races, overflow checks, and forced rollback tests in `test_bookings.py`. Scope of metadata edits is documented in the README. |
| User SPA | Verified | React/TypeScript/Vite; registration, login, protected discovery, filters, booking, history, cancellation, logout, and expiry. Component tests plus Stage D Chrome verification. |
| Administrator SPA | Verified | Role-gated navigation, creation, edit, inventory conflict review, seat additions, deletion and conflict messages; component and browser checks. |
| Responsive and accessible interactions | Verified for tested cases | Five widths, dialog keyboard focus, labelled form controls, loading/error/empty states. This is a functional check rather than a formal accessibility certification. |

## Engineering and submission artifacts

| Requirement | Status | Evidence or outstanding action |
|---|---|---|
| Genuine TDD checkpoints | Evidenced for inspected milestones | Test commits precede corresponding implementation commits below. Actual RED and GREEN executions for major phases were observed in the development session. Git alone cannot prove each historical execution. |
| Meaningful Git history | Present | 34 commits through `9b5eaeb`. Git history was inspected without amendment. |
| AI disclosure in README | Present | My AI Usage identifies planning, tests, implementation, debugging, documentation and verification. The ChatGPT planning conversation remains a separate artifact to supply. |
| Mandatory AI co-authorship | **Partial** | 5 of 34 commits have the Codex trailer. Of the 29 without it, the initial 3 setup commits have no established AI contribution; the following 26 cover documented AI-assisted work from the health tests through the README disclosure. AI wording in a subject does not supply a trailer. |
| Complete AI histories or accepted share links | **Missing from repository** | The local `prompts/` directory is empty. No committed session export or supported share link was found. Preserve the Codex session and the separate ChatGPT planning conversation before submission. |
| Evaluator README | Present | Overview, features, structure, stack, setup, runtime configuration, API reference, transaction design, limitations, screenshots, results and AI disclosure. |
| Genuine application screenshots | Present | Six PNGs in `screenshots/`, linked with relative paths. Captured with synthetic accounts during Stage D. |
| Actual test report and clean setup | Verified | [Test report](TEST_REPORT.md), including new isolated installation, 138 passing tests, coverage, migration check, startup and admin login. |
| Original assignment and delivery instructions | **Unverified** | Compare the original document before certifying completeness. No deployment, external submission or Git push was performed. |

### Selected RED → GREEN commits

| Behaviour | RED | GREEN |
|---|---|---|
| Health endpoint | `1dd2c3c` | `82c129f` |
| User model and migration | `9cd3a1c` | `3ba9bb6` |
| Registration | `bb497d7` | `bdc25c8` |
| Login | `9ff09a7` | `0a2ac1d` |
| Event management | `c3ecea8` | `0c2fec8` |
| Search | `04b83b2` | `fb5edba` |
| Booking and cancellation | `b91f1d4` | `dc74097` |
| User and administrator frontend | `7d958e3` | `ac4d4ac` |
| Stale inventory regression | `f3f21a0` | `9b5eaeb` |

The five commits bearing the Codex co-author trailer are `d6d7267`, `7d958e3`, `ac4d4ac`, `f3f21a0` and `9b5eaeb`. The following commits cover documented AI-assisted work and lack the trailer, in development order.

~~~text
1dd2c3c87bc825da19e2fa7bdc7b9d467597e709 Add health check test
82c129f04fab4c0d95520c1d60bc24d9b111f892 Implement health check endpoint
6032e85a490191d51a4d6769931722b254cbc417 Added SQLite engine test
560d09946ebdeb46fc2b5dd4aa6739c7c68e8cd8 Add configurable database engine
f7191b901983ca70ac958e7034fcd1a9dc832235 Add database session lifecycle tests
4f87ebcc17aa0342ec62bcceaa4b42f1530c3b45 Add database session dependency
ff55395e696c632ea557197f12249284e931354a Configure SQLAlchemy base and Alembic
9cd3a1ce9470bbe770426f7919dae9ed4cc68901 Add user model tests
3ba9bb68233f431898582f07ddd9c0abe0def23d Create user model and migration
d6d79d34010b4b44cb6cd4491703e0615cec3f17 Test password hashing
db1a1d88d160ed152f2be94317088faba9470fc5 Add Argon2 password hashing
bb497d7a9fcf0f350d8de4653b8962f5d7e1f04a Test user registration
bdc25c8cd40f041cbd14b8a9a00ba3573542a8cb Implement user registration
9ff09a79bf0b404e28ddd3962c42f17408f41d75 Test login and access tokens
0a2ac1de518baa873b4e5459697620c134eef3f0 Implement user login
4548f75f598b69f07a4ca6ffd9b3ee349d2fe86c Add current user authentication tests
8fcdd47b04307cebb09f9667ffc22105641383cc Authenticate requests with bearer tokens
58708e1d0f8e0d8d84352fd4e9a1a162f62470b9 Add administrator authorization tests
8c5880f7112a214b3a27aefa047a2616f29761f2 Implement admin authorization and account creation using ai
c3ecea820e6f86ec7dd0715d70d94962c2044f25 Add event management tests using ai for this backend
0c2fec8e8fe2eaf2be98cfc652d7a25a55fb1939 Implement event management
04b83b26689d52cd8ac5b35326f420146795d762 Add event search tests used ai for testing
fb5edba9b4b7107a13d9f456d9dd4b7c5c92824c Implement event search and filtering using ai for code and testing backend
b91f1d4ccb90ed0ff42afa0a128b6826df575cf0 Add booking and cancellation tests
dc740971cd3d326fb4cd85b02f771c055cd6dfaa Implement booking and cancellation
1613875d9bf534bf26522e12859ba090f6144f05 Update README with AI usage details
~~~

The three setup commits below also lack trailers. Their AI involvement is unconfirmed.

~~~text
192e2589b3e4d9704f6f5531140d6e50fc3f903c First commit
5e1ee303b247d005f16496e7357f08125fbfe392 configure backend dependencies
1d8c30391946012e1aec889741cbbf3316ae8d18 Configure pytest environment
~~~

### Repository hygiene and pending work

- At audit start the tracked snapshot contained 65 files. History-path checks found no tracked private environment files, SQLite databases, virtual environments, node_modules, build output, private-key files or submission bundles. Local generated files are ignored. No obvious unrelated temporary or unused project artifact was identified; the empty Alembic versions placeholder is harmless.
- Pattern checks of tracked/reachable content for common token and private-key signatures, plus a working-tree check for hardcoded user-specific paths and signing-key literals, produced no matches. Pattern scans do not prove the absence of arbitrary secrets.
- **Password-length change:** three pre-existing working-tree edits lower the minimum for new passwords from 15 to 8 in the API and registration UI and add two boundary cases. The admin CLI shares registration validation. The 128-character upper bound and nonblank rule remain. The clean copy used these edits, and the two new cases passed. Review and include them for the submitted source to match the README and 113-test backend result.
- Submission-preparation changes comprise the README, this checklist and the test report. No application features, dependencies, or history were changed during this audit.

### Preserve the AI histories

1. After the final Codex response has been saved, locate the original session file in the local Codex sessions store. Match the thread identifier for **this** conversation, including its continuation across all project phases. Preserve the whole original file privately, with its original extension. Compare the source and archived copy with PowerShell `Get-FileHash`; matching SHA-256 hashes verify a byte-for-byte copy.
2. For the submission, use the complete original user-facing conversation export or an assessment-accepted public share link. Review the saved artifact before sharing: raw diagnostic rollouts can contain tool output, local paths, sensitive information and internal metadata. Keep private originals private and use only the redactions expressly allowed by the assessment. Do not replace the conversation with a summary or publish an entire account export.
3. Preserve the **separate ChatGPT planning conversation** in its complete original saved/exported form, or provide its accepted share link. Include any other assessment-related sessions as well. Put the approved artifacts in `prompts/` or list the accepted links, then check that the evaluator can open them. No exports or links were generated during this audit.
