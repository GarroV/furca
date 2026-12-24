<!-- Synthetic greenfield intake: only an idea exists. Exercises templates/intake.md from the simplest starting point; paired with test/fixtures/intake-brownfield.md for an existing product. -->

# Project intake

URL shortener. Completed 29.07.2026.

## How to fill this in

<!-- Real projects retain the template's instructions unchanged; this section keeps the example structurally valid. -->

Section 0 first; read provided material before questions; unknowns go to research,
delegated choices to defaults in `decisions.md`; label inapplicable sections
with reasons; never store secret values in the intake.

## 0. Starting point

| Asset | Exists? | Location / details |
|---|---|---|
| Only an idea, nothing else | **yes** | a short-link service with API and a small page |
| Written material: requirements, spec, PRD, correspondence, voice transcript | no | — |
| A working product or part of one | no | — |
| Code without a working product: prototypes, scripts, earlier work | no | — |
| Data: database dump, spreadsheets, files, exports | no | — |
| Design: mockups, brand guide, palette, fonts | no | — |
| Live users | no | — |
| A reference product to reproduce | no | — |
| An existing contract: external API, exchange schema, file format | no | — |
| A deadline or event to meet | no | — |

- `[owner]` **Existing code decision.** Inapplicable: no code.
- `[owner]` **Ownership.** Personal educational project to exercise the system.
- `[owner]` **Other contributors.** None, only the owner.

### How answers change the remaining questions

Only **idea → complete intake** activates. Existing-behavior, data, design,
contract, and deadline branches do not activate.

## A. Product

- `[owner]` **Problem.** Long links are awkward in chat and speech; public
  shorteners add advertising redirects and disappear with their service.
  Currently full URLs are sent and break across line wraps.
- `[owner]` **Audience.** One role needing a quick short link; no admin/user split.
- `[owner]` **Scenarios.** Paste a URL, obtain/copy its short link; open a short
  link and reach the original; view a link's visit count.
- `[owner]` **Success.** One-request creation, working redirect, accurate count.
- `[owner]` **Excluded.** Accounts, expiry, custom codes, QR codes, geography statistics.

## B. Surfaces

- `[owner]` **Usage.** HTTP API for creation/redirect and one-input web page;
  no Telegram bot or mobile app.
- `[owner]` **Integration.** Standalone.
- `[owner]` **Interface language.** English, matching demo mode.
- `[owner]` **Phone or desktop.** Delegated → mobile first; one input works on both.
- `[owner]` **Public/private.** Entirely public, no login.

## C. Features

- `[owner]` **Priorities.** `must`: creation, code redirect, visit count.
  `nice`: clipboard button, recent links in the current browser.
- `[owner]` **Must keep working.** Inapplicable: no existing product.
- `[owner]` **Existing contract.** None; choose API shape.
- `[owner]` **Accounts.** None.
- `[owner]` **Permissions.** Inapplicable, one role.
- `[owner]` **Storage.** Original URL, short code, creation date, visit count.
  No personal data; never store visitor IPs.
- `[research]` **Existing solutions.** Unknown → research. Code generation was
  subsequently decided autonomously: `decisions.md` D002.

## D. References

<!-- Applicable web surface; unknown references mean partial coverage, not skipped. -->

- `[owner]` **Desired examples.** Unknown → research.
- `[owner]` **Exact reproduction.** None.
- `[owner]` **Avoid.** Advertising and intermediate redirect-wait pages.
- `[owner]` **Brand.** None; delegated.
- `[research]` **Competitors.** Research.

## E. Infrastructure and access

### E1. GitHub

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | personal account, private repository | — (CLI authorization) | CLI keychain | `gh auth status` | ✅ |

### E2. Target platform

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | — | — | — | — | — |

<!-- No target: use profile test platform; obtain target access before deployment is backlog work. -->

### E3. Database

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no, provision needed | PostgreSQL container on test platform | `DATABASE_URL` | `.env` | `psql "$DATABASE_URL" -c 'select 1'` | ❌ (not yet running) |

### E4. Domains

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | test subdomain on `test-host.example` | `PUBLIC_BASE_URL` | `.env` | `curl -fsS "$PUBLIC_BASE_URL/healthz"` | ❌ |

<!-- Domain does not block MVP: construct links from platform PUBLIC_BASE_URL. Deliberately avoid dig, which succeeds for nonexistent domains. -->

### E5. Third-party APIs

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | no external services needed | — | — | — | — |

### E6. Payments

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | free product | — | — | — | — |

### E7. Analytics

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | count visits in own database | — | — | — | — |

### E8. Existing data

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| no | greenfield, nothing to migrate | — | — | — | — |

### E9. Test-platform launch address

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
| yes | this machine, port 3100 (3000 belongs to another project) | `PORT` | `.env` | `lsof -nP -iTCP:3100 -sTCP:LISTEN` — empty | ✅ (free port) |

## F. Constraints

- `[owner]` **Deadline.** None; educational system trial.
- `[owner]` **Stack.** Delegated to research; avoid a heavy framework for two endpoints.
- `[owner]` **Money.** Zero: free or already paid resources only.
- `[owner]` **Legal/privacy.** No personal data or storage-region requirements.

## Coverage

| Section | Coverage | Sent to research | Delegated default |
|---|---|---|---|
| 0. Starting point | complete | — | — |
| A. Product | complete | — | — |
| B. Surfaces | complete | — | mobile first |
| C. Features | complete | short-code generation solutions | — |
| D. References | partial | comparable products/patterns | visual direction |
| E. Infrastructure and access | partial | — | profile test target; port 3100 instead of occupied 3000 |
| F. Constraints | complete | stack | stack |

**Unresolved:**

- Deployment target E2: backlog task; meanwhile use profile test platform.
- Provision database E3; connection smoke fails.
- `PUBLIC_BASE_URL` E4 is available only after the platform starts.
