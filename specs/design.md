# Design

## 1. Stack

Python 3.12, uv, LangGraph, LangChain (OpenRouter, Gemini, Ollama), Pydantic v2, PostgreSQL 17,
SQLAlchemy 2 Core, psycopg 3, Alembic, FastAPI, Angular, pytest with Testcontainers, Ruff, mypy.

One database. A second one (vector or graph) is added only when a requirement needs a question
PostgreSQL cannot answer. Search by meaning (FR-105) does not: the pgvector extension keeps vectors
in PostgreSQL. Embeddings come from a model served by Ollama on this computer.

## 2. Layers

```
src/nextwatch/
  domain/       # pure rules: titles, taste, candidate filtering and ranking
    entities/  value_objects/  rules/
  services/     # ports/ and use_cases/
  data/         # repositories/, migrations/, checkpoints
  agent/        # graph/, nodes/, prompts/, schemas/, llm/
  channels/     # cli/, api/
  bootstrap.py  # composition root
web/            # Angular web chat
```

Ports and adapters with a pure core. Dependencies point inward:
`channels -> agent -> services -> domain`. `data` implements the ports of `services`.
Only `bootstrap.py` knows the concrete classes.

## 3. Graph

```
START -> read_shortcut --matched--> act
              |
              v
          understand (model: message + recent turns + pending question + options shown)
              |
              v
   recommend  -> search (code) -> choose (model) -> check (code) -> reply
   feedback   -> resolve title (code) -> save -> reply
   watchlist  -> reply
   taste      -> show / save / remove / confirm erase
   title info -> reply from the catalogue
   greeting, help, other -> welcome
```

- **Pending question:** `Prompt(kind, options)` in state. Every node that asks something sets it.
- **Understand:** one structured call returning the intent and the wishes. It names things; code
  matches names against the catalogue.
- **Search:** code filters out seen, disliked and already shown, scores the rest and keeps 20.
  A request by subject or mood is also compared by meaning (4.2).
- **Choose:** the model picks up to 3 of those by number and writes one sentence each. A number
  outside the list is dropped. If the call fails, code takes the best ranked (AC-07).
- `user_id` travels in the runtime context, never in the state.

## 4. Ranking

`score = 3 * wanted genres matched + 2 * liked genres matched + 2 * liked people matched
+ 2 * genres shared with the "like" title + popularity (0 to 1)`.
Unwanted and avoided genres exclude a title, unless the user asks for that genre now.
Popularity is the number of Wikipedia editions about the title.

## 4.1 Recommended for you

Content-based, computed by code on each request; nothing is stored.

1. A review is worth `stars - 3` points (-2 to +2). Liked or disliked without stars is +1 or -1.
2. Each genre, director or creator, actor and decade collects the points of the reviewed titles
   that have it. A genre stated as liked adds 2.
3. `rarity(genre) = log2(all titles / titles with the genre)`.
4. `score = sum over the candidate's genres of (points * rarity) / sqrt(number of its genres)
   + 1.5 * director or creator points + 0.5 * points of each actor + 0.5 * decade points
   + popularity (0 to 1)`.

Rated titles, avoided genres and the other kind (when movies or series are preferred) are left
out. A liked person adds 2, like a liked genre. The largest positive part is the reason
shown (FR-62). The weights are starting values, to be tuned.

In the chat, the same profile, limited to plus or minus 2.5 points, is added to the ranking of
candidates, so reviews matter there too without outweighing what is asked for now.

No TensorFlow: a trained recommender learns from the ratings of many users, and this application
has almost none. A scored rule is explainable, testable and needs no training. It sits behind a
port, so a trained model can replace it if the data ever exists.

## 4.2 Search by meaning (FR-105, FR-106)

Keywords match only the same letters: "lawyers and courts" does not find "courtroom". An embedding
turns a text into a vector, and texts that mean alike get vectors that point alike.

- **What is embedded:** per title, its Wikidata description, its genres and its TMDB keywords,
  which 99% of titles have (median 15). Synopses are not sent (FR-71). The embedder is used only
  when Ollama runs on this computer. Vectors are computed locally and never committed.
- **When:** `nextwatch embed` embeds new titles and those whose text or model changed, in batches,
  so an interrupted run resumes.
- **What is compared:** the user's own sentence, kept in the wishes when it names a subject or a
  mood, so that "something else" compares it again. Requests with filters alone call no embedder.
- **Ranking:** hybrid. Filters and exclusions come first and are never undone. Among what fits, the
  similarities are stretched to 0 to 1 and add up to 4 points (one wanted genre is 3).
