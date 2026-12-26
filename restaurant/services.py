# Services: business logic (restaurant operating rules). Services make use of repositories and patterns; there is neither SQL nor Flask here.

from __future__ import annotations

from .domain import OrderStatus, OrderValidationError, RestaurantError
from .models import MenuItem, Order
from .patterns.builder import OrderBuilder
from .patterns.observer import OrderEvent


class OrderService:
    def __init__(self, order_repo, menu_repo, publisher, validation_chain):
        self._orders = order_repo
        self._menu = menu_repo
        self._publisher = publisher
        self._chain = validation_chain

    def place_order(self, table_id, lines: list[dict], notes: str = "") -> Order:
        """`lines`: [{"menu_item_id": int, "quantity": int, "option_keys": [str]}]"""
        builder = OrderBuilder().for_table(table_id).with_notes(notes)  # Pattern: Builder
        for line in lines:
            item = self._menu.get(line["menu_item_id"])
            if item is None:
                raise OrderValidationError("One of the chosen dishes does not exist.")
            builder.add_item(item, line.get("quantity", 1), line.get("option_keys", ()))
        draft = builder.build()
        self._chain.handle(draft)
        order = self._orders.create_from_draft(draft)
        self._publisher.notify(OrderEvent("placed", order.id, order.status))
        return order

    def get_order(self, order_id: int) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise RestaurantError("Order not found.")
        return order

    def list_orders(self) -> list[Order]:
        return self._orders.list_recent()

    def change_status(self, order_id: int, new_status: str) -> Order:
        order = self.get_order(order_id)
        if not OrderStatus.can_move(order.status, new_status):
            raise OrderValidationError(
                f"An order that is {order.status} cannot become {new_status}."
            )
        self._orders.set_status(order, new_status)
        self._publisher.notify(OrderEvent("status_changed", order.id, new_status))
        return order

    def update_notes(self, order_id: int, notes: str) -> Order:
        return self._orders.update_notes(self.get_order(order_id), (notes or "").strip())

    def delete_order(self, order_id: int) -> None:
        self._orders.delete(self.get_order(order_id))


class MenuService:
    def __init__(self, menu_repo, category_repo):
        self._menu = menu_repo
        self._categories = category_repo

    def list_items(self) -> list[MenuItem]:
        return self._menu.list_all()

    def list_categories(self):
        return self._categories.list_all()

    def get_item(self, item_id: int) -> MenuItem:
        item = self._menu.get(item_id)
        if item is None:
            raise RestaurantError("Menu item not found.")
        return item

    def _validate(self, name: str, price_cents: int, category_id: int) -> str:
        name = (name or "").strip()
        if not name:
            raise RestaurantError("The dish needs a name.")
        if price_cents < 0:
            raise RestaurantError("Price cannot be negative.")
        if self._categories.get(category_id) is None:
            raise RestaurantError("Please choose a valid category.")
        return name

    def create_item(
        self,
        name,
        description,
        price_cents,
        category_id,
        is_available=True,
        image_filename: str | None = None,
    ) -> MenuItem:
        name = self._validate(name, price_cents, category_id)
        return self._menu.add(
            MenuItem(
                name=name,
                description=(description or "").strip(),
                price_cents=price_cents,
                category_id=category_id,
                is_available=is_available,
                image_filename=image_filename,
            )
        )

    def update_item(
        self,
        item_id,
        name,
        description,
        price_cents,
        category_id,
        is_available,
        image_filename: str | None = None,
    ) -> MenuItem:
        item = self.get_item(item_id)
        item.name = self._validate(name, price_cents, category_id)
        item.description = (description or "").strip()
        item.price_cents = price_cents
        item.category_id = category_id
        item.is_available = is_available
        if image_filename is not None:
            item.image_filename = image_filename
        return self._menu.update(item)

    def delete_item(self, item_id: int) -> None:
        item = self.get_item(item_id)
        if self._menu.is_ordered(item_id):
            raise RestaurantError(
                "This dish appears in past orders. Mark it as unavailable instead of deleting it."
            )
        self._menu.delete(item)
