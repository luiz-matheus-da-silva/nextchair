"""Storage of customers and their profiles."""

from typing import Protocol

from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.value_objects.ids import CustomerId


class CustomerRepository(Protocol):
    def get(self, customer_id: CustomerId) -> Customer | None: ...

    def add_if_missing(self, customer: Customer) -> None: ...

    def set_name_if_missing(self, customer_id: CustomerId, name: str) -> None:
        """Never replaces a name: that needs an explicit profile update."""
        ...

    def add_profile_if_missing(self, profile: CustomerProfile) -> None:
        """Never overwrites stored facts (constitution, rule 7)."""
        ...

    def get_profile(self, customer_id: CustomerId) -> CustomerProfile | None: ...

    def update_profile(self, profile: CustomerProfile, expected_version: int) -> bool:
        """False when the stored version is no longer the expected one (NFR-11)."""
        ...

    def rename(self, customer_id: CustomerId, name: str) -> None:
        """Only for a change the customer confirmed."""
        ...
