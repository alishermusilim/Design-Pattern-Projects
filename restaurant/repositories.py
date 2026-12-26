# Repositories: data access layer. All database queries reside here; the rest of the code interacts with the database only through these classes.

from __future__ import annotations
from typing import Generic, TypeVar
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .domain import OrderDraft, OrderStatus
from .models import (
    Category,
    KitchenTicket,
    MenuItem,
    Order,
    OrderItem,
    OrderItemOption,
    OrderStatusEvent,
    RestaurantTable,
)

T = TypeVar("T")

# Pattern: Repository (generic base with CRUD)
class BaseRepository(Generic[T]):
    model: type[T]

    def __init__(self, session: Session):
        self._session = session

    def get(self, entity_id: int) -> T | None:
        return self._session.get(self.model, entity_id)

    def list_all(self) -> list[T]:
        return list(self._session.scalars(select(self.model).order_by(self.model.id)))

    def add(self, entity: T) -> T:
        self._session.add(entity)
        self._session.commit()
        return entity

    def update(self, entity: T) -> T:
        self._session.commit()
        return entity

    def delete(self, entity: T) -> None:
        self._session.delete(entity)
        self._session.commit()

# Pattern: Repository (Category)
class CategoryRepository(BaseRepository[Category]):
    model = Category

    def get_by_name(self, name: str) -> Category | None:
        return self._session.scalars(select(Category).where(Category.name == name)).first()

# Repository (MenuItem) - one of the two fully-CRUD entities
class MenuItemRepository(BaseRepository[MenuItem]):
    model = MenuItem

    def list_available(self) -> list[MenuItem]:
        stmt = select(MenuItem).where(MenuItem.is_available.is_(True)).order_by(MenuItem.id)
        return list(self._session.scalars(stmt))

    def is_ordered(self, menu_item_id: int) -> bool:
        stmt = select(func.count(OrderItem.id)).where(OrderItem.menu_item_id == menu_item_id)
        return self._session.scalar(stmt) > 0

# Repositor for Tables
class TableRepository(BaseRepository[RestaurantTable]):
    model = RestaurantTable

    def get_by_number(self, number: int) -> RestaurantTable | None:
        stmt = select(RestaurantTable).where(RestaurantTable.number == number)
        return self._session.scalars(stmt).first()
        
# Repository for Orders, involving CRUD
class OrderRepository(BaseRepository[Order]):
    model = Order

    def create_from_draft(self, draft: OrderDraft) -> Order:
        order = Order(table_id=draft.table_id, notes=draft.notes, status=OrderStatus.PLACED)
        for line in draft.lines:
            order_item = OrderItem(
                menu_item_id=line.menu_item_id,
                quantity=line.quantity,
                unit_price_cents=line.base_price_cents,
            )
            order_item.options = [
                OrderItemOption(label=label, extra_cents=extra) for label, extra in line.options
            ]
            order.items.append(order_item)
        return self.add(order)

    def list_recent(self, limit: int = 50) -> list[Order]:
        stmt = select(Order).order_by(Order.id.desc()).limit(limit)
        return list(self._session.scalars(stmt))

    def set_status(self, order: Order, status: str) -> Order:
        order.status = status
        return self.update(order)

    def update_notes(self, order: Order, notes: str) -> Order:
        order.notes = notes
        return self.update(order)

# Repository for Kitchen Tickets
class KitchenTicketRepository(BaseRepository[KitchenTicket]):
    model = KitchenTicket

    def create(self, order_id: int, content: str) -> KitchenTicket:
        return self.add(KitchenTicket(order_id=order_id, content=content))

    def list_active(self) -> list[KitchenTicket]:
        stmt = (
            select(KitchenTicket)
            .join(Order, KitchenTicket.order_id == Order.id)
            .where(Order.status.in_([OrderStatus.PLACED, OrderStatus.PREPARING]))
            .order_by(KitchenTicket.id)
        )
        return list(self._session.scalars(stmt))

# Repository for history of order statuses
class StatusEventRepository(BaseRepository[OrderStatusEvent]):
    model = OrderStatusEvent

    def record(self, order_id: int, status: str) -> OrderStatusEvent:
        return self.add(OrderStatusEvent(order_id=order_id, status=status))

    def list_for_order(self, order_id: int) -> list[OrderStatusEvent]:
        stmt = (
            select(OrderStatusEvent)
            .where(OrderStatusEvent.order_id == order_id)
            .order_by(OrderStatusEvent.id)
        )
        return list(self._session.scalars(stmt))
