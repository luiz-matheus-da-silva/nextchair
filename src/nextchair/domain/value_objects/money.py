"""An amount of money."""

from dataclasses import dataclass

from nextchair.domain.errors import ValidationFailed


@dataclass(frozen=True, slots=True)
class Money:
    # Integer cents, because floats cannot represent most amounts exactly.
    cents: int
    currency: str

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValidationFailed("an amount cannot be negative")
        if len(self.currency) != 3 or not (self.currency.isalpha() and self.currency.isupper()):
            raise ValidationFailed("a currency is a three-letter ISO 4217 code")
