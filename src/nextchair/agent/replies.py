"""Every sentence the assistant writes. Facts come from stored data, never from the model."""

from collections.abc import Sequence
from datetime import datetime
from zoneinfo import ZoneInfo

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.profile_change import Fact, ProfileChange
from nextchair.domain.value_objects.schedule import Weekday
from nextchair.services.ports.catalog import Catalog

WELCOME = (
    "Hello! I can help you:\n"
    "- book, move or cancel an appointment\n"
    "- see your appointments\n"
    "- check services, prices, our team and opening hours\n"
    "- remember your preferences\n"
    "What would you like to do?"
)
ASK_DAY = "Which day would you like?"
ASK_NEW_TIME = "When would you like to move it?"
ASK_NAME = "I can book that. What is your name?"
ANSWER_YES_OR_NO = "Please answer yes or no."
NOT_BOOKED = "Nothing was booked. Tell me what you would like to change."
NOT_CHANGED = "Nothing was changed."
EXPIRED = "It has been a while, so I dropped what we were doing. Nothing was changed."
DROPPED = "OK, I dropped that."
OTHER_TIME = "No problem. Tell me another day or time."
ALREADY_SAVED = "That is already what I have."
ASK_WHAT_TO_CHANGE = "What would you like me to remember, change or forget about you?"
SAVED = "Saved."
PROFILE_OUTDATED = "Your preferences changed meanwhile. Please tell me again."
NO_USUAL = "I don't have a usual saved for you."
NO_SLOTS = "I found no free time. Please try another day or professional."
NO_APPOINTMENTS = "You have no upcoming appointments."
LIMIT_REACHED = "You already have 3 upcoming appointments, which is the maximum."
ALREADY_BOOKED = "You already have an appointment at that time."
IN_THE_PAST = "That time has passed."
TOO_LATE = "It starts in less than 2 hours. Please call the shop to change it."
OUTDATED = "That appointment changed meanwhile. Please ask again."
SHOP_NOT_READY = "The shop has not published its services yet. Please call the shop."
NO_INFORMATION = (
    "I don't have that information. I can tell you about services, prices, durations, "
    "our team and opening hours."
)
DID_NOT_UNDERSTAND = "Sorry, I did not get that."
SAID = "This is what I said:\n"
EXAMPLES = 'For example, say "Friday" or "tomorrow at 3pm".'
ANY_HINT = 'Say "any" to see the next free times.'
NEXT_FREE = "The next free times are:"


