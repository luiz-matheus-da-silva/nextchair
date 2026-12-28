"""Identifiers, so that one kind cannot be passed where another is expected."""

from typing import NewType
from uuid import UUID

UserId = NewType("UserId", UUID)
# Wikidata identifiers, such as "Q47703".
TitleId = NewType("TitleId", str)
PersonId = NewType("PersonId", str)
