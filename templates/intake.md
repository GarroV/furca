<!-- intake.md — the only document completed with the owner. It drives the spec, technical plan, and blocks; completeness determines downstream quality. Fill in phase 1; save as docs/furca/intake.md in the project repository. -->

# Project intake

<!-- Project name and start date. -->

## How to fill this in

- **Section 0 first.** Establish existing assets before asking further questions.
  A live product needs different questions from a new idea. Section 0 enables
  and disables later questions; its branching rules are operative.
- **Read supplied material before asking.** Requirements, spec, correspondence,
  voice transcript: transfer settled facts, marked as from a document, and
  **do not ask them again**. Ask only for gaps.
- **Unknown and delegated are valid answers, not omissions.** Unknowns go to
  autonomous research; delegated choices use a reasonable default recorded in
  `decisions.md` as autonomous. Nothing is silently left blank.
- **Tag every question.** `[owner]`: only the owner can answer goals,
  priorities, money, access. `[research]`: an unknown goes to research rather
  than blocking intake.
- **Mark an inapplicable section skipped with <причина>; never delete it.**
  This shows consideration rather than omission. Completeness matters more
  than brevity. Skips mean **inapplicable** (no such surface, no payments), not
  unknown answers; an unknown keeps the section partially filled.
- **At most five follow-up questions per section**, only when answers change
  architecture, tasks, tests, or launch. Do not ask questions that change nothing.
- **Offer recommendations where possible**, making delegation immediately actionable.
- **Save answers after each section**, not at conversation end. Intake is state;
  interrupted sessions resume from the last saved section.
- **No secret values here.** Record only variable names and value locations.
  Put values directly into the project's git-excluded `.env`.

## 0. Starting point

<!-- Always applicable; fill first. Record everything already present, from an idea to a running product with users. -->

- `[owner]` **What already exists?** Select all applicable rows and locate each asset.

| Asset | Exists? | Location / details |
|---|---|---|
| Only an idea, nothing else | | |
| Written material: requirements, spec, PRD, correspondence, voice transcript | | |
| A working product or part of one | | |
| Code without a working product: prototypes, scripts, earlier work | | |
| Data: database dump, spreadsheets, files, exports | | |
| Design: mockups, brand guide, palette, fonts | | |
| Live users | | |
| A reference product to reproduce | | |
| An existing contract: external API, exchange schema, file format | | |
| A deadline or event to meet | | |

- `[owner]` **If product or code exists, what should happen to it?** Continue
  the same code, rewrite from scratch, or add a separate part alongside it?
  <!-- Why: without a decision, agents mix reading old code and writing new code. Recommend continuing if it runs and has tests; rewrite only if it does not run. -->
- `[owner]` **Whose product is this?** Personal, an internal team tool, or a
  customer product? <!-- Determines who answers build questions and accepts delivery. -->
- `[owner]` **Who else will edit the code?** <!-- Multiple contributors require branches and change reviews rather than direct main commits. -->
- `[research]` **Is anyone working in this directory right now?** Another
  session, an open editor, or another person's uncommitted changes — current
  activity, not contributors in general. Inspect `git status`,
  `git worktree list`, and recent commits yourself.
  <!-- Shared indexes let one session commit another's files or overwrite shared logs, as observed in a live run requiring owner intervention. If other work exists, build in your own git worktree, not the shared folder. -->

### How answers change the remaining questions

<!-- These are mandatory branching rules. A true left-hand condition activates the right-hand action. -->

| Existing asset | Consequence |
|---|---|
| **written requirements** | read them yourself; mark resolved questions as from a document and ask only for gaps |
| **working product** | mandatory C question on what must keep working; spec separates existing/new behavior; schema changes require a rollback plan |
| **live users** | isolated demo data, never real data; no verification scenario runs on the live database |
| **code without a product** | record continue/rewrite in `decisions.md` so every block does not reopen it |
| **data** | fill E8: source, volume, format, permission to modify the original |
| **design** | D does not reopen visual direction, palette, or fonts; follow supplied mockups |
| **reference to reproduce** | clarify in D whether to reproduce behavior exactly or only take inspiration |
| **existing contract** | record it as a C constraint; it is an input, not negotiable or changeable |
| **deadline** | reduce first-version depth in F to meet it, not the deadline to fit ambitions |
| **only an idea** | complete the entire intake; omit nothing |

