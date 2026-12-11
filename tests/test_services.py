"""Tests for the service layer (order flow and menu management)."""
import pytest

from restaurant.domain import OrderStatus, OrderValidationError, RestaurantError


def lines(dish, name="Beef Burger", quantity=1, options=()):
    return [{"menu_item_id": dish(name).id, "quantity": quantity, "option_keys": list(options)}]


def test_place_order_saves_priced_order(services, dish):
    order = services.order_service.place_order(2, lines(dish, quantity=2, options=["extra_cheese"]))
    assert order.status == OrderStatus.PLACED
    assert order.total_cents == (1450 + 150) * 2


def test_invalid_order_is_not_saved(services, dish):
    with pytest.raises(OrderValidationError):
        services.order_service.place_order(2, lines(dish, quantity=50))
    assert services.order_repo.list_all() == []


def test_unknown_dish_is_rejected(services):
    with pytest.raises(OrderValidationError):
        services.order_service.place_order(1, [{"menu_item_id": 9999, "quantity": 1}])


def test_order_follows_the_allowed_status_flow(services, dish):
    order = services.order_service.place_order(1, lines(dish))
    for status in (OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.SERVED):
        assert services.order_service.change_status(order.id, status).status == status


def test_illegal_status_jump_is_rejected(services, dish):
    order = services.order_service.place_order(1, lines(dish))
    with pytest.raises(OrderValidationError):
        services.order_service.change_status(order.id, OrderStatus.SERVED)


def test_finished_orders_cannot_change(services, dish):
    order = services.order_service.place_order(1, lines(dish))
    services.order_service.change_status(order.id, OrderStatus.CANCELLED)
    with pytest.raises(OrderValidationError):
        services.order_service.change_status(order.id, OrderStatus.PREPARING)


def test_missing_order_raises(services):
    with pytest.raises(RestaurantError):
        services.order_service.get_order(12345)


def test_update_notes_and_delete_order(services, dish):
    order = services.order_service.place_order(1, lines(dish))
    services.order_service.update_notes(order.id, "  extra napkins ")
    assert services.order_service.get_order(order.id).notes == "extra napkins"
    services.order_service.delete_order(order.id)
    with pytest.raises(RestaurantError):
        services.order_service.get_order(order.id)


def test_menu_service_create_update_delete(services):
    menu = services.menu_service
    category_id = services.category_repo.get_by_name("Drinks").id
    item = menu.create_item("Iced Tea", "Peach", 300, category_id)
    assert item.id and item.is_available

    menu.update_item(item.id, "Iced Tea XL", "Peach", 450, category_id, False)
    updated = menu.get_item(item.id)
    assert (updated.name, updated.price_cents, updated.is_available) == ("Iced Tea XL", 450, False)

    menu.delete_item(item.id)
    with pytest.raises(RestaurantError):
        menu.get_item(item.id)


@pytest.mark.parametrize(
    "name,price,category",
    [("", 100, "Drinks"), ("Tea", -5, "Drinks"), ("Tea", 100, None)],
)
def test_menu_service_validation(services, name, price, category):
    category_id = services.category_repo.get_by_name(category).id if category else 9999
    with pytest.raises(RestaurantError):
        services.menu_service.create_item(name, "", price, category_id)


def test_dish_used_in_an_order_cannot_be_deleted(services, dish):
    services.order_service.place_order(1, lines(dish))
    with pytest.raises(RestaurantError, match="unavailable"):
        services.menu_service.delete_item(dish("Beef Burger").id)