"""Registering a customer and recording who they are (FR-02)."""

from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWorkFactory


class Customers:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock

    def register(self, customer_id: CustomerId, name: str | None = None) -> Customer:
        """Return the customer, creating them on first contact."""
        with self._unit_of_work() as uow:
            uow.customers.add_if_missing(
                Customer(id=customer_id, name=name, created_at=self._clock.now())
            )
            if name is not None:
                uow.customers.set_name_if_missing(customer_id, name)
            found = uow.customers.get(customer_id)
            uow.commit()
        assert found is not None, "inserted in the same transaction"
        return found

    def add_profile(self, profile: CustomerProfile) -> None:
        with self._unit_of_work() as uow:
            uow.customers.add_profile_if_missing(profile)
            uow.commit()
