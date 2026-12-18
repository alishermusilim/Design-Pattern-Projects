# Builder Pattern: constructs an order step-by-step (table, items, notes).
# Calls can be chained: for_table().add_item()...build().
# Pricing and add-on logic stay hidden inside, returning a clean OrderDraft.

from __future__ import annotations
from ..domain import OrderDraft, OrderLine
from .decorator import MenuDish, decorate

class OrderBuilder:
    def __init__(self):
        self.reset()

    def reset(self) -> "OrderBuilder":        # Clear all fields to start a fresh order
        self._table_id: int | None = None
        self._lines: list[OrderLine] = []
        self._notes: str = ""
        return self

    def for_table(self, table_id: int | None) -> "OrderBuilder":
        self._table_id = table_id
        return self

    def with_notes(self, notes: str) -> "OrderBuilder":
        self._notes = (notes or "").strip()
        return self

    def add_item(self, menu_item, quantity: int = 1, option_keys=()) -> "OrderBuilder":
        """`menu_item` needs: id, name, price_cents and category.prep_kind.""" 
        # Remove duplicate option keys while preserving order
        keys = list(dict.fromkeys(option_keys))
        # Wrap the base dish with decorators to compute final price and description
        dish = decorate(
            MenuDish(menu_item.name, menu_item.price_cents, menu_item.category.prep_kind), keys
        )
        self._lines.append(
            OrderLine(
                menu_item_id=menu_item.id,
                name=menu_item.name,
                kind=dish.kind,
                quantity=quantity,
                base_price_cents=menu_item.price_cents,
                unit_price_cents=dish.price_cents(),
                description=dish.description(),
                options=dish.options(),
                option_keys=keys,
            )
        )
        return self
        
# Return the immutable-like draft with a shallow copy of the lines
    def build(self) -> OrderDraft:
        return OrderDraft(table_id=self._table_id, lines=list(self._lines), notes=self._notes)
