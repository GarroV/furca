<!-- Synthetic existing-product intake: live users, supplied requirements/design, migration data, external contract, deadline, team. Verifies section 0 branches remove redundant questions. Paired with test/fixtures/toy-project/intake.md. Kept as a file because fixture directories require a full state-file set. -->

# Project intake

Requests — internal procurement tool. Add staged approvals. Completed 30.07.2026.

## How to fill this in

<!-- Real projects retain the template instructions. -->

Read supplied requirements first. Transfer settled facts as from a document;
ask the owner only for gaps.

## 0. Starting point

| Asset | Exists? | Location / details |
|---|---|---|
| Only an idea, nothing else | no | — |
| Written material: requirements, spec, PRD, correspondence, voice transcript | **yes** | six-page department-head requirements in `docs/tz-soglasovanie.md` |
| A working product or part of one | **yes** | Requests web application, second year of operation, existing repository |
| Code without a working product: prototypes, scripts, earlier work | no | — |
| Data: database dump, spreadsheets, files, exports | **yes** | manual approval spreadsheet, approximately 4000 rows, CSV export |
| Design: mockups, brand guide, palette, fonts | **yes** | Figma screens, palette/fonts from existing application |
| Live users | **yes** | approximately 40 department staff, every workday |
| A reference product to reproduce | no | — |
| An existing contract: external API, exchange schema, file format | **yes** | HR API `hr-api.internal.example`, employee manager lookup; cannot change |
| A deadline or event to meet | **yes** | quarter end; staged approvals begin next quarter |

- `[owner]` **Existing code.** Continue: it runs and tests pass; add adjacent
  functionality without rewriting existing behavior.
- `[owner]` **Ownership.** Internal department tool; department head decides and accepts.
- `[owner]` **Other contributors.** Two developers; separate branches/reviews,
  no direct main commits.

### How answers change the remaining questions

Activated:
- **written requirements**: read first, document-derived facts marked; only
  deadline, preserved behavior, and spreadsheet disposition asked.
- **working product**: mandatory C regression scenarios; rollback plan for schema changes.
- **live users**: isolated demo; no verification on the live database.
- **data**: E8 completed.
- **design**: D skipped, follow mockups.
- **existing contract**: fixed C constraint.
- **deadline**: reduce first-version scope in F.

Not activated: only an idea, code without a product, reference to reproduce.

## A. Product

- `[owner]` **Problem.** Approval lives in a manual spreadsheet beside the app.
  Request location and decisions get lost; people ask in chat.
- `[owner]` **Audience.** Request author, approver, observer.
  <!-- From requirements, Roles section. -->
- `[owner]` **Scenarios.** Author submits through approval stages and receives
  a decision; approver sees only their queue; observer sees where a request waits.
  <!-- From document. -->
- `[owner]` **Success.** Department retires the spreadsheet; every new request
  moves through stages in the app, none lost.
- `[owner]` **Excluded.** Email notifications, mobile app, approval-time reports,
  per-field change history.

## B. Surfaces

- `[owner]` **Usage.** New screens inside the existing web app; no new surfaces.
- `[owner]` **Integration.** Existing stack, authentication, layout; do not reselect.
- `[owner]` **Interface language.** Russian, matching the existing application.
  <!-- Demo remains English under system policy. -->
- `[owner]` **Phone/desktop.** Desktop workstations; phone out of version one.
- `[owner]` **Public/private.** Entirely private; login exists.

## C. Features

- `[owner]` **Priorities.** `must`: staged route, awaiting-me queue, decision
  with mandatory rejection comment, spreadsheet migration. `nice`: temporary
  approval delegation, request search.
- `[owner]` **Must keep working.** Create requests, list own requests, stable
  existing request links, HR login. These become regression checks.
- `[owner]` **Fixed contract.** HR manager lookup builds routes; read only,
  no API changes. Unavailable HR API must not break request creation.
- `[owner]` **Accounts.** Existing; no new account system.
- `[owner]` **Permissions.** Authors see their requests; approvers only their
  pending stage; observers see all but cannot decide. <!-- From document. -->
- `[owner]` **Storage.** Requests, stages, commented decisions, employee links.
  Personal names/job titles: never log or disclose externally.
- `[research]` **Existing solutions.** Unknown → workflow engines versus simple
  own stage implementation.

## D. References

**Skipped: supplied mockups and existing palette.** Follow them without
reopening direction. No owner anti-examples; competitors inapplicable to an internal tool.

## E. Infrastructure and access

### E1. GitHub

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | existing private application repository | — (CLI authorization) | CLI keychain | `gh auth status` | ✅ |

### E2. Target platform

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | server already hosting the application | `DEPLOY_HOST` | `.env` | host login and service check | ✅ |

### E3. Database

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes, production/live data | existing PostgreSQL | `DATABASE_URL` | `.env` | `psql "$DATABASE_URL" -c 'select 1'` | ✅ |

<!-- Build/check on a copy; schema changes only in reversible steps. -->

### E4. Domains

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | internal application address | `PUBLIC_BASE_URL` | `.env` | `curl -fsS "$PUBLIC_BASE_URL/healthz"` | ✅ |

### E5. Third-party APIs

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | HR API `hr-api.internal.example` | `HR_API_TOKEN` | `.env` | fetch one known employee ID | ❌ (expired token) |

### E6. Payments

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | internal tool, no charges | — | — | — | — |

### E7. Analytics

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | visits to this internal tool need no tracking | — | — | — | — |

### E8. Existing data

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | manual approvals spreadsheet, approximately 4000 rows, CSV | `LEGACY_CSV_PATH` | `.env` | read/count rows | ✅ (4012 rows) |

<!-- Original is read-only. Migrate into new tables; retain the spreadsheet until owner verification. -->

### E9. Test-platform launch address

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | existing application stand determines address/port | `PORT` | stand `.env` | `curl -fsS "$PUBLIC_BASE_URL/healthz"` on stand | ✅ |

<!-- Do not reselect the address of an existing stand. -->

## F. Constraints

- `[owner]` **Deadline.** Quarter end. Delegation/search deferred to nice for scope fit.
- `[owner]` **Stack.** Fixed by the existing app.
- `[owner]` **Money.** No new paid services.
- `[owner]` **Legal/privacy.** Employee data stays inside the organization;
  no external disclosure or names in logs.

## Coverage

| Section | Coverage | Sent to research | Delegated default |
|---|---|---|---|
| 0. Starting point | complete | — | — |
| A. Product | complete (part from document) | — | — |
| B. Surfaces | complete | — | — |
| C. Features | complete | approval engine versus own implementation | — |
| D. References | skipped | — | — |
| E. Infrastructure and access | partial | — | build on production database copy |
| F. Constraints | complete | — | — |

**Unresolved:**

- Expired HR API token E5: failing smoke; renew before approval-route tasks.
- Who verifies migration of all 4012 rows, and by which procedure?
