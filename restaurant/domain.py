# О файле: простые объекты предметной области (статусы, ошибки, черновик заказа).
# Здесь нет ни базы данных, ни Flask: только правила и данные.

from __future__ import annotations
from dataclasses import dataclass, field

# Общая ошибка, текст которой показываем пользователю.
class RestaurantError(Exception):
    """Base class for errors that should be shown to the user."""

# Ошибка проверки заказа (например, неверный стол или статус).
class OrderValidationError(RestaurantError):
    """Raised when an order (or a part of it) is not acceptable."""

# Возможные статусы заказа и правила переходов между ними.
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

# Одна позиция черновика: блюдо, количество и цена уже с добавками.
@dataclass
class OrderLine:
    """One dish in an order draft, already priced with its customizations."""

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

# Черновик заказа: собран, но ещё не проверен и не сохранён в БД.
@dataclass
class OrderDraft:
    """An order that has been assembled but not yet validated or saved."""

    table_id: int | None
    lines: list[OrderLine]
    notes: str = ""

    @property
    def total_cents(self) -> int:
        return sum(line.line_total_cents for line in self.lines)
