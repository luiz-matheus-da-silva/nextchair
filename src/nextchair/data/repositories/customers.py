"""PostgreSQL adapter for customers and profiles."""

from sqlalchemy import Connection, select, update
from sqlalchemy.dialects.postgresql import insert

from nextchair.data.tables import customer, customer_profile
from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.value_objects.ids import CustomerId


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
            customer_id=profile.customer_id,
            usual_service_id=profile.usual_service_id,
            preferred_professional_id=profile.preferred_professional_id,
            preferred_days=sorted(int(day) for day in profile.preferred_days),
            preferred_time=profile.preferred_time.value if profile.preferred_time else None,
            notes=profile.notes,
            version=profile.version,
            updated_at=profile.updated_at,
        )
        self._connection.execute(statement.on_conflict_do_nothing())
