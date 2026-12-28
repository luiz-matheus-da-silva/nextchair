# NextChair

[![CI](https://github.com/luiz-matheus-da-silva/nextchair/actions/workflows/ci.yml/badge.svg)](https://github.com/luiz-matheus-da-silva/nextchair/actions/workflows/ci.yml)

A conversational booking assistant for barbershops and salons. It remembers each customer, so "Friday afternoon, the usual" is enough.

**Status:** booking, questions, listing, rescheduling and cancelling and the customer profile work in the terminal and in the web chat. Conversations survive restarts.

## What it will do

- Book, list, reschedule and cancel appointments through chat
- Offer free time slots computed from working hours and existing appointments
- Remember each customer's usual service, professional and preferred times
- Ask for an explicit "yes" before any change
- Run in the terminal and in a web chat

**Out of scope:** payments, WhatsApp or SMS, multiple shops, voice, staff payroll and real user authentication.

## Core rules

1. The model interprets; the code decides. Availability, prices, dates and permissions are computed by code.
2. The database makes double booking impossible.
3. Nothing is written without confirmation.
4. A customer sees only their own data.

The full list is in the [constitution](specs/constitution.md).

## Planned stack

| Concern | Choice |
|---|---|
| Back end | Python 3.12, uv, FastAPI |
| Agent | LangGraph, LangChain, models through OpenRouter, Gemini or Ollama |
| Database | PostgreSQL 17, SQLAlchemy 2, Alembic |
| Web chat | Angular, TypeScript |
| Tests and quality | pytest, Testcontainers, Ruff, mypy |
| Local run and CI | Docker Compose, GitHub Actions |

## Development

Requires [uv](https://docs.astral.sh/uv/) and Docker.

Copy `.env.example` to `.env` and set a password, then start PostgreSQL with `docker compose up -d`. Create the tables and load the example shop:

```
uv run nextchair migrate
uv run nextchair seed seed/shop.toml
uv run nextchair demo seed/demo.toml   # optional: invented customers and appointments
```

Then talk to the assistant. It needs a model: set `OPENROUTER_API_KEY` or `GEMINI_API_KEY`, or use Ollama only (see `.env.example`). Customer messages are sent to the provider you choose. When one fails, the next in the chain takes over, and a provider that is down is skipped for a minute.

```
uv run nextchair chat                          # as a new customer
uv run nextchair chat --customer <customer ID>  # as a known one; demo prints the IDs
```

Appointments and the conversation are stored in the database, so `--customer` continues where you left off. An unfinished request expires after 30 minutes. Run `migrate` again after updating.

### Web chat

Requires Node.js 24. In one terminal run `uv run nextchair api`, and in another:

```
cd web
npm ci
npm start        # http://localhost:4200
```

There is no login: an account is a name and a random ID, used to keep each customer's preferences. Whoever has the ID can use the account, and the API listens on this computer only. It is an educational project, not ready to be put on the internet.

The integration tests start their own PostgreSQL, so they need Docker running.

```
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov
```

## Structure

```
src/nextchair/
  domain/     # entities/, value_objects/, rules/
  services/   # ports/, use cases
  data/       # repositories/, migrations/
  agent/      # graph, nodes, prompts, tools
  channels/   # cli/, api/
web/          # Angular web chat
tests/        # unit and integration
evals/        # conversation evaluation
```

Details, data model and web design (colors and typography) are in the [design](specs/design.md).

## Roadmap

| Milestone | Result |
|---|---|
| M0 Foundation | project, database and CI |
| M1 Domain | booking rules without AI |
| M2 Conversation | terminal chat with confirmation |
| M3 Memory | history, profile and "the usual" |
| M4 Portfolio | evaluation, logs, API and web chat |

Progress is tracked in [tasks](specs/tasks.md).

## Spec-driven development

The specs are the source of truth. Code follows them.

| Order | Document | Answers |
|---|---|---|
| 1 | [constitution.md](specs/constitution.md) | Which rules never bend? |
| 2 | [requirements.md](specs/requirements.md) | What must the system do? |
| 3 | [design.md](specs/design.md) | How will we build it? |
| 4 | [tasks.md](specs/tasks.md) | In which order? |

### Workflow

1. Pick the next unchecked task.
2. Re-read the requirements it references.
3. Write the tests from the acceptance criteria and watch them fail.
4. Implement until they pass.
5. If reality disagrees with the spec, change the spec first, then the code.
6. Check the task off and commit, citing the requirement IDs.
