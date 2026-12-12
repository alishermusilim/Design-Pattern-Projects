# О файле: слой доступа к данным. Все запросы к БД лежат здесь; остальной код работает с БД только через эти классы.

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

# T: «любая модель» (Category, Order и т. д.), нужна для обобщённого базового класса
T = TypeVar("T")

# Pattern: Repository (generic base with CRUD)
# Repository: общие операции (найти, список, добавить, изменить, удалить)
# для любой модели; конкретные репозитории наследуют их.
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
# Repository для категорий меню: получает данные таблицы categories.
class CategoryRepository(BaseRepository[Category]):
    model = Category

    def get_by_name(self, name: str) -> Category | None:
        return self._session.scalars(select(Category).where(Category.name == name)).first()

# Pattern: Repository (MenuItem) - one of the two fully-CRUD entities
# Repository для блюд: умеет всё из BaseRepository (полный CRUD).
class MenuItemRepository(BaseRepository[MenuItem]):
    model = MenuItem

    def list_available(self) -> list[MenuItem]:
        stmt = select(MenuItem).where(MenuItem.is_available.is_(True)).order_by(MenuItem.id)
        return list(self._session.scalars(stmt))

    def is_ordered(self, menu_item_id: int) -> bool:
        stmt = select(func.count(OrderItem.id)).where(OrderItem.menu_item_id == menu_item_id)
        return self._session.scalar(stmt) > 0

# Pattern: Repository (RestaurantTable)
# Repository для столов зала.
class TableRepository(BaseRepository[RestaurantTable]):
    model = RestaurantTable

    def get_by_number(self, number: int) -> RestaurantTable | None:
        stmt = select(RestaurantTable).where(RestaurantTable.number == number)
        return self._session.scalars(stmt).first()

# Pattern: Repository (Order) - the second fully-CRUD entity
# Repository для заказов: полный CRUD плюс методы для работы с заказом.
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

# Repository для тикетов кухни.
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

# Repository для истории статусов заказов.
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
