# О паттерне: перед отправкой на кухню заказ проходит несколько независимых проверок.
# Каждая проверка - отдельный обработчик, они связаны в цепочку и идут по очереди.
# Первая неудачная проверка останавливает всё; новое правило = новый обработчик.

from __future__ import annotations
from abc import ABC, abstractmethod
from ..domain import OrderDraft, OrderValidationError
from .decorator import OPTION_DECORATORS

MAX_QUANTITY_PER_LINE = 10

class OrderValidationHandler(ABC):
    def __init__(self):
        self._next: OrderValidationHandler | None = None

    def set_next(self, handler: "OrderValidationHandler") -> "OrderValidationHandler":
        self._next = handler
        return handler

    def handle(self, draft: OrderDraft) -> None:
        self.check(draft)
        if self._next is not None:
            self._next.handle(draft)

    @abstractmethod
    def check(self, draft: OrderDraft) -> None: ...

class NotEmptyHandler(OrderValidationHandler):
    def check(self, draft: OrderDraft) -> None:
        if not draft.lines:
            raise OrderValidationError("Choose at least one dish.")

class TableExistsHandler(OrderValidationHandler):
    def __init__(self, table_repository):
        super().__init__()
        self._tables = table_repository

    def check(self, draft: OrderDraft) -> None:
        if draft.table_id is None or self._tables.get(draft.table_id) is None:
            raise OrderValidationError("Please choose a valid table.")

class ItemAvailableHandler(OrderValidationHandler):
    def __init__(self, menu_repository):
        super().__init__()
        self._menu = menu_repository

    def check(self, draft: OrderDraft) -> None:
        for line in draft.lines:
            item = self._menu.get(line.menu_item_id)
            if item is None or not item.is_available:
                raise OrderValidationError(f"'{line.name}' is not available right now.")

class QuantityHandler(OrderValidationHandler):
    def check(self, draft: OrderDraft) -> None:
        for line in draft.lines:
            if not 1 <= line.quantity <= MAX_QUANTITY_PER_LINE:
                raise OrderValidationError(
                    f"Quantity for '{line.name}' must be between 1 and {MAX_QUANTITY_PER_LINE}."
                )

class OptionAllowedHandler(OrderValidationHandler):
    def check(self, draft: OrderDraft) -> None:
        for line in draft.lines:
            for key in line.option_keys:
                decorator_cls = OPTION_DECORATORS[key]
                if line.kind not in decorator_cls.allowed_kinds:
                    raise OrderValidationError(
                        f"'{decorator_cls.label}' cannot be added to '{line.name}'."
                    )

def build_validation_chain(table_repository, menu_repository) -> OrderValidationHandler:
    """Wire the handlers in the order they should run and return the first one."""
    head = NotEmptyHandler()
    head.set_next(TableExistsHandler(table_repository)).set_next(
        ItemAvailableHandler(menu_repository)
    ).set_next(QuantityHandler()).set_next(OptionAllowedHandler())
    return head
