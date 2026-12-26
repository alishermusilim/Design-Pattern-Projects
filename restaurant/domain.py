# Domain: simple domain objects (statuses, errors, order draft).
# There is no database or Flask here: only rules and data.

from __future__ import annotations
from dataclasses import dataclass, field

# If there happens to be an error
class RestaurantError(Exception):

# Order Error
class OrderValidationError(RestaurantError):

# Possible order statuses
class OrderStatus:
    PLACED = "PLACED"
    PREPARING = "PREPARING"
    READY = "READY"
    SERVED = "SERVED"
    CANCELLED = "CANCELLED"

    ALL = (PLACED, PREPARING, READY, SERVED, CANCELLED)

    TRANSITIONS = {
        PLACED: {PREPARING, CANCELLED},
        PREPARING: {READY, CANCELLED},
        READY: {SERVED},
        SERVED: set(),
        CANCELLED: set(),
    }

    @classmethod
    def can_move(cls, current: str, new: str) -> bool:
        return new in cls.TRANSITIONS.get(current, set())

    @classmethod
    def next_options(cls, current: str) -> list[str]:
        return [s for s in cls.ALL if s in cls.TRANSITIONS.get(current, set())]

# Default Order Draft
@dataclass
class OrderLine:
    
    menu_item_id: int
    name: str
    kind: str
    quantity: int
    base_price_cents: int
    unit_price_cents: int
    description: str
    options: list[tuple[str, int]] = field(default_factory=list)
    option_keys: list[str] = field(default_factory=list)

    @property
    def line_total_cents(self) -> int:
        return self.unit_price_cents * self.quantity

# Order Draft, not yet saved in DB
@dataclass
class OrderDraft:
    """An order that has been assembled but not yet validated or saved."""

    table_id: int | None
    lines: list[OrderLine]
    notes: str = ""

    @property
    def total_cents(self) -> int:
        return sum(line.line_total_cents for line in self.lines)
