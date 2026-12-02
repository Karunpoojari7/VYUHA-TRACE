"""Role-based and resource-level authorization definitions."""

from enum import StrEnum


class RoleName(StrEnum):
    PUBLIC_USER = "PUBLIC_USER"
    INVESTIGATOR = "INVESTIGATOR"
    ADMIN = "ADMIN"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DISABLED = "disabled"
