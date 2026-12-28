# Design

## 1. Stack

| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Mature support across the libraries below |
| Packaging | uv | Fast, reproducible lock file |
| Agent flow | LangGraph | Explicit graph, checkpoints, interrupts |
| LLM access | LangChain + `langchain-openrouter` and `langchain-ollama` | Cloud or local models, chosen by configuration |
| Schemas | Pydantic v2 | Structured output and validation |
| Database | PostgreSQL 17 | Exclusion constraints prevent overlaps |
| Data access | SQLAlchemy 2, psycopg 3, Alembic | Typed queries and versioned migrations |
| API | FastAPI | Pydantic-native, automatic OpenAPI |
| Web chat | Angular + TypeScript | Typed, component-based front end in `web/` |
| Tests | pytest, Testcontainers | Real database, fake model |
| Quality | Ruff, mypy | Lint, format, types |
| Local run | Docker Compose | One command for the database |
| CI | GitHub Actions | Lint, types and tests on every push |

Exact versions are pinned by `uv.lock` when the project is created.

## 2. Layers

```
src/nextchair/
  domain/       # pure rules, no I/O
    entities/       # objects with an ID
    value_objects/  # immutable values and IDs
    rules/          # calculations over several objects
  services/     # application layer
    ports/          # interfaces the use cases need
    use_cases/      # book, cancel, reschedule (from T13)
  data/         # repositories/, migrations/
  agent/        # graph, nodes, prompts, tools, model port and client
  channels/     # cli/, api/
  bootstrap.py  # composition root: builds objects and injects them
  config.py
web/            # Angular web chat
tests/          # unit, integration
evals/          # conversation dataset and runner
```

The back end uses **ports and adapters** (hexagonal) with a pure core.
Dependencies point inward: `channels -> agent -> services -> domain`.
`data` implements the ports defined in `services`. Only `bootstrap.py` knows the concrete classes.
`web` talks to the back end only through the HTTP API and holds no business rules.
In development the Angular server proxies to the API; otherwise FastAPI serves the built files, so both share one origin.

## 3. Graph

```
START -> understand -> route
  book / reschedule -> collect_details -> find_slots -> confirm (interrupt) -> commit -> remember
  cancel            -> select_appointment -> confirm (interrupt) -> commit -> remember
  (reschedule selects the appointment first, too)
  question / list   -> answer
  profile update    -> update_profile
all paths -> summarize_if_needed -> END
```

- `understand`: one structured model call returning intent and entities.
- `find_slots`, `commit`: plain code, no model.
- State: messages, intent, booking draft, offered slots, summary.
- `customer_id` travels in the runtime context, not in the state the model can influence.

## 4. Memory

| Memory | Storage | Key |
|---|---|---|
| Conversation | `PostgresSaver` checkpointer | customer ID and thread ID |
| Profile | `customer_profile` table | customer ID |
| Summary | graph state | thread ID |

The checkpointer creates and versions its own tables: `nextchair migrate` runs its `setup()` after
Alembic. It may only rebuild the classes listed in `agent/graph/serialization.py`. The terminal
client keeps one thread per customer. Unfinished work expires after 30 idle minutes (FR-47),
so an old "yes" cannot confirm something the customer no longer sees. Stored messages are removed
only by data deletion (T33).

The profile is never sent to the model: code reads it and fills in the booking. "The usual" is
recognised by code, and it means the usual service and preferred professional. What the message
says wins over the profile.

The profile is a relational table, not a free-form store: its fields are known and must be validated.

## 5. Data model

- `customer(id, name, created_at)`
- `customer_profile(customer_id, usual_service_id, preferred_professional_id, preferred_days, preferred_time, notes, version, updated_at)`
- `customer_avoided_professional(customer_id, professional_id)`
- `service(id, name, duration_minutes, price_cents, currency, active)`
- `professional(id, name, active)`
- `professional_service(professional_id, service_id)`
- `working_hours(professional_id, weekday, starts_at, ends_at)` with one row per period, so breaks are gaps
- `appointment(id, customer_id, professional_id, service_id, period tstzrange, status, starts_at_local, timezone, version, idempotency_key unique, created_at, cancelled_at)`

- IDs are UUIDs, so they cannot be guessed or counted.
- `version` starts at 1 and grows with every change. An update names the version it read, and
  fails if the row changed meanwhile (NFR-11). The HTTP API can expose it as an `ETag`.
- `starts_at_local` and `timezone` record what the customer agreed to. `period` is derived from
  them, and is recomputed if the time zone rules change.

Overlap protection (requires the `btree_gist` extension):

