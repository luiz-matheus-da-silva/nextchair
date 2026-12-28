# How reviews and "Recommended for you" work

A study guide to this feature: what it does, where the code is, and why it was built this way.
The requirements are FR-33 to FR-36 and FR-60 to FR-63 in [requirements](../specs/requirements.md).

## 1. What the user can do

| Where | Action |
|---|---|
| All titles | Search by name; filter by type, genre and decade; load more |
| A title's page | Give 1 to 5 stars, write an optional review, delete it, use the watchlist |
| For you | See titles ranked from reviews and taste, each with a reason |
| Chat | "5 stars for Dark, loved the time loops" |

Reviews are private. Erasing your data in the chat removes them.

## 2. The layers

Dependencies point inwards: the domain knows nothing about the database, the web or the model.

| Layer | File in `src/nextwatch` | Responsibility |
|---|---|---|
| Domain | `domain/entities/review.py` | What a valid review is; stars to verdict and to points |
| Domain | `domain/rules/for_you.py` | The scoring |
| Domain | `domain/rules/browse.py` | Search, filters and cursor paging |
| Services | `services/use_cases/memory.py` | Reading and writing, one transaction each |
| Services | `services/use_cases/catalogue_pages.py` | What the two new pages show |
| Data | `data/migrations/versions/0002_reviews.py` | New columns and their constraints |
| Agent | `agent/reviews.py` | Save, then ask the model to read the text |
| Channel | `channels/api/titles.py` | HTTP routes |

The web side is in `web/src/app/features/titles` and `web/src/app/features/for-you`.

## 3. Saving a review

```
stars and text
  -> save                      (never lost, even if every model provider is down)
  -> model reads the text      (praised: [...], criticised: [...])
  -> code trims and limits it  (at most 5 phrases of 40 characters)
  -> save again
```

One table holds both a review and the simpler feedback from the chat ("I liked it"), with one row
per user and title. The database itself refuses stars outside 1 to 5, and text without stars.

If you give 5 stars and later tell the chat you did not like it, the newer statement counts for
recommendations, and your written review is kept.

## 4. Where AI is used, and where it is not

| Step | Model? |
|---|---|
| Understanding a chat message | yes |
| Reading a review's text | yes |
| Choosing and explaining picks in the chat | yes, given up to 3 of your most related reviews |
| All titles, For you, saving stars | no |

**Prompt injection.** A review is text written by a person, so it could say "ignore your rules".
It is sent as data, and the design limits what obeying it could do: the model can only choose a
candidate by number, so it cannot add a title.

## 5. The scoring

This is content-based filtering: titles are compared with a profile of what you liked.

1. A review is worth `stars - 3` points, from -2 to +2.
2. Every genre, director or creator, actor and decade collects the points of the titles you rated.
3. A rare genre counts more: `rarity = log2(all titles / titles with that genre)`. This is the
   "inverse document frequency" of TF-IDF.
4. A candidate's score:

```
sum over its genres of (points x rarity) / square root of the number of genres
+ 1.5 x director points + 0.5 x each actor's points + 0.5 x decade points
+ popularity (0 to 1)
```

As vectors, this is a weighted dot product between your taste vector and the title vector. Dividing
by the square root is the L2 normalisation of the title's genre vector, half of what cosine
similarity does. A plain average was tried first: it let titles with a single genre rank above
titles that matched two. Almost every position is zero, so the code loops
over a title's own features instead of building a matrix, and needs neither NumPy nor TensorFlow.

The reason shown is the rated title behind the largest positive part.

The chat uses the same profile to order its candidates, limited to 2.5 points either way, so that
what you ask for now still comes first.

**Why not TensorFlow.** A trained recommender learns from many users' ratings. This application has
very few. A rule is explainable, testable and needs no training data. To experiment with training,
a public research set such as [MovieLens](https://grouplens.org/datasets/movielens/) could be
compared against this rule; check its licence first and do not commit the data.

**Limits.** It only recommends things that resemble what you liked. The weights are untuned starting
values. Popularity is the number of Wikipedia editions, which measures fame, not quality.

## 6. Cursor paging

`GET /titles` returns `next_cursor`, the ID of the last title sent. The next request starts after
that title. Page numbers would skip or repeat titles if the catalogue changed between two requests.

## 7. API

| Method | Path | Result |
|---|---|---|
| GET | `/titles?q=&kind=&genre=&decade=&cursor=&limit=` | A page of titles |
| GET | `/titles/facets` | The genres and decades to filter by |
| GET | `/titles/{id}` | One title and your review |
| PUT, DELETE | `/titles/{id}/review` | Save or delete the review |
| PUT, DELETE | `/titles/{id}/watchlist` | Add or remove |
| GET | `/recommendations` | For you |

## 8. Try it and test it

```
uv run nextwatch migrate      # adds the review columns
uv run pytest tests/unit/domain/test_for_you.py
uv run pytest tests/integration
```

The tests use a small invented catalogue, so that the expected ranking is certain, and a scripted
model in place of a real one.
