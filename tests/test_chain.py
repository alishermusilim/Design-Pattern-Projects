"""Tests for Pattern: Chain of Responsibility."""
from types import SimpleNamespace

import pytest

from restaurant.domain import OrderDraft, OrderLine, OrderValidationError
from restaurant.patterns.chain import (
    NotEmptyHandler,
    OrderValidationHandler,
    QuantityHandler,
    build_validation_chain,
)


def line(item_id=1, name="Beef Burger", kind="main", quantity=1, option_keys=()):
    return OrderLine(
        menu_item_id=item_id,
        name=name,
        kind=kind,
        quantity=quantity,
        base_price_cents=1000,
        unit_price_cents=1000,
        description=name,
        option_keys=list(option_keys),
    )


@pytest.fixture
def chain(services):
    return build_validation_chain(services.table_repo, services.menu_repo)


def test_valid_order_passes_the_whole_chain(chain, dish):
    draft = OrderDraft(1, [line(dish("Beef Burger").id)])
    chain.handle(draft)  # no exception


def test_empty_order_is_rejected(chain):
    with pytest.raises(OrderValidationError, match="at least one dish"):
        chain.handle(OrderDraft(1, []))


@pytest.mark.parametrize("table_id", [None, 9999])
def test_unknown_table_is_rejected(chain, dish, table_id):
    with pytest.raises(OrderValidationError, match="table"):
        chain.handle(OrderDraft(table_id, [line(dish("Beef Burger").id)]))


def test_unavailable_dish_is_rejected(chain, services, dish):
    burger = dish("Beef Burger")
    burger.is_available = False
    services.menu_repo.update(burger)
    with pytest.raises(OrderValidationError, match="not available"):
        chain.handle(OrderDraft(1, [line(burger.id)]))


@pytest.mark.parametrize("quantity", [0, -1, 11])
def test_bad_quantity_is_rejected(chain, dish, quantity):
    with pytest.raises(OrderValidationError, match="Quantity"):
        chain.handle(OrderDraft(1, [line(dish("Beef Burger").id, quantity=quantity)]))


def test_option_that_does_not_fit_the_dish_is_rejected(chain, dish):
    cappuccino = dish("Cappuccino")
    bad = line(cappuccino.id, "Cappuccino", "drink", option_keys=["extra_cheese"])
    with pytest.raises(OrderValidationError, match="cannot be added"):
        chain.handle(OrderDraft(1, [bad]))


def test_chain_stops_at_the_first_failing_handler():
    calls = []

    class Recorder(OrderValidationHandler):
        def check(self, draft):
            calls.append("recorder")

    head = NotEmptyHandler()
    head.set_next(Recorder())
    with pytest.raises(OrderValidationError):
        head.handle(OrderDraft(1, []))
    assert calls == []  # the second handler never ran


def test_handlers_run_in_the_order_they_were_linked():
    order = []

    class First(OrderValidationHandler):
        def check(self, draft):
            order.append("first")

    class Second(OrderValidationHandler):
        def check(self, draft):
            order.append("second")

    first = First()
    first.set_next(Second()).set_next(QuantityHandler())
    first.handle(OrderDraft(1, [line()]))
    assert order == ["first", "second"]