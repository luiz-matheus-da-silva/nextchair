# NextWatch

[![CI](https://github.com/luiz-matheus-da-silva/nextwatch/actions/workflows/ci.yml/badge.svg)](https://github.com/luiz-matheus-da-silva/nextwatch/actions/workflows/ci.yml)

A conversational movie and series recommendation assistant. Say what you feel like in your own words;
it remembers what you like.

This repository was NextChair, a booking assistant. That project is kept under the tag
[`nextchair-final`](https://github.com/luiz-matheus-da-silva/nextwatch/tree/nextchair-final).

## What it does

- Recommends movies and series from free text: "a dark series, no horror", "like Alien but older"
- Finds titles by subject or mood in any words, comparing meaning with local embeddings
- Gives a short reason for each, and never recommends what you have seen or disliked
- Keeps your lasting taste, ratings and watchlist, and shows or erases them when you ask
- Offers shortcuts to tap, but a normal sentence always works
- Takes reviews from 1 to 5 stars, lists every title, and suggests some "for you"
  ([how it works](docs/reviews.md))

## How it works

1. A model reads your message and names what you want.
2. Code searches the catalogue and filters out what must not be shown. A subject or mood is also
   compared by meaning (pgvector).
3. A model chooses among those candidates and says why. A choice outside the list is discarded.

The model never adds a title. The full rules are in the [constitution](specs/constitution.md).

## Stack

Python 3.12, LangGraph, models through OpenRouter, Gemini or Ollama with a fallback chain and circuit
breaker, PostgreSQL 17 with pgvector, Ollama embeddings, FastAPI, Angular.

## Run it

Requires [uv](https://docs.astral.sh/uv/), Docker and Node.js 24.

Copy `.env.example` to `.env`, set a password and at least one model, then:

```
docker compose up -d
uv run nextwatch migrate
uv run nextwatch seed seed/catalogue.json
uv run nextwatch api
```

In another terminal:

```
cd web
npm ci
npm start        # http://localhost:4200
```

The API writes one JSON line per chat turn, with no message content or account ID.

Or talk to it in the terminal with `uv run nextwatch chat`.

There is no login: an account is a name and a random ID. Whoever has the ID can use the account, and
the API listens on this computer only. It is an educational project, not ready for the internet. Your
messages are sent to the model provider you choose.

## Search by meaning

Needs [Ollama](https://ollama.com) on this computer:

```
ollama pull embeddinggemma
uv run nextwatch embed     # after seed and posters; a few minutes, then only what changed
```

Without it, everything works and subjects are matched by keyword text alone. The search is
evaluated with real requests whose expected titles are set beforehand, using recall at 20, one set
to tune it and another kept aside for testing ([method](specs/design.md)).

If you already have a database from an earlier version, `docker compose up -d` replaces the image
and keeps the data; then run `uv run nextwatch migrate`.

## See the graph

```
uv run langgraph dev
```

This opens LangGraph Studio, which needs a free LangSmith account to sign in. Set
`LANGSMITH_TRACING=false` to keep runs from being uploaded. Studio uses one fixed developer account.

## Check it

```
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest --cov       # needs Docker
uv run python evals/run.py openrouter:anthropic/claude-haiku-5.5
uv run python evals/search.py google:gemini-3.5-flash-lite --embedding embeddinggemma
```

## Data

Titles, genres and people come from [Wikidata](https://www.wikidata.org) under
[CC0](https://creativecommons.org/publicdomain/zero/1.0/). Rebuild the file with
`python scripts/fetch_catalogue.py`.

## Specs

[constitution](specs/constitution.md) · [requirements](specs/requirements.md) ·
[design](specs/design.md) · [tasks](specs/tasks.md)

## Languages and images

The app speaks English, Spanish and Portuguese (Brazil): see [docs/languages.md](docs/languages.md).

Images, synopses, cast, scores, public reviews and where to watch come from [TMDB](https://www.themoviedb.org). Put your API Read
Access Token in `.env` as `TMDB_API_TOKEN`, then run:

```bash
uv run nextwatch posters          # new titles, and answers older than 7 days
uv run nextwatch posters --days 0 # everything again
```

Where to watch (Brazil, data from JustWatch) and scores change over time: run the command again
now and then, or schedule it weekly, and restart the API afterwards. The list of titles filters by
kind, genre, decade, streaming service, original language and score, and the chat understands
requests such as "terror na netflix".

Without a token, covers are drawn with the title's name. This product uses the TMDB API but is not
endorsed or certified by TMDB. Titles, genres and people come from
[Wikidata](https://www.wikidata.org) (CC0).
