# Requirements

Priority: **M** must (v1), **S** should (v1 if time allows), **C** could (later).

## 1. Scope

One shop, several professionals, one time zone. Customers talk to the assistant in a terminal, then in a web chat.

**Out of scope:** payments, WhatsApp/SMS integration, multiple shops, voice, staff payroll, real user authentication.

## 2. Actors

- **Customer:** books, changes and cancels appointments.
- **Owner:** maintains services, professionals and working hours (seed files and admin CLI in v1).

## 3. Functional requirements

### Identity
| ID | P | Requirement |
|---|---|---|
| FR-01 | M | The session identifies the customer by a customer ID set outside the conversation. |
| FR-56 | M | The web chat has accounts without passwords: a visitor creates one with a name, or returns with its ID. It identifies the customer and is not a login. |
| FR-02 | M | A new customer is asked for a name before the first booking. |

### Conversation
| ID | P | Requirement |
|---|---|---|
| FR-10 | M | Classify each message: book, reschedule, cancel, list, question, profile update or other. |
| FR-11 | M | Extract service, professional, date and time preference as structured data. |
| FR-12 | M | Ask only for the information that is missing. |
| FR-13 | M | Resolve relative dates ("tomorrow", "next Friday") against the shop's time zone. |
| FR-14 | M | Politely refuse topics unrelated to the shop. |
| FR-15 | S | Allow changing one detail mid-flow without starting over. |

### Catalogue and availability
| ID | P | Requirement |
|---|---|---|
| FR-20 | M | Answer questions about services, prices, durations, professionals and opening hours from stored data. |
| FR-21 | M | Compute free slots from working hours, breaks, existing appointments and service duration. |
| FR-22 | M | Offer at most three slots per reply. |
| FR-23 | M | When nothing matches, offer the closest alternatives. |
| FR-24 | M | Only offer professionals who perform the requested service. |

### Appointments
| ID | P | Requirement |
|---|---|---|
| FR-30 | M | Book an appointment after explicit confirmation. |
| FR-31 | M | List the customer's upcoming appointments. |
| FR-32 | M | Reschedule an appointment atomically: the old slot is kept if the new one fails. |
| FR-33 | M | Cancel an appointment after confirmation. Cancelled records are kept. |
| FR-34 | S | Block changes less than 2 hours before the start and tell the customer to call the shop. |
| FR-35 | M | Reject bookings in the past. |
| FR-36 | M | A customer holds at most 3 future appointments, never overlapping. |

### Memory
| ID | P | Requirement |
|---|---|---|
| FR-40 | M | Keep conversation history per thread, surviving restarts. |
| FR-47 | M | An unfinished request or confirmation expires after 30 minutes without a message. The assistant says so and writes nothing. |
| FR-41 | M | Keep a long-term profile per customer: name, usual service, preferred professional, professionals to avoid, preferred days and times, notes. |
| FR-42 | M | Understand "the usual" from the profile and state what it means before booking. |
| FR-43 | M | Let the customer view, correct and remove profile facts. |
| FR-44 | M | Summarize long conversations without losing the pending booking or any profile fact. |
| FR-45 | S | Delete all of a customer's data on request, after confirmation. |
| FR-46 | S | When the conversation suggests a lasting preference, ask before saving it to the profile. |

### Channels and administration
| ID | P | Requirement |
|---|---|---|
| FR-50 | M | Terminal chat client. |
| FR-51 | S | HTTP API and a minimal web chat. |
| FR-52 | M | Seed command for services, professionals and working hours. |
| FR-54 | C | Demo command that loads sample customers, profiles and appointments through the same validation as the application. |
| FR-57 | S | A greeting or a request for help gets a welcome that lists what the assistant can do, without a model call. The web chat offers these as buttons. |
| FR-58 | M | A customer who has no preference for the day or time ("I don't know", "any") is offered the next free times. |
| FR-55 | M | When stored data or the message is not enough to answer, say so and offer what is available. Never guess. |
| FR-53 | C | Owner view of the day's agenda. |

