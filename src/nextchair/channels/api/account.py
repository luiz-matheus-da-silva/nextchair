"""Which account this browser uses. An identifier, not a login (FR-56)."""

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, HTTPException, Response

from nextchair.domain.value_objects.ids import CustomerId

COOKIE = "nextchair_account"
ONE_MONTH = 30 * 24 * 3600


def remember(response: Response, customer_id: CustomerId) -> None:
    # Scripts cannot read it, and other sites cannot send it. There is no password: whoever
    # knows the ID can use the account, which is why IDs are random and never listed.
    response.set_cookie(
        COOKIE, str(customer_id), max_age=ONE_MONTH, httponly=True, samesite="strict"
    )


def current_customer(
    account: Annotated[str | None, Cookie(alias=COOKIE)] = None,
) -> CustomerId:
    try:
        return CustomerId(UUID(account or ""))
    except ValueError:
        raise HTTPException(401, "Choose or create an account first.") from None
