# О паттерне: у блюда может быть любой набор добавок (сыр, большая порция и т.д.).
# Вместо класса на каждую комбинацию, каждая добавка "оборачивает" блюдо
# и добавляет к описанию и цене своё. Обёртки можно складывать друг в друга.

from __future__ import annotations
from abc import ABC, abstractmethod
from ..domain import OrderValidationError

class Dish(ABC):
    @property
    @abstractmethod
    def kind(self) -> str:
        """Preparation kind of the dish: starter, main or drink."""

    @abstractmethod
    def description(self) -> str: ...

    @abstractmethod
    def price_cents(self) -> int: ...

    @abstractmethod
    def options(self) -> list[tuple[str, int]]:
        """(label, extra price in cents) for every add-on applied so far."""

class MenuDish(Dish):
    def __init__(self, name: str, price_cents: int, kind: str):
        self._name = name
        self._price_cents = price_cents
        self._kind = kind

    @property
    def kind(self) -> str:
        return self._kind

    def description(self) -> str:
        return self._name

    def price_cents(self) -> int:
        return self._price_cents

    def options(self) -> list[tuple[str, int]]:
        return []

class DishDecorator(Dish):
    key: str = ""
    label: str = ""
    extra_cents: int = 0
    allowed_kinds: frozenset[str] = frozenset()

    def __init__(self, wrapped: Dish):
        self._wrapped = wrapped

    @property
    def kind(self) -> str:
        return self._wrapped.kind

    def description(self) -> str:
        return f"{self._wrapped.description()} + {self.label}"

    def price_cents(self) -> int:
        return self._wrapped.price_cents() + self.extra_cents

    def options(self) -> list[tuple[str, int]]:
        return self._wrapped.options() + [(self.label, self.extra_cents)]


_FOOD = frozenset({"starter", "main"})
_DRINK = frozenset({"drink"})

class ExtraCheese(DishDecorator):
    key, label, extra_cents, allowed_kinds = "extra_cheese", "Extra cheese", 150, _FOOD


class ExtraSauce(DishDecorator):
    key, label, extra_cents, allowed_kinds = "extra_sauce", "Extra sauce", 75, _FOOD


class GlutenFree(DishDecorator):
    key, label, extra_cents, allowed_kinds = "gluten_free", "Gluten-free", 200, _FOOD


class NoOnions(DishDecorator):
    key, label, extra_cents, allowed_kinds = "no_onions", "No onions", 0, _FOOD


class LargePortion(DishDecorator):
    key, label, extra_cents, allowed_kinds = "large_portion", "Large portion", 300, _FOOD


class ExtraShot(DishDecorator):
    key, label, extra_cents, allowed_kinds = "extra_shot", "Extra shot", 100, _DRINK


class OatMilk(DishDecorator):
    key, label, extra_cents, allowed_kinds = "oat_milk", "Oat milk", 80, _DRINK


class ExtraIce(DishDecorator):
    key, label, extra_cents, allowed_kinds = "extra_ice", "Extra ice", 0, _DRINK


OPTION_DECORATORS: dict[str, type[DishDecorator]] = {
    cls.key: cls
    for cls in (
        ExtraCheese,
        ExtraSauce,
        GlutenFree,
        NoOnions,
        LargePortion,
        ExtraShot,
        OatMilk,
        ExtraIce,
    )
}

def options_for_kind(kind: str) -> list[type[DishDecorator]]:
    return [cls for cls in OPTION_DECORATORS.values() if kind in cls.allowed_kinds]


def decorate(dish: Dish, option_keys) -> Dish:
    """Wrap `dish` once for every (unique) option key, in the order given."""
    for key in dict.fromkeys(option_keys):
        try:
            decorator_cls = OPTION_DECORATORS[key]
        except KeyError:
            raise OrderValidationError(f"Unknown option '{key}'.") from None
        dish = decorator_cls(dish)
    return dish
