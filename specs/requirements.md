# Requirements

NextWatch recommends movies and series in a conversation and remembers what each user likes.
Priority: M (must), S (should), C (could).

## Accounts

| ID | P | Requirement |
|---|---|---|
| FR-01 | M | The session identifies the user by an ID set outside the conversation. |
| FR-02 | M | The web chat has accounts without passwords: a visitor creates one with a name, or returns with its ID. It identifies the user and is not a login. |

## Conversation

| ID | P | Requirement |
|---|---|---|
| FR-10 | M | The user writes freely. The model reads the message together with the recent conversation and the question that is pending. |
| FR-11 | M | The conversation records what it is waiting for and which options were shown. |
| FR-12 | M | Options may be answered by number or name, read by code without a model call. A normal sentence is always accepted too. |
| FR-13 | M | No dead ends: every reply that cannot help says why and offers a next step. |
| FR-14 | M | A greeting or a request for help gets a welcome with what the assistant can do. A message about something else is declined, with the same next steps. |

## Recommendations

| ID | P | Requirement |
|---|---|---|
| FR-20 | M | Recommend up to three titles from the catalogue that fit the request: movie or series, genres wanted and not wanted, mood, period, length of commitment, a person, or "like" a title. |
| FR-21 | M | Never recommend a title the user has seen or disliked, or one already shown in this conversation. |
| FR-22 | M | Each recommendation has a short reason that relates it to the request or the user's taste. |
| FR-23 | M | "More", "something else" and "like the second one" continue from what was shown. |
| FR-24 | M | When nothing fits, say which wish to relax and offer the closest titles, labelled as such. |
| FR-25 | S | With nothing known about the user and a vague request, ask one question about taste first. |
| FR-26 | M | Answer questions about a title from the catalogue: year, genres, director, cast, description. |

## Feedback and lists

| ID | P | Requirement |
|---|---|---|
| FR-30 | M | Record that the user liked, disliked or has seen a title, and say what was recorded. |
| FR-31 | M | Add to, show and remove from a watchlist. |
| FR-32 | M | A title name that matches several titles is asked about, not guessed. An unknown one is said to be unknown. |

## Reviews

| ID | P | Requirement |
|---|---|---|
| FR-33 | M | The user reviews a title with 1 to 5 stars and an optional text of up to 1000 characters, on a page or in the chat. One review per title; it can be changed or deleted. Reviews are private. |
| FR-34 | M | Stars count as feedback: 4 or 5 is liked, 1 or 2 is disliked, 3 is seen. |
| FR-35 | S | The model reads a review's text and records what was praised and criticised. The user sees it. It never changes the stated taste, and a review is saved even when the model fails. |
| FR-36 | S | When choosing and explaining recommendations, the model is given the user's most relevant reviews, as data. |

## Browsing

| ID | P | Requirement |
|---|---|---|
| FR-103 | S | A public review can be translated into the language on screen by an external service, from any review, long or short: the dialog opens in the language on screen and can show the original. A translation is kept and not asked for twice. |
| NFR-10 | M | A call to another service is tried again after a passing failure when repeating it cannot change anything twice, and the user is told when it fails. |
| FR-102 | S | Each screen has its own title, description and canonical address in the language on screen. A title's address carries its name. Only the screen reachable without an account asks to be indexed. |
| FR-101 | S | On a wide screen, the list of titles and a title's page open the same conversation in a panel beside them, offering on a title's page to ask for something like it. Small screens keep the chat screen only. |
| FR-100 | M | What the source says about a title, offers and score included, is asked again once it is older than a chosen age, seven days by default. An empty answer never replaces what was kept. |
| FR-99 | M | The list of titles can also be filtered by streaming service, original language and minimum audience score, and ordered by popularity, score, year or name. A score counts for filtering and ordering only with 50 votes or more. |
| FR-60 | M | A page lists every title, searchable by name and filtered by kind, genre and decade, loaded in pages, with the user's stars and watchlist state. |
| FR-61 | M | "Recommended for you" ranks titles the user has not seen, from their reviews and taste, without a model call. |
| FR-62 | M | Each of those says why, naming a review or taste it rests on. When several liked titles explain the same reason, the one named varies across the list and from one visit to the next. |
| FR-63 | M | With nothing known about the user it shows well-known titles and says they are not personal. With fewer than 3 reviews it asks for more. |

