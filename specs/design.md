# Design

## 1. Stack

| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Mature support across the libraries below |
| Packaging | uv | Fast, reproducible lock file |
| Agent flow | LangGraph | Explicit graph, checkpoints, interrupts |
| LLM access | LangChain + `langchain-openai` with OpenRouter | Swap models by configuration |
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
  domain/     # pure rules: slots, policies, entities. No I/O.
  data/       # repositories and migrations
  agent/      # graph, nodes, prompts, tools
  channels/   # cli, api
  config.py
web/          # Angular web chat
tests/        # unit, integration
evals/        # conversation dataset and runner
```

Dependencies point inward: `channels -> agent -> domain`. `data` implements interfaces used by `agent`.
`web` talks to the back end only through the HTTP API and holds no business rules.
In development the Angular server proxies to the API; otherwise FastAPI serves the built files, so both share one origin.

## 3. Graph

```
START -> understand -> route
  book / reschedule -> collect_details -> find_slots -> confirm (interrupt) -> commit -> remember
  cancel            -> select_appointment -> confirm (interrupt) -> commit -> remember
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
| Conversation | `PostgresSaver` checkpointer | thread ID |
| Profile | `customer_profile` table | customer ID |
| Summary | graph state | thread ID |

The profile is a relational table, not a free-form store: its fields are known and must be validated.

## 5. Data model

- `customer(id, name, created_at)`
- `customer_profile(customer_id, usual_service_id, preferred_professional_id, preferred_days, preferred_time, notes, updated_at)`
- `service(id, name, duration_minutes, price_cents, active)`
- `professional(id, name, active)`
- `professional_service(professional_id, service_id)`
- `working_hours(professional_id, weekday, starts_at, ends_at)` with one row per period, so breaks are gaps
- `appointment(id, customer_id, professional_id, service_id, period tstzrange, status, idempotency_key unique, created_at, cancelled_at)`

Overlap protection (requires the `btree_gist` extension):

```sql
ALTER TABLE appointment ADD CONSTRAINT no_professional_overlap
  EXCLUDE USING gist (professional_id WITH =, period WITH &&) WHERE (status = 'booked');
ALTER TABLE appointment ADD CONSTRAINT no_customer_overlap
  EXCLUDE USING gist (customer_id WITH =, period WITH &&) WHERE (status = 'booked');
```

Times are stored as `timestamptz` and converted to the shop's zone only at the edges.

## 6. Identity limitation

v1 has no authentication. The CLI takes `--customer`; the web chat issues a random signed session
cookie per visitor. A real deployment would need verified identity (for example, a one-time code).

## 7. HTTP API

| Method | Path | Purpose |
|---|---|---|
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
