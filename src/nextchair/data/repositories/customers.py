"""PostgreSQL adapter for customers and profiles."""

from typing import Any

from sqlalchemy import Connection, delete, select, update
from sqlalchemy.dialects.postgresql import insert

from nextchair.data.tables import customer, customer_avoided_professional, customer_profile
from nextchair.domain.entities.customer import Customer, CustomerProfile, TimeOfDay
from nextchair.domain.value_objects.ids import CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.schedule import Weekday


class SqlCustomerRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def get(self, customer_id: CustomerId) -> Customer | None:
        row = self._connection.execute(select(customer).where(customer.c.id == customer_id)).first()
        if row is None:
            return None
        return Customer(id=CustomerId(row.id), name=row.name, created_at=row.created_at)

    def add_if_missing(self, new: Customer) -> None:
        statement = insert(customer).values(id=new.id, name=new.name, created_at=new.created_at)
        self._connection.execute(statement.on_conflict_do_nothing())

    def set_name_if_missing(self, customer_id: CustomerId, name: str) -> None:
        self._connection.execute(
            update(customer)
            .where(customer.c.id == customer_id, customer.c.name.is_(None))
            .values(name=name)
        )

    def add_profile_if_missing(self, profile: CustomerProfile) -> None:
        statement = insert(customer_profile).values(
            customer_id=profile.customer_id, version=profile.version, **self._values(profile)
        )
        created = self._connection.execute(
            statement.on_conflict_do_nothing().returning(customer_profile.c.customer_id)
        ).first()
        if created:
            self._save_avoided(profile)

    def get_profile(self, customer_id: CustomerId) -> CustomerProfile | None:
        row = self._connection.execute(
            select(customer_profile).where(customer_profile.c.customer_id == customer_id)
        ).first()
        if row is None:
            return None
        avoided = self._connection.execute(
            select(customer_avoided_professional.c.professional_id).where(
                customer_avoided_professional.c.customer_id == customer_id
            )
        ).scalars()
        return CustomerProfile(
            customer_id=customer_id,
            updated_at=row.updated_at,
            usual_service_id=ServiceId(row.usual_service_id) if row.usual_service_id else None,
            preferred_professional_id=(
                ProfessionalId(row.preferred_professional_id)
                if row.preferred_professional_id
                else None
            ),
            avoided_professional_ids=frozenset(ProfessionalId(i) for i in avoided),
            preferred_days=frozenset(Weekday(day) for day in row.preferred_days),
            preferred_time=TimeOfDay(row.preferred_time) if row.preferred_time else None,
            notes=row.notes,
            version=row.version,
        )

    def update_profile(self, profile: CustomerProfile, expected_version: int) -> bool:
        statement = (
            update(customer_profile)
            .where(
                customer_profile.c.customer_id == profile.customer_id,
                customer_profile.c.version == expected_version,
            )
            .values(version=profile.version, **self._values(profile))
        )
        if self._connection.execute(statement).rowcount != 1:
            return False
        self._save_avoided(profile)
        return True

    def rename(self, customer_id: CustomerId, name: str) -> None:
        self._connection.execute(
            update(customer).where(customer.c.id == customer_id).values(name=name)
        )

    def _values(self, profile: CustomerProfile) -> dict[str, Any]:
        return {
            "usual_service_id": profile.usual_service_id,
            "preferred_professional_id": profile.preferred_professional_id,
            "preferred_days": sorted(int(day) for day in profile.preferred_days),
            "preferred_time": profile.preferred_time.value if profile.preferred_time else None,
            "notes": profile.notes,
            "updated_at": profile.updated_at,
        }

    def _save_avoided(self, profile: CustomerProfile) -> None:
        table = customer_avoided_professional
        self._connection.execute(delete(table).where(table.c.customer_id == profile.customer_id))
        if profile.avoided_professional_ids:
            self._connection.execute(
                insert(table),
                [
                    {"customer_id": profile.customer_id, "professional_id": professional}
                    for professional in profile.avoided_professional_ids
                ],
            )