```sql
ALTER TABLE appointment ADD CONSTRAINT no_professional_overlap
  EXCLUDE USING gist (professional_id WITH =, period WITH &&) WHERE (status = 'booked');
ALTER TABLE appointment ADD CONSTRAINT no_customer_overlap
  EXCLUDE USING gist (customer_id WITH =, period WITH &&) WHERE (status = 'booked');
```

Times are stored as `timestamptz` and converted to the shop's zone only at the edges.

The limit of 3 future appointments (FR-36) is checked in the booking transaction, with the customer row locked.

## 6. Identity limitation

v1 has no authentication (FR-56): this is an educational project. The CLI takes `--customer`; the web
chat keeps the random account ID in an `HttpOnly`, `SameSite=Strict` cookie. Whoever knows an ID can
use the account, so IDs are random, never listed, and the API listens on this computer only. A real
deployment would need verified identity (for example, a one-time code).

## 7. HTTP API

| Method | Path | Purpose |
|---|---|---|
| POST | `/account` | Create an account with a name |
| PUT, GET, DELETE | `/session` | Use an account by its ID, read it, leave it |
| POST | `/chat/messages` | Send a message or a confirmation, receive the reply |
| GET | `/appointments` | Upcoming appointments of the session's customer |
| GET | `/health` | Liveness and database check |

## 8. Web chat design

**Direction:** a calm barbershop counter: warm paper, dark ink, the blue of the barber pole and a little brass.

**Layout** follows the container and grid ideas of [Semantic UI](https://semantic-ui.com/usage/layout.html),
written in our own CSS. The library is not installed: it depends on jQuery and its last release is from 2022.

- Breakpoints: 768, 992 and 1200 px.
- One centered column, at most 723 px. Full width with 16 px sides below 768 px.
- Spacing in multiples of 4 px. Radius: 6 px for controls, 10 px for cards.
- Borders, no shadows.

**Colors** (light theme)

| Token | Value | Use |
|---|---|---|
| `--paper` | `#F5F2EC` | page background |
| `--surface` | `#FFFFFF` | assistant messages, cards, inputs |
| `--ink` | `#22262B` | main text |
| `--ink-soft` | `#4C535C` | secondary text |
| `--ink-muted` | `#636B74` | times, hints |
| `--line` | `#DDD7CC` | dividers, decoration only |
| `--line-strong` | `#8C857A` | input and button borders |
| `--pole` | `#1F4E6B` | primary button, customer messages, focus ring |
| `--pole-dark` | `#173C53` | hover and pressed |
| `--brass` | `#8A5A14` | price and slot highlight |
| `--danger` | `#A3312A` | errors, cancel |
| `--success` | `#2E6844` | confirmed |

Text colors have at least 4.5:1 contrast on `--paper` and `--surface`; `--line-strong` has at least 3:1.
White text is used on `--pole`, `--pole-dark` and `--danger`.

**Typography:** Source Sans 3, served by the app, with a `system-ui` fallback.

| Role | Size / line height | Weight |
|---|---|---|
| Caption | 14 / 20 px | 400 |
| Body and inputs | 16 / 24 px | 400 |
| Card title | 20 / 28 px | 600 |
| Page title | 25 / 32 px | 700 |

Sizes are written in `rem`. Times and prices use `font-variant-numeric: tabular-nums`.

## 9. Design patterns and code rules

### Back-end patterns

| Pattern | Where | Purpose |
|---|---|---|
| Ports and adapters | `services` (`Protocol`), `data` | rules do not depend on the database |
| Repository | `data` | keeps SQL in one place |
| Unit of Work | `data` | one transaction, so reschedule is atomic (FR-32) |
| Constructor injection | `bootstrap.py` | replaceable clock and model (NFR-08) |
| State graph | `agent` | explicit conversation flow |

### Front-end architecture

Feature-based, with smart and presentational components.

```
web/src/app/
  core/            # API client, interceptors, error handling
  shared/ui/       # presentational components: button, message, card
  features/chat/   # chat page, chat store (signals), models
```

- Standalone components with `OnPush` change detection.
- Presentational components only use inputs and outputs.
- Only the chat store calls the API client; components read signals from the store.

### SOLID

| Principle | Rule here |
|---|---|
| Single responsibility | one use case, node or component does one job |
| Open/closed | a new channel or model is a new adapter; rules stay unchanged |
| Liskov substitution | fakes used in tests behave like the real implementations |
| Interface segregation | small ports, one per need |
| Dependency inversion | `services` and `agent` depend on ports, never on concrete classes |

SOLID does not mean an interface for every class: add a port where there is I/O or a second implementation.

### Folders

Group files in folders by role, so they are easy to find. Tests mirror the source folders.
Create a folder when it gets its first file.

### Comments

Comment **why**, not what: business rules (with the requirement ID), non-obvious decisions and
workarounds. Public ports and use cases have a short docstring. No commented-out code.
