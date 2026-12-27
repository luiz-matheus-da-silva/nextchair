"""The database must hold these rules even if the application has a bug (constitution, rule 2)."""

from uuid import UUID, uuid4

import pytest
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import IntegrityError


def new_customer(connection: Connection) -> UUID:
    customer = uuid4()
    connection.execute(
        text("INSERT INTO customer (id, created_at) VALUES (:id, now())"), {"id": customer}
    )
    return customer


@pytest.fixture
def shop(engine: Engine) -> dict[str, UUID]:
    ids = {name: uuid4() for name in ("service", "sam", "alex")}
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO service (id, name, duration_minutes, price_cents, currency)"
                " VALUES (:service, 'Haircut', 30, 4500, 'BRL')"
            ),
            ids,
        )
        connection.execute(
            text("INSERT INTO professional (id, name) VALUES (:sam, 'Sam'), (:alex, 'Alex')"), ids
        )
        ids["ana"] = new_customer(connection)
        ids["bia"] = new_customer(connection)
    return ids


def book(
    engine: Engine,
    shop: dict[str, UUID],
    *,
    customer: str = "ana",
    professional: str = "sam",
    period: str = "[2027-01-08 12:00Z,2027-01-08 12:30Z)",
    status: str = "booked",
    cancelled_at: str | None = None,
    key: str | None = None,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO appointment (id, customer_id, professional_id, service_id, period,"
                " status, starts_at_local, timezone, idempotency_key, created_at, cancelled_at)"
                " VALUES (:id, :customer, :professional, :service, CAST(:period AS tstzrange),"
                " :status, '2027-01-08 09:00', 'America/Sao_Paulo', :key, now(), :cancelled_at)"
            ),
            {
                "id": uuid4(),
                "customer": shop[customer],
                "professional": shop[professional],
                "service": shop["service"],
                "period": period,
                "status": status,
                "key": key or str(uuid4()),
                "cancelled_at": cancelled_at,
            },
        )


def test_professional_cannot_be_double_booked(engine: Engine, shop: dict[str, UUID]) -> None:
    book(engine, shop)

    with pytest.raises(IntegrityError, match="no_professional_overlap"):
        book(engine, shop, customer="bia")


def test_customer_cannot_be_in_two_chairs(engine: Engine, shop: dict[str, UUID]) -> None:
    book(engine, shop)

    with pytest.raises(IntegrityError, match="no_customer_overlap"):
        book(engine, shop, professional="alex")


def test_adjacent_appointments_are_allowed(engine: Engine, shop: dict[str, UUID]) -> None:
    book(engine, shop)
    book(engine, shop, period="[2027-01-08 12:30Z,2027-01-08 13:00Z)")


def test_cancelled_appointment_frees_the_slot(engine: Engine, shop: dict[str, UUID]) -> None:
    book(engine, shop, status="cancelled", cancelled_at="2027-01-07 10:00Z")
    book(engine, shop)


def test_repeated_confirmation_is_rejected(engine: Engine, shop: dict[str, UUID]) -> None:
    book(engine, shop, key="same")

    with pytest.raises(IntegrityError, match="idempotency_key"):
        book(engine, shop, key="same", period="[2027-01-09 12:00Z,2027-01-09 12:30Z)")


def test_cancelled_needs_a_cancellation_time(engine: Engine, shop: dict[str, UUID]) -> None:
    with pytest.raises(IntegrityError, match="cancelled_at_matches_status"):
        book(engine, shop, status="cancelled")


@pytest.mark.parametrize(
    "period",
    ["empty", "[2027-01-08 12:00Z,)", "[2027-01-08 12:00Z,2027-01-08 12:30Z]"],
)
def test_period_must_be_a_half_open_range(
    engine: Engine, shop: dict[str, UUID], period: str
) -> None:
    with pytest.raises(IntegrityError, match="period_is_half_open"):
        book(engine, shop, period=period)
