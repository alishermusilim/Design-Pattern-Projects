# О паттерне: при новом заказе или смене статуса должно произойти несколько разных дел.
# Сервис заказов только объявляет событие, а подписчики сами на него реагируют
# (кухонный талон, история статусов). Нового подписчика добавляем без правки сервиса.

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from .template import get_preparation

@dataclass(frozen=True)
class OrderEvent:
    type: str
    order_id: int
    status: str

class OrderObserver(ABC):
    @abstractmethod
    def update(self, event: OrderEvent) -> None: ...

class OrderEventPublisher:
    def __init__(self):
        self._observers: list[OrderObserver] = []

    def subscribe(self, observer: OrderObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: OrderObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: OrderEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)

class KitchenTicketObserver(OrderObserver):
    """Creates the kitchen ticket when an order is placed, using the Template Method."""

    def __init__(self, order_repository, ticket_repository):
        self._orders = order_repository
        self._tickets = ticket_repository

    def update(self, event: OrderEvent) -> None:
        if event.type != "placed":
            return
        order = self._orders.get(event.order_id)
        lines = [f"ORDER #{order.id} - TABLE {order.table.number}", ""]
        for item in order.items:
            lines += get_preparation(item.kind).prepare(item)
            lines.append("")
        if order.notes:
            lines.append(f"Notes: {order.notes}")
        self._tickets.create(order.id, "\n".join(lines).strip())

class StatusHistoryObserver(OrderObserver):
    """Records every status the order goes through."""

    def __init__(self, status_event_repository):
        self._events = status_event_repository

    def update(self, event: OrderEvent) -> None:
        self._events.record(event.order_id, event.status)
