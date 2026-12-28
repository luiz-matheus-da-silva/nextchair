"""Turns what the model reported about the customer into a change that code can apply."""

import re
from collections.abc import Sequence
from typing import Any

from nextchair.agent.schemas.understanding import Understanding
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.profile_change import Fact, ProfileChange
from nextchair.domain.value_objects.schedule import Weekday

# "My usual is a trim" states a preference; it does not ask to book.
_USUAL = re.compile(r"\b(?:the|my) usual\b(?! (?:is|should|to)\b)", re.IGNORECASE)


def asks_for_the_usual(text: str) -> bool:
    return bool(_USUAL.search(text))


def grounded(
    said: Understanding,
    text: str,
    *,
    services: Sequence[str],
    professionals: Sequence[str],
) -> Understanding:
    """Keep only what the message says, and find a name the model left out (FR-55)."""
    words = text.casefold()

    def only_one(names: Sequence[str]) -> str | None:
        found = [name for name in names if re.search(rf"\b{re.escape(name.casefold())}\b", words)]
        return found[0] if len(found) == 1 else None

    def named(value: str | None, names: Sequence[str]) -> str | None:
        if value and value.casefold() in words:
            return value
        return only_one(names)

    service = named(said.service, services)
    note = said.note
    if note and (
        note.casefold() == (service or "").casefold()
        or not all(word in words for word in re.findall(r"\w{4,}", note.casefold()))
    ):
        note = None
    days = [day for day in said.preferred_days or [] if day in words]
    update: dict[str, Any] = {
        "service": service,
        "professional": named(said.professional, professionals),
        "preferred_days": days or None,
        "weekday": said.weekday if said.weekday and said.weekday in words else None,
        "time_of_day": said.time_of_day if said.time_of_day and said.time_of_day in words else None,
        "note": note,
    }
    return said.model_copy(update=update)


def profile_change(
    said: Understanding,
    service_id: ServiceId | None,
    professional_id: ProfessionalId | None,
) -> ProfileChange | None:
    """None when the message names nothing to save or remove."""
    if said.change == "remove":
        about = said.about or _implied_fact(said)
        if about is None:
            return None
        return ProfileChange(forget=Fact(about), forgotten_id=professional_id)
    if said.change == "avoid":
        return ProfileChange(avoided_professional_id=professional_id) if professional_id else None

    days = said.preferred_days or ([said.weekday] if said.weekday else [])
    change = ProfileChange(
        name=said.customer_name,
        usual_service_id=service_id,
        preferred_professional_id=professional_id,
        preferred_days=frozenset(Weekday[day.upper()] for day in days),
        preferred_time=said.time_of_day.value if said.time_of_day else None,
        note=said.note,
    )
    return None if change == ProfileChange() else change


def _implied_fact(said: Understanding) -> str | None:
    if said.professional:
        return "professional"
    if said.time_of_day:
        return "time"
    if said.preferred_days or said.weekday:
        return "days"
    return "service" if said.service else None
