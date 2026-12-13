# Assessment submission checklist

Audited on 13 December 2026 against the requirements supplied in the project conversation and the final submission brief. The original Incubyte assignment document or official link was unavailable. Exact conformity to its wording, original submission format, and any additional requirements remains open. Statuses apply to the supplied requirements. The [test report](TEST_REPORT.md) distinguishes the final rerun from earlier clean-install and browser checks.

## Application requirements

| Requirement | Status | Evidence |
|---|---|---|
| Python/FastAPI REST backend and validation | Satisfied | FastAPI routes, Pydantic request schemas, strict quantity validation and API tests in `backend/`. |
| Persistent database and schema management | Satisfied | SQLAlchemy, SQLite file, per-connection foreign keys, three Alembic migrations, fresh install and full migration round trip. |
| Registration — POST /api/auth/register | Satisfied | Normalized unique email, required fields, password validation, Argon2id hashing, public response, and rejection of client-assigned role; registration tests. |
| Login — POST /api/auth/login | Satisfied | Signed JWT with expiration, same invalid-credential response, and public identity for regular users and admins; login and login-contract tests. |
| Current user, roles and admin provisioning | Satisfied | 401 on missing/invalid/expired tokens, owner checks, 403 on forbidden admin actions, admin CLI with hidden input; current-user, admin access and CLI tests. |
| Event creation — POST /api/events | Satisfied | Admin-only; required fields and unique code; rejects invalid event data without writes. |
| Event listing — GET /api/events | Satisfied | Requires authentication, excludes past events, sorts by UTC event date then ID. |
| Search — GET /api/events/search | Satisfied | All seven filters, combined conditions, literal wildcard characters, range validation and empty results; search tests. |
| Event update — PUT /api/events/{id} | Satisfied | Full update, unique code, authorized caller, 404 for missing event, optional atomic seat-count precondition, preserved draft on 409. |
| Event deletion — DELETE /api/events/{id} | Satisfied | 204 for eligible removal; 409 and restrictive FK preserve confirmed and cancelled booking history. |
| Seat additions — POST /api/events/{id}/add-seats | Satisfied | Admin-only positive whole-number increment in a SQL update, no lost concurrent additions. |
| Ticket booking — POST /api/events/{id}/book | Satisfied | Positive integer quantity, authenticated owner, server-calculated paise total and historical unit price, rejection of sold-out, insufficient, started and nonexistent events. Exact-capacity booking succeeds. |
| Booking history — GET /api/bookings/me | Satisfied | Own records only, both statuses, event details, original monetary amounts, UTC timestamps and stable newest-first order. |
| Cancellation — POST /api/bookings/{id}/cancel | Satisfied | Owner only, once before the event starts, cancelled timestamp, retained record and exact seat restoration. |
| Inventory and failures | Satisfied for tested cases | Concurrent booking/cancellation, addition/booking and deletion/booking races, overflow checks, and forced rollback tests in `test_bookings.py`. Scope of metadata edits is documented in the README. |
| User SPA | Satisfied | React/TypeScript/Vite; registration, login, protected discovery, filters, booking, history, cancellation, logout, and expiry. Component tests plus Stage D Chrome verification. |
| Administrator SPA | Satisfied | Role-gated navigation, creation, edit, inventory conflict review, seat additions, deletion and conflict messages; component and browser checks. |
| Responsive and accessible interactions | Satisfied for tested cases | Five widths, dialog keyboard focus, labelled form controls, loading/error/empty states. This is a functional check rather than a formal accessibility certification. |

## Engineering and submission artifacts

| Requirement | Status | Evidence or outstanding action |
|---|---|---|
| Genuine TDD checkpoints | Satisfied for inspected milestones | Test commits precede corresponding implementation commits below. Actual RED and GREEN executions for major phases were observed in the development session. Git alone cannot prove each historical execution. |
| Meaningful Git history | Satisfied | Local `main` had 38 commits at `a2cc82b`. Published `main` had 39 at `d5d3935`, one README-only commit ahead. The checkout was clean before this audit. All 36 mapped checkpoint trees were verified during the correction. |
| AI disclosure in README | Satisfied | The local README links to the [AI usage summary](AI_USAGE.md). The published README lost its My AI Usage section at `d5d3935`. |
| Mandatory AI co-authorship | Satisfied for confirmed commits | Codex trailers were added retrospectively to 26 documented AI-assisted commits. Seven already had trailers. The correction documentation and AI usage summary also have trailers, for 35 attributed commits. AI involvement in the later README-only edit is unconfirmed. The three setup commits have unconfirmed AI involvement. See the [hash mapping](ATTRIBUTION_MAP.csv). |
| Complete AI histories or accepted share links | Missing | The complete Codex and ChatGPT histories are intentionally excluded from the public repository. [AI_USAGE.md](AI_USAGE.md) summarizes contributions. It does not satisfy the full-history requirement unless the evaluator accepts it as an alternative. Confirm an accepted delivery and redaction method. |
| Evaluator README | Satisfied | Overview, features, structure, stack, setup, runtime configuration, API reference, transaction design, limitations, screenshots, results and AI disclosure. |
| Genuine application screenshots | Satisfied | Six PNGs in `screenshots/`, linked with relative paths. Captured with synthetic accounts during Stage D. |
| Actual test report and clean setup | Satisfied | [Test report](TEST_REPORT.md), 113 backend and 25 frontend tests passed in the final rerun, with 98% backend statement coverage and 100% booking module coverage. The report also preserves earlier clean-install and browser evidence. |
| Original assignment and delivery instructions | Unable to verify | Compare the original document before certifying completeness. Confirm the official delivery instructions and whether the evaluator accepts a private history submission. |