class Replies:
    def __init__(self, catalog: Catalog, zone: ZoneInfo) -> None:
        self._zone = zone
        self._catalog = catalog
        self._services = {s.id: s for s in catalog.services}
        self._professionals = {p.id: p.name for p in catalog.professionals}

    def ask_service(self) -> str:
        names = ", ".join(s.name for s in self._active_services())
        return f"Which service would you like? We offer: {names}."

    def unknown(self, names: tuple[str, ...]) -> str:
        return (
            f"I don't know {', '.join(names)}. Our services are: "
            f"{', '.join(s.name for s in self._active_services())}. "
            f"Our team: {', '.join(p.name for p in self._active_professionals())}."
        )

    def nobody_offers(self, service_id: ServiceId) -> str:
        return f"Nobody offers {self._services[service_id].name} at the moment."

    def does_not_do(self, professional_id: ProfessionalId, service_id: ServiceId) -> str:
        others = ", ".join(
            p.name for p in self._active_professionals() if service_id in p.service_ids
        )
        return (
            f"{self._professionals[professional_id]} does not do "
            f"{self._services[service_id].name}. {others} does."
        )

    def closed(self, weekday: Weekday, professional_id: ProfessionalId | None) -> str:
        day = weekday.name.capitalize()
        if professional_id:
            return f"{self._professionals[professional_id]} does not work on {day}."
        return f"We are closed on {day} for that service."

    def offers(self, offers: tuple[Offer, ...], intro: str) -> str:
        if not offers:
            return f"{intro} {NO_SLOTS}".strip()
        lines = [
            f"{number}. {self._when(o.period.start)} with {self._professionals[o.professional_id]}"
            for number, o in enumerate(offers, start=1)
        ]
        return "\n".join([intro, *lines, "Which one?"])

    def confirm_booking(self, offer: Offer, service_id: ServiceId) -> str:
        return f"Please confirm: {self._summary(offer, service_id)}. Book it? (yes/no)"

    def booked(self, offer: Offer, service_id: ServiceId) -> str:
        return f"Booked: {self._summary(offer, service_id)}."

    def confirm_move(self, offer: Offer, service_id: ServiceId, old: datetime) -> str:
        return (
            f"Please confirm: move your {self._services[service_id].name} from {self._when(old)} "
            f"to {self._when(offer.period.start)} with "
            f"{self._professionals[offer.professional_id]}. Move it? (yes/no)"
        )

    def moved(self, offer: Offer, service_id: ServiceId) -> str:
        return f"Moved: {self._summary(offer, service_id)}."

    def confirm_cancel(self, offer: Offer, service_id: ServiceId) -> str:
        return f"Cancel your {self._summary(offer, service_id)}? (yes/no)"

    def cancelled(self, offer: Offer, service_id: ServiceId) -> str:
        return f"Cancelled: {self._summary(offer, service_id)}."

    def limit_reached(self, appointments: Sequence[Appointment]) -> str:
        listed = self.appointments(appointments, LIMIT_REACHED)
        return f"{listed}\nYou can move or cancel one of them."

    def appointments(self, appointments: Sequence[Appointment], intro: str) -> str:
        lines = [
            f"{number}. {self._services[a.service_id].name} with "
            f"{self._professionals[a.professional_id]} on {self._when(a.period.start)}"
            for number, a in enumerate(appointments, start=1)
        ]
        return "\n".join([intro, *lines])

    def usual(self, service_id: ServiceId, professional_id: ProfessionalId | None) -> str:
        with_whom = f" with {self._professionals[professional_id]}" if professional_id else ""
        return f"Your usual is {self._services[service_id].name}{with_whom}."

    def only_avoided(self, service_id: ServiceId) -> str:
        names = ", ".join(
            p.name for p in self._active_professionals() if service_id in p.service_ids
        )
        return (
            f"Only {names} does {self._services[service_id].name}, and you asked me not to offer "
            "them. Ask for them by name if you would like that."
        )

    def profile(self, customer: Customer | None, profile: CustomerProfile | None) -> str:
        lines = []
        if customer and customer.name:
            lines.append(f"Name: {customer.name}")
        if profile:
            if profile.usual_service_id:
                lines.append(f"Usual service: {self._services[profile.usual_service_id].name}")
            if profile.preferred_professional_id:
                preferred = self._professionals[profile.preferred_professional_id]
                lines.append(f"Preferred professional: {preferred}")
            if profile.avoided_professional_ids:
                avoided = sorted(self._professionals[i] for i in profile.avoided_professional_ids)
                lines.append(f"Not to be offered: {', '.join(avoided)}")
            if profile.preferred_days:
                lines.append(f"Preferred days: {self._days(profile.preferred_days)}")
            if profile.preferred_time:
                lines.append(f"Preferred time: {profile.preferred_time.value}")
            if profile.notes:
                lines.append(f"Notes: {profile.notes}")
        if not lines:
            return "I have nothing saved about you."
        return "\n".join(["This is what I have about you:", *lines])

    def confirm_change(self, change: ProfileChange) -> str:
        parts = []
        if change.name:
            parts.append(f"call you {change.name}")
        if change.usual_service_id:
            parts.append(f"use {self._services[change.usual_service_id].name} as your usual")
        if change.preferred_professional_id:
            parts.append(f"prefer {self._professionals[change.preferred_professional_id]}")
        if change.avoided_professional_id:
            parts.append(f"stop offering {self._professionals[change.avoided_professional_id]}")
        if change.preferred_days:
            parts.append(f"prefer {self._days(change.preferred_days)}")
        if change.preferred_time:
            parts.append(f"prefer the {change.preferred_time}")
        if change.note:
            parts.append(f'note "{change.note}"')
        if change.forget:
            parts.append(self._forgetting(change))
        return f"Should I save this: {', '.join(parts)}? (yes/no)"

    def _forgetting(self, change: ProfileChange) -> str:
        if change.forget is Fact.PROFESSIONAL and change.forgotten_id:
            name = self._professionals[ProfessionalId(change.forgotten_id)]
            return f"forget what you told me about {name}"
        forgotten = {
            Fact.SERVICE: "your usual service",
            Fact.PROFESSIONAL: "your preferred professional",
            Fact.DAYS: "your preferred days",
            Fact.TIME: "your preferred time",
            Fact.NOTES: "your notes",
        }
        assert change.forget, "checked by the caller"
        return f"forget {forgotten[change.forget]}"

    def _days(self, days: frozenset[Weekday]) -> str:
        return ", ".join(day.name.capitalize() for day in sorted(days))

    def price_list(self, service_id: ServiceId | None) -> str:
        return "\n".join(
            f"{s.name}: {s.duration_minutes} minutes, {self._price(s)}"
            for s in self._active_services()
            if service_id in (None, s.id)
        )

    def team(self, service_id: ServiceId | None) -> str:
        return "\n".join(
            f"{p.name}: "
            + ", ".join(s.name for s in self._active_services() if s.id in p.service_ids)
            for p in self._active_professionals()
            if service_id is None or service_id in p.service_ids
        )

    def hours(self, professional_id: ProfessionalId | None) -> str:
        lines = []
        for person in self._active_professionals():
            if professional_id not in (None, person.id):
                continue
            by_day: dict[Weekday, list[str]] = {}
            for period in sorted(self._catalog.working_hours, key=lambda h: h.starts_at):
                if period.professional_id == person.id:
                    by_day.setdefault(period.weekday, []).append(
                        f"{period.starts_at:%H:%M}-{period.ends_at:%H:%M}"
                    )
            # Days with the same hours share a line.
            grouped: dict[str, list[str]] = {}
            for day in sorted(by_day):
                grouped.setdefault(" and ".join(by_day[day]), []).append(day.name[:3].title())
            text = "; ".join(f"{', '.join(days)} {times}" for times, days in grouped.items())
            lines.append(f"{person.name}: {text or 'no hours published'}")
        return "\n".join(lines)

    def _active_services(self) -> list[Service]:
        return [s for s in self._catalog.services if s.active]

    def _active_professionals(self) -> list[Professional]:
        return [p for p in self._catalog.professionals if p.active]

    def _price(self, service: Service) -> str:
        return f"{service.price.currency} {service.price.cents / 100:.2f}"

    def _summary(self, offer: Offer, service_id: ServiceId) -> str:
        service = self._services[service_id]
        return (
            f"{service.name} with {self._professionals[offer.professional_id]} on "
            f"{self._when(offer.period.start)}, {service.duration_minutes} minutes, "
            f"{self._price(service)}"
        )

    def _when(self, moment: datetime) -> str:
        return moment.astimezone(self._zone).strftime("%A %d %B at %H:%M")
