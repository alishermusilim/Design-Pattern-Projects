"""Tests for Pattern: Decorator."""
import pytest

from restaurant.domain import OrderValidationError
from restaurant.patterns.decorator import (
    ExtraCheese,
    ExtraShot,
    GlutenFree,
    LargePortion,
    MenuDish,
    decorate,
    options_for_kind,
)


def test_plain_dish_has_base_price_and_no_options():
    dish = MenuDish("Margherita Pizza", 1200, "main")
    assert dish.price_cents() == 1200
    assert dish.description() == "Margherita Pizza"
    assert dish.options() == []


def test_single_decorator_adds_price_and_text():
    dish = ExtraCheese(MenuDish("Margherita Pizza", 1200, "main"))
    assert dish.price_cents() == 1350
    assert dish.description() == "Margherita Pizza + Extra cheese"
    assert dish.options() == [("Extra cheese", 150)]


def test_decorators_stack_in_order():
    dish = LargePortion(GlutenFree(ExtraCheese(MenuDish("Pizza", 1000, "main"))))
    assert dish.price_cents() == 1000 + 150 + 200 + 300
    assert dish.description() == "Pizza + Extra cheese + Gluten-free + Large portion"
    assert [label for label, _ in dish.options()] == ["Extra cheese", "Gluten-free", "Large portion"]


def test_decorator_keeps_the_kind_of_the_wrapped_dish():
    assert ExtraShot(MenuDish("Cappuccino", 400, "drink")).kind == "drink"


def test_decorate_helper_ignores_duplicates():
    dish = decorate(MenuDish("Pizza", 1000, "main"), ["extra_cheese", "extra_cheese"])
    assert dish.price_cents() == 1150


def test_decorate_helper_rejects_unknown_key():
    with pytest.raises(OrderValidationError):
        decorate(MenuDish("Pizza", 1000, "main"), ["bogus"])


def test_options_are_filtered_by_dish_kind():
    drink_keys = {cls.key for cls in options_for_kind("drink")}
    main_keys = {cls.key for cls in options_for_kind("main")}
    assert "extra_shot" in drink_keys and "extra_shot" not in main_keys
    assert "extra_cheese" in main_keys and "extra_cheese" not in drink_keys