# Three languages: how it works

A study note on FR-80 to FR-84.

## What is translated where

| Text | Where | Why there |
|---|---|---|
| Chat replies, options, reasons, home row headings | `src/nextwatch/agent/texts.py` | the server writes them |
| Labels, buttons, errors, genre names on screen | `web/src/app/core/i18n.ts` | the browser writes them |
| Title names and descriptions | the catalogue (`name_es`, `name_pt`, ...) | they are data, from Wikidata |

Each table has one row per text with three columns. A missing translation is then a failing test
(Python) or a compile error (TypeScript), not a surprise on screen.

## The domain stays in English

Genres and intents are codes. `for_you` returns *why* it suggests a title (a `Reason`), and the
channel words it. A rule that returned a sentence would have to know the language.

## Which language a reply uses

1. The account has a language, first taken from the browser.
2. The model that reads each message also names its language. No extra call.
3. Only a sentence of three words or more changes the reply's language: "ok" says nothing.
4. A tapped option keeps the language it was offered in.

## Limits

- Titles without a Portuguese or Spanish label in Wikidata keep their English name.
- Chat history already on screen is not translated when the language changes.
- The translations have not been reviewed by a native speaker.
