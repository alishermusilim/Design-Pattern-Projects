"""Tests for Pattern: Builder."""
from types import SimpleNamespace

import pytest

from restaurant.domain import OrderValidationError
from restaurant.patterns.builder import OrderBuilder


def make_item(item_id=1, name="Beef Burger", price=1450, kind="main"):
    return SimpleNamespace(
        id=item_id, name=name, price_cents=price, category=SimpleNamespace(prep_kind=kind)
    )


def test_builder_assembles_a_complete_draft():
    draft = (
        OrderBuilder()
        .for_table(3)
        .add_item(make_item(), quantity=2, option_keys=["extra_cheese"])
        .add_item(make_item(2, "Lemonade", 350, "drink"))
        .with_notes("  no rush  ")
        .build()
    )
    assert draft.table_id == 3
    assert draft.notes == "no rush"
    assert [line.name for line in draft.lines] == ["Beef Burger", "Lemonade"]
    # (1450 + 150) * 2 + 350
    assert draft.total_cents == 3550


def test_builder_prices_each_line_with_its_options():
    draft = OrderBuilder().add_item(make_item(), 1, ["extra_cheese", "large_portion"]).build()
    line = draft.lines[0]
    assert line.base_price_cents == 1450
    assert line.unit_price_cents == 1450 + 150 + 300
    assert line.options == [("Extra cheese", 150), ("Large portion", 300)]
    assert line.description == "Beef Burger + Extra cheese + Large portion"


def test_builder_reset_clears_previous_state():
    builder = OrderBuilder().for_table(1).add_item(make_item()).with_notes("x")
    draft = builder.reset().build()
    assert draft.table_id is None
    assert draft.lines == []
    assert draft.notes == ""


def test_builder_rejects_unknown_option():
    with pytest.raises(OrderValidationError):
        OrderBuilder().add_item(make_item(), 1, ["sparkles"])


def test_built_draft_is_not_changed_by_later_builder_calls():
    builder = OrderBuilder().add_item(make_item())
    draft = builder.build()
    builder.add_item(make_item(2, "Lemonade", 350, "drink"))
    assert len(draft.lines) == 1