"""Every sentence the assistant writes. Facts come from stored data, never from the model."""

from datetime import datetime
from zoneinfo import ZoneInfo

from nextchair.domain.rules.availability import Offer
from nextchair.services.ports.catalog import Catalog

ASK_DAY = "Which day would you like?"
ASK_NAME = "I can book that. What is your name?"
NOT_BOOKED = "Nothing was booked. Tell me what you would like to change."
DROPPED = "OK, I dropped that booking."
NOT_YET = "I can't do that yet. For now I can book appointments."
NO_SLOTS = "I found no free time. Please try another day or professional."
LIMIT_REACHED = "You already have 3 upcoming appointments, which is the maximum."
ALREADY_BOOKED = "You already have an appointment at that time."
IN_THE_PAST = "That time has passed. Which other time would you like?"


class Replies:
    def __init__(self, catalog: Catalog, zone: ZoneInfo) -> None:
        self._zone = zone
        self._services = {s.id: s for s in catalog.services}
        self._professionals = {p.id: p.name for p in catalog.professionals}
        self._service_names = [s.name for s in catalog.services if s.active]
        self._professional_names = [p.name for p in catalog.professionals if p.active]

    def ask_service(self) -> str:
        return f"Which service would you like? We offer: {', '.join(self._service_names)}."

    def unknown(self, names: tuple[str, ...]) -> str:
        return (
            f"I don't know {', '.join(names)}. Our services are: "
            f"{', '.join(self._service_names)}. Our team: {', '.join(self._professional_names)}."
        )

    def offers(self, offers: tuple[Offer, ...], *, exact: bool, asked_time: bool) -> str:
        if not offers:
            return NO_SLOTS
        if exact:
            intro = "These times are free:"
        elif asked_time:
            intro = "That time is not free. The closest ones are:"
        else:
            intro = "Nothing is free then. The closest times are:"
        lines = [
            f"{number}. {self._when(o.period.start)} with {self._professionals[o.professional_id]}"
            for number, o in enumerate(offers, start=1)
        ]
        return "\n".join([intro, *lines, "Which one?"])

    def confirmation(self, offer: Offer, service_id: object) -> str:
        return f"Please confirm: {self._summary(offer, service_id)}. Book it? (yes/no)"

    def booked(self, offer: Offer, service_id: object) -> str:
        return f"Booked: {self._summary(offer, service_id)}."

    def _summary(self, offer: Offer, service_id: object) -> str:
        service = next(s for key, s in self._services.items() if key == service_id)
        price = f"{service.price.currency} {service.price.cents / 100:.2f}"
        return (
            f"{service.name} with {self._professionals[offer.professional_id]} on "
            f"{self._when(offer.period.start)}, {service.duration_minutes} minutes, {price}"
        )

    def _when(self, moment: datetime) -> str:
        return moment.astimezone(self._zone).strftime("%A %d %B at %H:%M")
