# Constitution

Non-negotiable rules. A change that breaks one of them is rejected.

1. **The model interprets; the code decides.** The LLM extracts intent and writes replies. Availability, prices, dates and permissions are computed by code.
2. **The database enforces invariants.** Double booking must be impossible even if the application has a bug.
3. **No write without confirmation.** Booking, rescheduling and cancelling need an explicit "yes" from the customer.
4. **Never invent.** Services, prices, professionals and time slots come only from the database.
5. **A customer sees only their own data.** Identity comes from the session, never from message text or model output.
6. **Tests do not call a real model.** Model quality is measured separately, by the evaluation suite.
7. **Summaries never overwrite facts.** Profile data changes only through explicit profile updates.
8. **English everywhere:** code, docs, prompts, UI and commit messages.
