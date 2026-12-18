# О файле: описание таблиц базы данных в виде Python-классов (SQLAlchemy ORM).
# Один класс = одна таблица, один объект = одна строка таблицы.

from __future__ import annotations
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .domain import OrderStatus

# текущее время в UTC (используется как значение по умолчанию для created_at)
def _now() -> datetime:
    return datetime.now(timezone.utc)

# общий родитель всех моделей; по нему SQLAlchemy находит все таблицы
class Base(DeclarativeBase):
    pass

# Категория меню (Закуски, Основные, Напитки).
class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    prep_kind: Mapped[str] = mapped_column(String(20))

    items: Mapped[list[MenuItem]] = relationship(back_populates="category", order_by="MenuItem.id")

# Блюдо в меню; одна строка = одно блюдо.
class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    price_cents: Mapped[int] = mapped_column(Integer)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    image_filename: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))

    category: Mapped[Category] = relationship(back_populates="items")

# Стол в зале; одна строка = один стол.
class RestaurantTable(Base):
    __tablename__ = "restaurant_tables"

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(Integer, unique=True)
    seats: Mapped[int] = mapped_column(Integer)

# Заказ; одна строка = один заказ за столом.
class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("restaurant_tables.id"))
    status: Mapped[str] = mapped_column(String(20), default=OrderStatus.PLACED)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    table: Mapped[RestaurantTable] = relationship()
    items: Mapped[list[OrderItem]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id"
    )
    tickets: Mapped[list[KitchenTicket]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    events: Mapped[list[OrderStatusEvent]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderStatusEvent.id"
    )

    @property
    def total_cents(self) -> int:
        return sum(item.line_total_cents for item in self.items)

# Позиция заказа: какое блюдо и сколько штук.
class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    menu_item_id: Mapped[int] = mapped_column(ForeignKey("menu_items.id"))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price_cents: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")
    menu_item: Mapped[MenuItem] = relationship()
    options: Mapped[list[OrderItemOption]] = relationship(
        cascade="all, delete-orphan", order_by="OrderItemOption.id"
    )

    @property
    def name(self) -> str:
        return self.menu_item.name

    @property
    def kind(self) -> str:
        return self.menu_item.category.prep_kind

    @property
    def option_labels(self) -> list[str]:
        return [o.label for o in self.options]

    @property
    def unit_total_cents(self) -> int:
        return self.unit_price_cents + sum(o.extra_cents for o in self.options)

    @property
    def line_total_cents(self) -> int:
        return self.unit_total_cents * self.quantity

# Добавка к позиции (например, «без лука» или «двойной сыр»).
class OrderItemOption(Base):
    __tablename__ = "order_item_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_item_id: Mapped[int] = mapped_column(ForeignKey("order_items.id"))
    label: Mapped[str] = mapped_column(String(60))
    extra_cents: Mapped[int] = mapped_column(Integer, default=0)

# Тикет для кухни: текст, который повара видят на экране.
class KitchenTicket(Base):
    __tablename__ = "kitchen_tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    order: Mapped[Order] = relationship(back_populates="tickets")

# Запись истории: когда заказ получил какой статус.
class OrderStatusEvent(Base):
    __tablename__ = "order_status_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))
    status: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    order: Mapped[Order] = relationship(back_populates="events")