## A. Product

<!-- Always applicable; without this section there is no spec or completion criterion. -->

- `[owner]` **Problem.** What hurts, for whom, and how do they manage today?
  <!-- The cost of the current situation distinguishes necessary features from attractive ones. -->
- `[owner]` **Audience.** One user role or several?
  <!-- Roles determine accounts/rights: an architectural choice, not merely a description. -->
- `[owner]` **Main scenarios.** Describe one to three complete user journeys.
  <!-- These become the end-to-end MVP smoke checks. -->
- `[owner]` **MVP success criterion.** What demonstrates that version one is useful?
  <!-- Future MVP DoD; without it, the build has no finish line. -->
- `[owner]` **What is explicitly excluded from version one?**
  <!-- Explicit boundaries prevent agents expanding scope. -->

## B. Surfaces

<!-- Always applicable. At least one surface, possibly without a user interface. -->

- `[owner]` **How is the product used?** Web page, Telegram bot, HTTP API,
  terminal command, mobile app — or no UI: library, scheduled service,
  system-to-system integration? <!-- Surfaces directly define blocks; no UI is valid. -->
- `[owner]` **Does it integrate into an existing system or stand alone?**
  <!-- Integration brings existing contracts and stack choices that cannot be reselected. -->
- `[owner]` **Product interface language.**
  <!-- Affects copy/layout. Demo mode remains English regardless of product language. -->
- `[owner]` **For a web surface, phone or desktop first?**
  <!-- Determines initial layout resolution rather than deferring responsiveness. -->
- `[owner]` **Public and private areas, or everything available to everyone?**
  <!-- Private areas require login, sessions, authorization. -->

## C. Features

<!-- Always applicable. -->

- `[owner]` **Prioritized capabilities:** `must` defines the MVP;
  `nice` is deferrable. <!-- Must means required tasks; nice goes to backlog, not this build. -->
- `[owner]` **What must keep working?**
  <!-- Mandatory for a working product per section 0: list scenarios whose existing behavior must remain. These become regression checks, not optional wishes. -->
- `[owner]` **Existing contract that must not change**, if identified in 0:
  external API, exchange format, data schema.
  <!-- Becomes a verifiable block constraint, not a brainstorm topic. -->
- `[owner]` **Accounts.** Registration/login or anonymous use?
  <!-- Expensive version-one choice: storage, security, recovery. -->
- `[owner]` **Permissions.** What can and cannot each role do?
  <!-- Prevent authorization logic scattering throughout the code. -->
- `[owner]` **What does the product store, including personal data?**
  <!-- Determines data model, safeguards, logging, and backup requirements. -->
- `[research]` **Do existing solutions cover most of this?**
  <!-- Reuse proven work; research investigates this, but the owner may know candidates. -->

## D. References

<!-- Skip entirely when section 0 supplies design; follow mockups. Unknown comparable products go to research, not a skipped section. -->

- `[owner]` **Examples you want to resemble:** links and exactly what you like.
  <!-- Likes without specifics cannot become UI decisions. -->
- `[owner]` **For a reference to reproduce, exact behavior or inspiration only?**
  <!-- Exact reproduction is verifiable; inspiration allows choice. Do not conflate them. -->
- `[owner]` **Examples to avoid.** <!-- Prohibitions save more revisions than wishes. -->
- `[owner]` **Existing brand — logo, palette, fonts — or should the system choose?**
  <!-- Follow existing branding or select a direction. -->
- `[research]` **Competitors and how they work.**
  <!-- Research handles unknowns; record only what the owner already knows here. -->

## E. Infrastructure and access

<!-- Always applicable; individual resources only as needed. Access exists only after its smoke command succeeds. Missing/failed access becomes an obtain-access-before-deployment task; work continues on the profile's test platform. -->

Fields: **available?** (yes / no / unknown) · **resource** (repository, host,
database) · **variable name** (never value) · **value location** (`.env`,
secret manager, absent) · **smoke command** · **result**
(✅ / ❌ / not checked).