- **Storage:** `pgvector` in the same PostgreSQL; cosine similarity computed by the database. No
  index: an exact search over about 2000 vectors is fast. HNSW waits until it is needed.
- **Model:** `embeddinggemma` (Gemma terms of use), written to as its model card asks.
- **Fallback:** without a vector, the ranking is the one above, and a warning is logged.
- **Cost:** 40 to 150 ms when the model is loaded, within NFR-04's 200 ms. Loading it takes
  4 to 7 s, so Ollama is asked to keep it for an hour.

## 4.3 Search measurements (NFR-11)

`evals/search.py` compares rankings by recall at 20: of the titles that answer a request, how many
reach the model. The model reads each request once (`evals/search_wishes.json`, read by
`google:gemini-3.5-flash-lite`); taste is empty. `search_cases.py` (20 requests) was used to choose;
`search_holdout.py` (10 requests) was run once, after the choice.

| Set | Ranking | Recall@20 | Requests with at least one |
|---|---|---|---|
| choice | genres and keyword text | 44.8% | 16 of 20 |
| choice | with meaning | 67.5% | 19 of 20 |
| kept aside | genres and keyword text | 45.3% | 9 of 10 |
| kept aside | with meaning | **77.2%** | 10 of 10 |

Best recall on the choice set, over weights from 2 to 24:

| Model | Extracted subjects and mood | The sentence |
|---|---|---|
| `bge-m3` | 58.7% | 61.2% |
| `qwen3-embedding:0.6b` | 61.9% | 65.3% |
| `embeddinggemma` | 60.8% | 67.9% |

The weight barely matters between 2 and 16. The gaps between models are small for 20 requests, so
the choice of model is weak evidence; the gain over no vectors is not. The expected titles were
picked by hand and are not every right answer. 2026-12-28.

## 5. Memory

| Memory | Storage | Key |
|---|---|---|
| Conversation and pending question | PostgreSQL checkpointer | user ID and thread ID |
| Ratings, watchlist, taste | PostgreSQL tables | user ID |

The model sees the recent turns and a short summary of the taste, as data.

## 6. Data model

- `app_user(id, name, created_at)`
- `title(id, kind, name, year, description, popularity)`; `id` is the Wikidata ID
- `title_genre(title_id, genre)`
- `person(id, name)`, `title_person(title_id, person_id, role)`
- `title_embedding(title_id, model, text_hash, embedding)`, one per title and embedding model
- `rating(user_id, title_id, verdict, updated_at)`: liked, disliked or seen
- `watchlist(user_id, title_id, added_at)`
- `rating` also has `stars` (1 to 5, empty for feedback given without stars), `review`, `praised`
  and `criticised`
- `taste(user_id, kind_preference, note, version, updated_at)`
- `taste_genre(user_id, genre, liked)`, `taste_person(user_id, person_id)`

Primary keys prevent duplicates; foreign keys tie every row to an existing user and title.
Erasing a user's memory deletes their rows and their conversations.

## 7. HTTP API

| Method | Path | Purpose |
|---|---|---|
| POST | `/account` | Create an account with a name |
| PUT, GET, DELETE | `/session` | Use an account by its ID, read it, leave it |
| POST | `/chat/messages` | Send a message; returns the reply and its options |
| GET | `/watchlist` | The user's watchlist |
| GET | `/health` | Liveness |
| GET | `/titles` | Search and filter, cursor paging |
| GET | `/titles/{id}` | Details and the user's review |
| PUT, DELETE | `/titles/{id}/review` | Save or remove a review |
| PUT, DELETE | `/titles/{id}/watchlist` | Add or remove |
| GET | `/recommendations` | "For you" |

Errors use RFC 9457. The account ID is kept in an `HttpOnly`, `SameSite=Strict` cookie. Whoever
knows an ID can use the account, so IDs are random and never listed, and the API listens on this
computer only.

## 8. Web design

One centred column (max 723px), conversation anchored above the message box.

| Token | Value |
|---|---|
| `--paper` | `#14161B` |
| `--surface` | `#1D2027` |
| `--ink` | `#ECEDEF` |
| `--ink-muted` | `#A3A8B4` |
| `--line` | `#2E323C` |
| `--line-strong` | `#6B7180` |
| `--accent` | `#F2B544` |
| `--accent-ink` | `#1A1408` |
| `--danger` | `#FF8A80` |

Dark, because people choose what to watch in the evening. Source Sans 3 served by the app, 4px
spacing, radius 6 and 10, borders without shadows, Lucide icons beside their labels, targets of at
least 44px, `prefers-reduced-motion` respected.

## 9. Patterns and code rules

