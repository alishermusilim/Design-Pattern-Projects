# О файле: «сборочный цех». Создаёт репозитории, наблюдателей и сервисы
# и связывает их друг с другом для одной сессии БД.

"""Wires repositories, observers and services together for one database session."""
from __future__ import annotations

from types import SimpleNamespace

from .patterns.chain import build_validation_chain
from .patterns.observer import KitchenTicketObserver, OrderEventPublisher, StatusHistoryObserver
from .repositories import (
    CategoryRepository,
    KitchenTicketRepository,
    MenuItemRepository,
    OrderRepository,
    StatusEventRepository,
    TableRepository,
)
from .services import MenuService, OrderService


def build_container(session) -> SimpleNamespace:
    category_repo = CategoryRepository(session)
    menu_repo = MenuItemRepository(session)
    table_repo = TableRepository(session)
    order_repo = OrderRepository(session)
    ticket_repo = KitchenTicketRepository(session)
    event_repo = StatusEventRepository(session)

    publisher = OrderEventPublisher()
    publisher.subscribe(KitchenTicketObserver(order_repo, ticket_repo))
    publisher.subscribe(StatusHistoryObserver(event_repo))

    chain = build_validation_chain(table_repo, menu_repo)

    return SimpleNamespace(
        category_repo=category_repo,
        menu_repo=menu_repo,
        table_repo=table_repo,
        order_repo=order_repo,
        ticket_repo=ticket_repo,
        event_repo=event_repo,
        publisher=publisher,
        order_service=OrderService(order_repo, menu_repo, publisher, chain),
        menu_service=MenuService(menu_repo, category_repo),
    )