**The smoke command must fail when the resource is absent.** Otherwise it proves
nothing. `dig +short домен` succeeds with empty output for nonexistent domains.
Check what the product needs: an actual address response
(`curl -fsS <адрес>/healthz`), not merely DNS; a real database query
(`psql "$DATABASE_URL" -c 'select 1'`), not an installed client. If empty output
can be normal, explicitly test that output rather than trust exit status alone.

If **unneeded**, available? = no, explain why in resource, use — elsewhere.
If **needed but unavailable**, available? = no/unknown; fill known variable names
and planned smoke commands, result ❌, and add an Unresolved item at the end.
Unneeded closes a question; needed but missing creates a task. Keep them distinct.

### E1. GitHub

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Personal account or organization? Existing repository to commit to? Smoke: gh CLI authorization. -->

### E2. Target platform

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Where should the finished product live: own server, cloud host, nothing yet? Keep an existing product where it runs. Smoke: host login / hosting CLI. Empty means work on the profile test platform; target deployment becomes a separate task.

`[research]` **What already runs there?** Inspect rather than ask: services, occupied ports, shared databases/table owners, existing external publication. A target is rarely empty; other services are constraints, not background. One live intake missed another self-hosted stack on four ports and 18 database tables until after decisions. Add a separate table row identifying occupancy, ownership, and what must not be touched. -->

### E3. Database

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Existing database or provision needed? Production/live data or test? Smoke: connection and a minimal query. Installed psql/docker/drivers do NOT prove service availability. docker --version works without a daemon; psql --version proves even less. Only a database response counts. -->

### E4. Domains

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Existing domain and destination? Smoke: DNS check. No domain does not block MVP. -->

### E5. Third-party APIs

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Which external services and available keys? Smoke: one actual minimal operation; one row per service. -->

### E6. Payments

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Does the product charge money? Provider and test mode? Smoke only in test mode, never real payments. -->

### E7. Analytics

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Track visits/events? Existing tracker? Smoke: delivery of a test event. -->

### E8. Existing data

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- Fill when section 0 identifies data. `[owner]` Source location, record count, format, and may the original be modified or only a copy? Smoke: read/count before any migration. Original is read-only by default; transfer to a new destination for reversibility.

`[owner]` **Is the source inside the product repository?** Ask directly and inspect git ls-files for its path. A working-directory file is not necessarily tracked, despite looking identical. Decide before the first commit: move outside, gitignore, or retain deliberately. Later history cleanup is expensive and lossy, especially for personal data. A real project identified personal data but discussed its location only after decisions; blanket git add captures it silently. -->

### E9. Test-platform launch address

| available? | resource | variable name | value location | smoke command | result |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

<!-- `[owner]` Which address/port for the test platform? Without assignment agents choose randomly; an occupied port resembles a broken product. Actually run lsof -nP -iTCP:<порт> -sTCP:LISTEN and require no rows: common development ports are usually occupied. No network surface means unneeded. -->

## F. Constraints

<!-- Always applicable; no constraints is valid. -->

- `[owner]` **Deadline.** Required date or event?
  <!-- Changes first-version scope, not work speed. -->
- `[owner]` **Stack.** Technology preferences or prohibitions?
  <!-- Late prohibitions require rewrites; existing products already determine the stack. -->
- `[owner]` **Money.** Monthly allowance for external services?
  <!-- Determines paid service versus own implementation. -->
- `[owner]` **Legal and privacy.** Where/how must data be stored?
  <!-- Changing storage region after building is migration, not configuration. -->

## Coverage

<!-- Fill last to expose completeness. Empty content in a needed section requires returning, not proceeding. -->

| Section | Coverage | Sent to research | Delegated default |
|---|---|---|---|
| 0. Starting point | <!-- complete / partial / empty / skipped --> |  |  |
| A. Product |  |  |  |
| B. Surfaces |  |  |  |
| C. Features |  |  |  |
| D. References |  |  |  |
| E. Infrastructure and access |  |  |  |
| F. Constraints |  |  |  |

<!-- Remaining uncertainties must become owner questions or backlog work, never disappear. -->

**Unresolved:**