### Selected RED → GREEN commits

| Behaviour | RED | GREEN |
|---|---|---|
| Health endpoint | `0000e6f` | `bf16531` |
| User model and migration | `683732f` | `243d0e9` |
| Registration | `68043e3` | `c75a41d` |
| Login | `7d852fa` | `ccf0182` |
| Event management | `81971dd` | `0c4e7c4` |
| Search | `e1d08e2` | `6eed7e6` |
| Booking and cancellation | `8b6fb47` | `d26b884` |
| User and administrator frontend | `9aa955b` | `cf6b96a` |
| Stale inventory regression | `55a93d4` | `78dbc12` |

At the initial 34-commit audit, the five commits already bearing the Codex trailer were `dd6ab45`, `9aa955b`, `cf6b96a`, `55a93d4` and `78dbc12`. The following commits cover documented AI-assisted work and received the trailer retrospectively, in development order.

~~~text
0000e6fbe2b174cca1c0dc6682d7e1d1829d4116 Add health check test
bf165314361739ce69220e2b9f89ae241392dea6 Implement health check endpoint
1757ac402c83b5521f22e13a0f60f9bdb2487db9 Added SQLite engine test
5dbc65f0f07521602c4d97105a1cd5924941dee2 Add configurable database engine
24612f7afe7accb7328311fb40a49bb43831f35f Add database session lifecycle tests
e431cb49b5243640b08f5d20e69c861df538c385 Add database session dependency
4073acca67b7157f1ce9c5a50f6e532d1d26f70c Configure SQLAlchemy base and Alembic
683732fe26054fc5e64783adce5fed89644f95dc Add user model tests
243d0e94653fba8924d17e333ae6a183538fb696 Create user model and migration
1eeca0200efc5198347b01372398ec75f415f7cc Test password hashing
c77b1384c2a2d13e2fdc7114c4ce0eba3909fd59 Add Argon2 password hashing
68043e3ee845395c448453af820eff8c6a5c69f8 Test user registration
c75a41d47abe96b19e9b9b568df29a046e77d346 Implement user registration
7d852fab09b6e24fc787287d1d830711a6c4f18e Test login and access tokens
ccf0182c6bd714443ba7379a6840c692c5e1e7e7 Implement user login
e6ba881f0f67f2435f1e31d486afb35b47ceeeb0 Add current user authentication tests
20be3c4d1c0f76a91b71e58584097e4b6324bccf Authenticate requests with bearer tokens
8182a6aa54b2df3f647dcc03defffb952404ecf1 Add administrator authorization tests
c78051c75e44d70d72ad360a4186b136b33f5b8b Implement admin authorization and account creation using ai
81971ddb4aa3dd820d8c2b709052eac3b23bc973 Add event management tests using ai for this backend
0c4e7c4a091d83da239c6aad50171c4471ceb573 Implement event management
e1d08e24c94a8f8a1ff56237ac7cc5641c1f5a26 Add event search tests used ai for testing
6eed7e64d41cab0113099aafd84674ebeed1d177 Implement event search and filtering using ai for code and testing backend
8b6fb475d6664087ad124f0df684426e1792c174 Add booking and cancellation tests
d26b884defc66b161c2e093ccc862fb405195814 Implement booking and cancellation
e276507c869ca9a868a5ec36e97ce2310f39141a Update README with AI usage details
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
- **Password validation:** the committed API and UI enforce 8–128 characters for new passwords. The administrator CLI shares backend validation. Boundary checks passed in the final rerun.
- Submission-preparation changes comprise the README, this checklist and the test report. The original submission audit preceded the retrospective attribution correction. The correction preserved all 36 historical trees and their parent order.

### Preserve the AI histories

1. After the final Codex response has been saved, locate the original session file in the local Codex sessions store. Match the thread identifier for **this** conversation, including its continuation across all project phases. Preserve the whole original file privately, with its original extension. Compare the source and archived copy with PowerShell `Get-FileHash`; matching SHA-256 hashes verify a byte-for-byte copy.
2. For the submission, use the complete original user-facing conversation export or an assessment-accepted public share link. Review the saved artifact before sharing: raw diagnostic rollouts can contain tool output, local paths, sensitive information and internal metadata. Keep private originals private and use only the redactions expressly allowed by the assessment. Do not replace the conversation with a summary or publish an entire account export.
3. Preserve the **separate ChatGPT planning conversation** in its complete original saved/exported form, or provide its accepted share link. Include any other assessment-related sessions as well. Put the approved artifacts in `prompts/` or list the accepted links, then check that the evaluator can open them. No exports or links were generated during this audit.
