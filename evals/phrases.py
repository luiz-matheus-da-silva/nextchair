"""Sentences and the fields a model must extract from them. Never copy one into the prompt."""

from typing import Any

# Said before each sentence, so that old details are there to be wrongly picked up.
HISTORY = (
    ("customer", "haircut tomorrow at 1pm"),
    ("assistant", "Booked: Haircut with Alex on Friday 08 January at 13:00."),
)

CASES: list[tuple[str, dict[str, Any]]] = [
    ("haircut tomorrow at 3pm", {"intent": "book", "day": "tomorrow", "time": "15:00"}),
    ("haircut tomorrow at 5pm", {"intent": "book", "time": "17:00"}),
    ("a beard trim friday at 9", {"service": "Beard trim", "weekday": "friday", "time": "09:00"}),
    ("tomorrow afternoon", {"day": "tomorrow", "time_of_day": "afternoon"}),
    ("i need my hair and beard done", {"intent": "book", "service": "Haircut and beard"}),
    ("is Sam free next saturday?", {"professional": "Sam", "day": "next_weekday"}),
    ("cancel the second one", {"intent": "cancel", "choice": 2}),
    ("move it to 4pm", {"intent": "reschedule", "time": "16:00"}),
    ("show me my appointments", {"intent": "list"}),
    ("how much is it?", {"intent": "question", "topic": "prices"}),
    ("what time do you open on friday?", {"intent": "question", "topic": "hours"}),
    ("what's the weather?", {"intent": "other"}),
    ("my name is Priya", {"intent": "profile_update", "customer_name": "Priya"}),
]

# Need the profile fields added in T31.
PROFILE_CASES: list[tuple[str, dict[str, Any]]] = [
    ("i don't like Alex", {"intent": "profile_update", "change": "avoid", "professional": "Alex"}),
    ("please stop booking me with Sam", {"change": "avoid", "professional": "Sam"}),
    ("I always want Sam from now on", {"change": "set", "professional": "Sam"}),
    ("I usually come on fridays", {"change": "set", "preferred_days": ["friday"]}),
    ("my usual is a beard trim", {"change": "set", "service": "Beard trim"}),
    ("what do you know about me?", {"intent": "profile_update", "change": "view"}),
    ("forget my preferred barber", {"change": "remove", "about": "professional"}),
    ("I don't prefer any particular time anymore", {"change": "remove", "about": "time"}),
    ("remember that I have a sensitive scalp", {"change": "set"}),
]
