"""Product catalogue domain entities and business rules."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from app.domain.errors import RuleViolationError


class Origin(StrEnum):
    ROD = "ROD"  # the troop's own product, can be ordered
    ZTS = "ZTS"  # Scout Association product, only a link to the official shop


def utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass
class Category:
    id: UUID
    name: str


@dataclass
class Product:
    id: UUID
    name: str
    description: str
    category_id: UUID | None
    price_eur: Decimal
    image_url: str | None
    sizes: list[str]
    stock: int
    origin: Origin
    external_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    category_name: str | None = field(default=None, compare=False)

    def validate(self) -> None:
        if self.price_eur < 0:
            raise RuleViolationError("Cena ne sme biti negativna.", "invalid_price")
        if self.stock < 0:
            raise RuleViolationError("Zaloga ne sme biti negativna.", "invalid_stock")
        if self.origin == Origin.ZTS and not self.external_url:
            raise RuleViolationError(
                "Izdelek ZTS mora imeti povezavo na uradno trgovino ZTS (external_url).", "external_url_required"
            )