| Pattern | Where | Purpose |
|---|---|---|
| Ports and adapters | `services` (`Protocol`), `data` | rules do not depend on the database |
| Repository, Unit of Work | `data` | SQL in one place, one transaction |
| Constructor injection | `bootstrap.py` | replaceable clock and model |
| State graph | `agent` | explicit conversation flow |

SOLID: one job per use case, node or component; new channels and models are new adapters; small
ports; `services` and `agent` depend on ports. Not an interface for every class.

Front end: feature folders, standalone `OnPush` components, only stores call the API.

Folders group files by role; tests mirror them. Comment why, not what, citing requirement IDs.

## 10. Visual identity

The symbol is a speech bubble with a play triangle cut out: ask, and press play. It is
`web/public/logo.svg`; the tab icon is the same symbol on `--paper`. Its colours are `--accent` and
`--paper`. The wordmark is "NextWatch", one word, in Source Sans 3 Bold and `--ink`, to the right
of the symbol.

## 11. Redesign (proposed)

Patterns taken from familiar products, not their look: Netflix (rows of posters led by one pick),
Letterboxd (stars and reviews around the poster), JustWatch (filters as a bar above a grid) and
IMDb (poster beside the facts on a title page).

| Screen | Layout |
|---|---|
| Home | "Ask NextWatch" box, one large pick with its reason, rows: for you, each strong reason, watchlist, popular movies, popular series |
| Browse | Search and filter chips that stay at the top, poster grid |
| Title | Poster left, facts and actions right, then your review, then similar titles |
| Chat | Conversation with poster cards inside the replies |

- Width: up to 1200px for browsing, 723px for reading and chat.
- Navigation: a top bar on wide screens; on phones, tabs at the bottom (Home, Browse, Chat).
- Poster card: 2 to 3 ratio, name and year below, your stars and a save button on the image.
- Loading shows placeholders of the final shape, so nothing jumps.
- Dark tokens, Source Sans 3 and the logo stay.

Images: the download adds the TMDB ID (Wikidata P4947) for films and the TheTVDB ID (P4835)
for series; a command asks TMDB once per title, most popular first, and stores the
addresses. An empty address records that there was nothing. The key stays in `.env`.

## 12. Languages

- The domain stays in English: genres and intents are codes. Only what is shown is translated, in
  one catalogue of texts per language on each side. A test fails when a key is missing in one.
- The scorer returns why (which review or taste), not a sentence; channels word it.
- No new model call: reading the message also names its language.
- The code, specs and documentation stay in English (constitution).

## 13. Failures and feedback

- One HTTP interceptor sends an unreachable API (no network or a 5xx) to the error page; a chat
  answer flagged `unavailable` does the same for the AI providers. The way back is remembered.
- Every screen changes the watchlist through one service, so notices are the same everywhere.

## 14. Safety of model calls

The model never decides what it may do: it returns a schema, and code checks every field (rule 1).
On top of that:

- **In:** `domain/rules/clean.py` removes control and invisible characters (FR-85).
- **Apart:** the system message is fixed text; everything written by people or third parties goes
  in a user message (FR-86). This lowers the chance of injection; it cannot remove it.
- **Out:** choices are numbers from a list, genres come from a list, words are bounded and lose
  links (FR-87). Erasing still needs an explicit "yes" (FR-45).
- **Cost:** a sliding window per account and overall (FR-88), then deadline and circuit breaker.
- **Measured:** `evals/phrases.py` holds injection attempts for the real models.

## 15. Accessibility

WCAG 2.2 AA is the target. Skip link, translated page titles, focus moved to the content on
navigation, room for the fixed bars around focused elements, visible focus, reduced motion,
contrast of at least 4.5 to 1 for text and 3 to 1 for controls, and no notice that takes an
action away by itself (FR-75, FR-89).

## 16. Speed

- **Images:** TMDB's ready-made sizes: cards load w185, large covers w500 with w185 shown until it
  arrives, phones w185 and w780.
- **Screens:** loaded on demand, then fetched while idle. Long lists are paged, and rows off the
  screen are not laid out.
- **API:** the catalogue is held in memory and found by ID; answers are compressed. Reviews are
  paged in the database by the last row seen, with an index for it.

## 17. Front-end structure

Organized by feature, after the Angular style guide; one concept per file, long templates and
styles beside their component.

- `core/`: what there is one of, by concern: `api`, `i18n`, `account`, `errors`, `notices`,
  `watchlist`.
- `layout/`: the frame around every screen: header, language picker, account menu, footer.
- `shared/ui/`: components that more than one feature draws.
- `features/`: one folder per area of the application, with its screens and what only they use.
