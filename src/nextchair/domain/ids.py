"""Distinct ID types, so that mypy rejects a customer ID where a service ID is expected."""

from typing import NewType
from uuid import UUID

CustomerId = NewType("CustomerId", UUID)
ServiceId = NewType("ServiceId", UUID)
ProfessionalId = NewType("ProfessionalId", UUID)
AppointmentId = NewType("AppointmentId", UUID)
