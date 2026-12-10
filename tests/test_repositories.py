"""Tests for Pattern: Repository (data access layer, full CRUD on MenuItem and Order)."""
from restaurant.domain import OrderDraft, OrderLine
from restaurant.models import MenuItem


def test_menu_item_crud(services):
    repo = services.menu_repo
    category = services.category_repo.get_by_name("Mains")

    created = repo.add(MenuItem(name="Steak", description="", price_cents=2500, category_id=category.id))
    assert created.id is not None
    assert repo.get(created.id).name == "Steak"

    created.price_cents = 2700
    repo.update(created)
    assert repo.get(created.id).price_cents == 2700

    repo.delete(created)
    assert repo.get(created.id) is None


def test_list_available_skips_unavailable_items(services, dish):
    pizza = dish("Margherita Pizza")
    pizza.is_available = False
    services.menu_repo.update(pizza)
    names = [i.name for i in services.menu_repo.list_available()]
    assert "Margherita Pizza" not in names
    assert "Beef Burger" in names


def draft_for(item):
    line = OrderLine(
        menu_item_id=item.id, name=item.name, kind="main", quantity=2,
        base_price_cents=item.price_cents, unit_price_cents=item.price_cents + 150,
        description=item.name, options=[("Extra cheese", 150)], option_keys=["extra_cheese"],
    )
    return OrderDraft(table_id=1, lines=[line], notes="hello")


def test_order_crud(services, dish):
    repo = services.order_repo
    burger = dish("Beef Burger")

    order = repo.create_from_draft(draft_for(burger))
    loaded = repo.get(order.id)
    assert loaded.table.number == 1
    assert loaded.items[0].quantity == 2
    assert loaded.items[0].option_labels == ["Extra cheese"]
    assert loaded.total_cents == (burger.price_cents + 150) * 2

    repo.update_notes(loaded, "changed")
    assert repo.get(order.id).notes == "changed"

    repo.set_status(loaded, "PREPARING")
    assert repo.get(order.id).status == "PREPARING"

    assert [o.id for o in repo.list_recent()] == [order.id]

    repo.delete(loaded)
    assert repo.get(order.id) is None


def test_deleting_an_order_removes_its_items_and_options(services, dish):
    order = services.order_service.place_order(
        1, [{"menu_item_id": dish("Beef Burger").id, "quantity": 1, "option_keys": ["extra_cheese"]}]
    )
    services.order_service.delete_order(order.id)
    assert services.ticket_repo.list_all() == []
    assert services.event_repo.list_for_order(order.id) == []


def test_is_ordered_detects_dishes_used_in_orders(services, dish):
    burger = dish("Beef Burger")
    assert services.menu_repo.is_ordered(burger.id) is False
    services.order_repo.create_from_draft(draft_for(burger))
    assert services.menu_repo.is_ordered(burger.id) is True


def test_table_lookup_by_number(services):
    assert services.table_repo.get_by_number(4).seats == 4
    assert services.table_repo.get_by_number(99) is None


def test_active_tickets_exclude_finished_orders(services, dish):
    first = services.order_service.place_order(1, [{"menu_item_id": dish("Lemonade").id, "quantity": 1}])
    second = services.order_service.place_order(2, [{"menu_item_id": dish("Lemonade").id, "quantity": 1}])
    services.order_service.change_status(first.id, "CANCELLED")
    active = services.ticket_repo.list_active()
    assert [t.order_id for t in active] == [second.id]