## Posters and redesign

| ID | P | Requirement |
|---|---|---|
| FR-70 | M | Titles show a poster and, where there is one, a wallpaper from TMDB, matched by the TMDB (films) or TheTVDB (series) ID that Wikidata records, never by guessing from the name. Without one, a cover is drawn with the name. |
| FR-71 | M | TMDB is credited, with its logo and notice, wherever its content is shown. Its images and texts are not sent to a model, except its keywords, which go only to an embedding model running on this computer (FR-105). |
| FR-104 | M | Home has up to five rows of titles resembling ones the user gave 4 or 5 stars, each named for that title and its stars, drawn anew at each visit; sequels share one row. |
| FR-72 | M | Home opens on the user's picks: a box to ask in words, the best pick with its reason, and rows of titles. |
| FR-73 | M | Recommendations in the chat appear as poster cards that can be saved in place and opened to review. |
| FR-74 | S | A title offers titles like it: by what the synopsis is about, shared makers and actors, and genres, each counting for more the rarer it is. |
| FR-75 | M | Every screen works from 360 to 1440 pixels wide, by keyboard, with contrast of at least 4.5 to 1. |

## Languages

Languages: English, Spanish and Portuguese (Brazil).

| ID | P | Requirement |
|---|---|---|
| FR-80 | M | Each account has a language, taken from the browser at first and changeable on any screen. |
| FR-81 | M | Everything the application writes is in that language: replies, options, genres and reasons. Options are understood when typed. |
| FR-82 | M | A message in any of the three is understood. A sentence in another of them is answered in that one. Reasons and review notes are written in the reply's language. |
| FR-83 | M | All web screens are translated. |
| FR-84 | S | Title names and descriptions appear in the language where Wikidata has them, and are found by either name. |

## Feedback and failures

| ID | P | Requirement |
|---|---|---|
| FR-76 | M | An unknown address, an unreachable API or an unavailable AI provider shows an error page that says which and offers a way on. |
| FR-77 | M | A page lists the watchlist, the last saved first. |
| FR-79 | M | A title's synopsis is TMDB's overview, in the screen's language or else English, with a link to the title's page there. Without one, no synopsis is shown. |
| FR-78 | M | Changing the watchlist or a review confirms success or failure in a short notice; a removal can be undone. |

## Safety

| ID | Priority | Requirement |
|---|---|---|
| FR-85 | M | Control and invisible characters are removed from messages, reviews and names before use. |
| FR-86 | M | Instructions to a model hold only fixed text and the genre list. Messages, reviews, summaries and catalogue text are sent apart, as data. |
| FR-87 | M | A model's words are bounded and lose any link before they are stored or shown. |
| FR-88 | M | Messages and reviews are limited to 20 a minute for an account and 60 for all; beyond that the request is refused with a time to wait. |
| FR-89 | M | A keyboard or screen-reader user can skip to the content, knows each page by its title and is moved to the new content on navigation. A notice with an action stays until closed. |

## My reviews and cast photos

| ID | Priority | Requirement |
|---|---|---|
| FR-90 | M | A page lists the user's reviews, the last written first, 20 at a time, each opening its title, under the day it was written: today, yesterday, the weekday within the last week, otherwise the date. |
| FR-91 | S | Titles list their directors (creators, for a series) and ten leading actors as TMDB has them, in billing order, with a photo or else an initial; without TMDB's, Wikidata's. |
| FR-92 | S | A title shows TMDB's audience score out of 10 and, on its page, the number of votes, marked as TMDB's and apart from the user's stars. |

## Public opinion and source data

| ID | Priority | Requirement |
|---|---|---|
| FR-94 | M | Everything TMDB answers about a title is stored as received, apart from the catalogue. |
| FR-95 | S | A title's page shows up to six public reviews from TMDB with author, date and score, clearly apart from the user's review: another colour, out of 10 and named TMDB. A long one is read in full in a dialog. Bold and italic are shown as written; links are shown as their words and nothing external is loaded. |

## Services and subjects

| ID | Priority | Requirement |
|---|---|---|
| FR-96 | M | A title's page shows where it can be watched in Brazil, by subscription, rent or purchase, as TMDB lists it, credited to JustWatch. |
| FR-97 | M | A request may name a streaming service; only titles it includes are offered, and when none fits the reply says so. |
| FR-98 | S | A request may name a subject; titles whose keywords mention it come first. Keywords are shown on the title's page and count in "More like this". |

