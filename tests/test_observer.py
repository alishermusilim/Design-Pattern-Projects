"""Tests for Pattern: Observer."""
from restaurant.domain import OrderStatus
from restaurant.patterns.observer import OrderEvent, OrderEventPublisher, OrderObserver


class Spy(OrderObserver):
    def __init__(self):
        self.events = []

    def update(self, event):
        self.events.append(event)


def test_publisher_notifies_every_subscriber():
    publisher = OrderEventPublisher()
    a, b = Spy(), Spy()
    publisher.subscribe(a)
    publisher.subscribe(b)
    event = OrderEvent("placed", 1, "PLACED")
    publisher.notify(event)
    assert a.events == [event] and b.events == [event]


def test_unsubscribed_observer_is_not_notified():
    publisher = OrderEventPublisher()
    spy = Spy()
    publisher.subscribe(spy)
    publisher.unsubscribe(spy)
    publisher.notify(OrderEvent("placed", 1, "PLACED"))
    assert spy.events == []


def test_subscribing_twice_does_not_duplicate_notifications():
    publisher = OrderEventPublisher()
    spy = Spy()
    publisher.subscribe(spy)
    publisher.subscribe(spy)
    publisher.notify(OrderEvent("placed", 1, "PLACED"))
    assert len(spy.events) == 1


def test_placing_an_order_creates_a_kitchen_ticket_and_history(services, dish):
    order = services.order_service.place_order(
        1, [{"menu_item_id": dish("Beef Burger").id, "quantity": 1, "option_keys": ["no_onions"]}], "allergy"
    )
    tickets = services.ticket_repo.list_all()
    assert len(tickets) == 1
    assert f"ORDER #{order.id}" in tickets[0].content
    assert "Hot kitchen" in tickets[0].content  # produced through the Template Method
    assert "No onions" in tickets[0].content
    assert "Notes: allergy" in tickets[0].content
    assert [e.status for e in services.event_repo.list_for_order(order.id)] == [OrderStatus.PLACED]


def test_status_change_is_recorded_but_does_not_create_another_ticket(services, dish):
    order = services.order_service.place_order(
        1, [{"menu_item_id": dish("Lemonade").id, "quantity": 1}]
    )
    services.order_service.change_status(order.id, OrderStatus.PREPARING)
    assert len(services.ticket_repo.list_all()) == 1
    statuses = [e.status for e in services.event_repo.list_for_order(order.id)]
    assert statuses == [OrderStatus.PLACED, OrderStatus.PREPARING]