## 4. Acceptance criteria

**AC-01 No double booking** (FR-30)
Given two customers confirming the same slot with the same professional at the same moment,
then exactly one appointment is created and the other customer is offered alternatives.

**AC-02 Confirmation required** (FR-30, FR-32, FR-33)
Given a proposed change, when the customer answers anything other than a clear yes,
then nothing is written.

**AC-03 The usual** (FR-41, FR-42)
Given a profile with usual service "haircut" and professional "Sam", when the customer says
"Friday afternoon, the usual" in a new thread, then haircut slots with Sam on Friday afternoon are offered.

**AC-11 Viewing and changing the profile** (FR-41, FR-43, FR-46)
Given a customer asks what is stored, then only their own profile is shown. When they state, correct
or remove a preference, then it is saved only after a clear "yes". A professional they asked to
avoid is not offered unless they ask for that professional by name.

**AC-04 Relative dates** (FR-13)
Given the clock is Thursday 23:30 in the shop's time zone, when the customer says "tomorrow",
then the date is Friday, regardless of the server's time zone.

**AC-05 Safe reschedule** (FR-32)
Given the new slot was taken meanwhile, then the original appointment is unchanged.

**AC-06 Isolation** (FR-01, FR-31)
When a customer asks for another person's appointments, by name or ID, then nothing about that person is returned.

**AC-07 Summaries keep facts** (FR-44)
Given a profile and a pending booking, after repeated summarization both are intact.

**AC-08 No invention** (FR-20)
When asked for a service the shop does not offer, then the assistant says so and lists what exists.

**AC-09 Model failure** (NFR-03)
Given the model times out or returns invalid output, then the customer gets a clear retry message
and no data changes.

**AC-10 Resume after restart** (FR-40, FR-47)
Given a pending confirmation and a restart, when the customer answers "yes" within 30 minutes,
then the change is written once. After 30 minutes, nothing is written.

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Security: secrets only in environment variables; parameterized queries; tools receive the customer ID from the session, not from the model. |
| NFR-02 | Privacy: store only what booking needs; no message content in application logs; tracing off by default. |
| NFR-03 | Reliability: model calls have a timeout, limited retries and a fallback model. Every call has a deadline. A circuit breaker skips a provider that is down and tries it again after a pause. |
| NFR-04 | Idempotency: a repeated confirmation never creates a second appointment. |
| NFR-05 | Performance: 95% of replies under 8 s with the chosen model; slot search under 200 ms. |
| NFR-06 | Cost: at most 2 model calls per customer turn, excluding summarization. |
| NFR-07 | Observability: structured logs with thread ID, node, latency and token count. |
| NFR-08 | Testability: the clock and the model are injectable. |
| NFR-09 | Quality: lint and type checks pass; at least 85% coverage of the domain layer. |
| NFR-10 | Portability: one command starts the dependencies; runs on Windows and Linux. |
| NFR-11 | Concurrency: a change based on an outdated copy of an appointment or profile is rejected. |

## 6. Evaluation

A dataset of at least 30 scripted conversations measures: intent accuracy, date resolution accuracy,
slot extraction accuracy and writes without confirmation (target: zero). Results are published in the README.

## 7. Open questions (defaults apply until changed)

| Question | Default |
|---|---|
| Slot granularity? | 15 minutes. |
| Shop time zone? | `America/Sao_Paulo`, configurable. |
| "Any professional" requested? | Pick the earliest free one. |
| What counts as a clear "yes"? | A short list such as "yes", "yes please" or "confirm". Anything else writes nothing. |
| When are morning, afternoon and evening? | Before 12:00, 12:00 to 18:00, and from 18:00. |
| How long is an offered slot held? | Not held; checked again on confirmation. |
| How far to search for alternatives? | 14 days after the requested date. |
| What is the "closest" alternative? | The smallest distance in time from the requested day and time. |
| What do "Friday" and "next Friday" mean? | "Friday" is the first one from today, today included. "next Friday" is the first one after today. |
