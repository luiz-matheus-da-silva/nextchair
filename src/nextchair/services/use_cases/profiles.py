"""Reading and changing what a customer has told us about themselves (FR-41, FR-43)."""

from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.domain.value_objects.profile_change import ProfileChange
from nextchair.services.errors import ConcurrencyConflict
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWorkFactory

# The version of a profile that does not exist yet.
NO_PROFILE = 0


class Profiles:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock

    def view(self, customer_id: CustomerId) -> tuple[Customer | None, CustomerProfile | None]:
        with self._unit_of_work() as uow:
            return uow.customers.get(customer_id), uow.customers.get_profile(customer_id)

    def differs(self, customer_id: CustomerId, change: ProfileChange) -> bool:
        customer, profile = self.view(customer_id)
        if change.name and (customer is None or customer.name != change.name):
            return True
        current = profile or self._empty(customer_id)
        return current.apply(change, self._clock.now()) is not current

    def change(
        self, customer_id: CustomerId, change: ProfileChange, *, expected_version: int
    ) -> None:
        """Apply a confirmed change, unless the profile moved on meanwhile (NFR-11)."""
        now = self._clock.now()
        with self._unit_of_work() as uow:
            uow.customers.add_if_missing(Customer(id=customer_id, created_at=now))
            if change.name:
                uow.customers.rename(customer_id, change.name)
            stored = uow.customers.get_profile(customer_id)
            current = stored or self._empty(customer_id)
            changed = current.apply(change, now)
            # Already so: a repeated confirmation writes nothing.
            if changed is not current:
                if (stored.version if stored else NO_PROFILE) != expected_version:
                    raise ConcurrencyConflict
                if stored is None:
                    uow.customers.add_profile_if_missing(changed)
                elif not uow.customers.update_profile(changed, expected_version):
                    raise ConcurrencyConflict
            uow.commit()

    def _empty(self, customer_id: CustomerId) -> CustomerProfile:
        return CustomerProfile(customer_id=customer_id, updated_at=self._clock.now())
