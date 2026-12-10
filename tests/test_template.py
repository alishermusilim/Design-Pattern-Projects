"""Tests for Pattern: Template Method."""
from types import SimpleNamespace

from restaurant.patterns.template import (
    DrinkPreparation,
    MainPreparation,
    PreparationTemplate,
    StarterPreparation,
    get_preparation,
)


def item(name="Beef Burger", quantity=2, labels=()):
    return SimpleNamespace(name=name, quantity=quantity, option_labels=list(labels))


def test_every_workflow_starts_with_header_and_ends_with_plating():
    for prep in (DrinkPreparation(), StarterPreparation(), MainPreparation()):
        steps = prep.prepare(item())
        assert steps[0].startswith(f"[{prep.station}] 2 x Beef Burger")
        assert steps[-1] == prep.plate(item())


def test_subclasses_provide_different_steps():
    drink = DrinkPreparation().prepare(item("Lemonade"))
    main = MainPreparation().prepare(item("Beef Burger"))
    assert "Chill a glass" in drink
    assert "Cook on the grill or in the oven" in main
    assert drink != main


def test_garnish_hook_is_optional():
    assert DrinkPreparation().garnish(item()) == []  # default hook does nothing
    assert StarterPreparation().garnish(item()) == ["Add herbs"]  # overridden


def test_customizations_are_listed_right_after_the_header():
    steps = MainPreparation().prepare(item(labels=["Extra cheese", "No onions"]))
    assert steps[1] == "Customizations: Extra cheese, No onions"


def test_steps_follow_the_fixed_order_of_the_template():
    class Tracing(PreparationTemplate):
        def gather_ingredients(self, item):
            return ["gather"]

        def cook(self, item):
            return ["cook"]

        def garnish(self, item):
            return ["garnish"]

    steps = Tracing().prepare(item())
    assert steps[1:] == ["gather", "cook", "garnish", "Plate and pass to the waiter"]


def test_factory_returns_the_right_workflow_and_falls_back_to_main():
    assert isinstance(get_preparation("drink"), DrinkPreparation)
    assert isinstance(get_preparation("starter"), StarterPreparation)
    assert isinstance(get_preparation("unknown"), MainPreparation)