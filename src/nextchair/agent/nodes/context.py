"""The collaborators that several nodes need."""

from dataclasses import dataclass
from zoneinfo import ZoneInfo

from nextchair.agent.replies import Replies
from nextchair.services.ports.clock import Clock
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.customers import Customers
from nextchair.services.use_cases.list_upcoming import ListUpcomingAppointments
from nextchair.services.use_cases.profiles import Profiles


@dataclass(frozen=True, slots=True)
class Shop:
    availability: Availability
    customers: Customers
    profiles: Profiles
    upcoming: ListUpcomingAppointments
    clock: Clock
    zone: ZoneInfo

    def replies(self) -> Replies:
        return Replies(self.availability.catalog(), self.zone)