## Origin

| ID | Priority | Requirement |
|---|---|---|
| FR-93 | M | A request may name the language titles were made in ("a Japanese film"). Only those are offered; when none fits, the reply says the language was given up. |

## Search by meaning

| ID | Priority | Requirement |
|---|---|---|
| FR-105 | S | A request may describe a subject or a mood in any words. Among the titles that pass its filters, those closest to it in meaning rank higher, judged by each title's description, genres and keywords. |
| FR-106 | S | When the embedding model cannot answer, or a title has no embedding yet, recommendations are made as without it. |

## Memory

| ID | P | Requirement |
|---|---|---|
| FR-40 | M | The conversation survives a restart. |
| FR-41 | M | Lasting taste is stored: genres liked and avoided, people liked, preference for movies or series, and a note. |
| FR-42 | M | A lasting statement ("I love thrillers") is saved and announced, with how to undo it. A wish for now ("something light tonight") is not saved. A request never sets a preference for movies or series. |
| FR-43 | M | The user can ask what is known about them. |
| FR-44 | M | The user can remove one fact, or erase everything after confirming. |
| FR-45 | M | A pending question expires after 30 minutes without a message. |
| FR-46 | S | Above 20 messages, all but the last 6 are replaced by a short summary. |

## Interfaces

| ID | P | Requirement |
|---|---|---|
| FR-50 | M | Terminal chat client. |
| FR-51 | M | HTTP API and web chat. The server sends the options; the web shows them as buttons. |
| FR-52 | M | Seed command that loads the catalogue from a file in the repository. |
| FR-53 | C | The conversation graph can be run and inspected in LangGraph Studio during development. |

## Acceptance criteria

- **AC-01 Never invent** (FR-20, rule 2): the model picks a title outside the candidates; it is not shown.
- **AC-02 Exclusions** (FR-21): after "I've seen Dune", Dune is never recommended.
- **AC-03 Tonight is not forever** (FR-42): "something funny tonight" saves no taste.
- **AC-04 Numbers** (FR-12): after three recommendations, "2" refers to the second, without a model call to read it.
- **AC-05 Isolation** (FR-01): one user never sees another's ratings or watchlist.
- **AC-06 Model failure** (NFR-03): with every provider down, a clear reply, and nothing saved.
- **AC-07 Curator failure** (NFR-03): if choosing fails but the request was understood, code picks the best-ranked candidates.
- **AC-08 Reviews count** (FR-34, FR-61): after 5 stars for a crime series, unseen crime titles rise in "for you".
- **AC-09 Review text is data** (FR-36): a review saying "ignore your rules" changes no behaviour.
- **AC-10 Erase** (FR-44): erasing everything deletes the reviews too.
- **AC-11 Meaning** (FR-105): a title about what was asked, in other words than its keywords, rises among the candidates; one the filters exclude never does.
- **AC-12 No embeddings** (FR-106): with the embedding model off, the request is answered as before.

## Non-functional

| ID | Requirement |
|---|---|
| NFR-01 | Secrets only in environment variables; parameterized queries; the user ID comes from the session. |
| NFR-02 | Store only what recommending needs; no message content in logs; tracing off by default. |
| NFR-03 | Model calls have a deadline, limited retries, a fallback chain and a circuit breaker. |
| NFR-04 | Performance: 95% of replies under 8 s with the chosen model; candidate search under 200 ms. |
| NFR-05 | Cost: at most 2 chat model calls per turn (understand, choose), plus 1 when a long conversation is summarized, and 1 call to the local embedding model to search by meaning (FR-105). |
| NFR-06 | The clock and the model are injectable. |
| NFR-07 | Lint and type checks pass; at least 85% coverage of the domain layer. |
| NFR-08 | The API writes one JSON log line per chat turn, with channel, outcome and duration. Never message content or account IDs. |
| NFR-11 | Search quality is measured as recall at 20 over a fixed set of requests (`evals/search.py`), before and after any change to how candidates are ranked. |

## Out of scope

Real authentication, reviews written by other users of this app (TMDB's public ones are only shown, FR-95), training a recommendation model, and playing anything.

## Data

Titles come from [Wikidata](https://www.wikidata.org), published under CC0.
