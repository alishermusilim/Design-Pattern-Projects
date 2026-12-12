# О паттерне: все блюда готовятся по одному порядку (заголовок, сборка, готовка, подача),
# но напитки, закуски и горячее делают шаги по-разному. Базовый класс задаёт порядок,
# а подклассы заполняют сами шаги. Новая станция (десерты) = ещё один подкласс.

from __future__ import annotations
from abc import ABC, abstractmethod

class PreparationTemplate(ABC):
    station: str = "Kitchen"

    def prepare(self, item) -> list[str]:
        """The template method. `item` needs: name, quantity, option_labels."""
        steps = [f"[{self.station}] {item.quantity} x {item.name}"]
        if item.option_labels:
            steps.append("Customizations: " + ", ".join(item.option_labels))
        steps += self.gather_ingredients(item)
        steps += self.cook(item)
        steps += self.garnish(item)
        steps.append(self.plate(item))
        return steps

    @abstractmethod
    def gather_ingredients(self, item) -> list[str]: ...

    @abstractmethod
    def cook(self, item) -> list[str]: ...

    def garnish(self, item) -> list[str]:
        return []

    def plate(self, item) -> str:
        return "Plate and pass to the waiter"

class DrinkPreparation(PreparationTemplate):
    station = "Bar"

    def gather_ingredients(self, item) -> list[str]:
        return ["Chill a glass"]

    def cook(self, item) -> list[str]:
        return ["Pour or mix the drink"]

    def plate(self, item) -> str:
        return "Put on a tray"

class StarterPreparation(PreparationTemplate):
    station = "Cold kitchen"

    def gather_ingredients(self, item) -> list[str]:
        return ["Wash and cut the ingredients"]

    def cook(self, item) -> list[str]:
        return ["Assemble or warm the starter"]

    def garnish(self, item) -> list[str]:
        return ["Add herbs"]

class MainPreparation(PreparationTemplate):
    station = "Hot kitchen"

    def gather_ingredients(self, item) -> list[str]:
        return ["Take protein and sides from the fridge", "Season"]

    def cook(self, item) -> list[str]:
        return ["Cook on the grill or in the oven"]

    def garnish(self, item) -> list[str]:
        return ["Add sauce and sides"]

    def plate(self, item) -> str:
        return "Plate on a warm dish"

PREPARATIONS: dict[str, PreparationTemplate] = {
    "drink": DrinkPreparation(),
    "starter": StarterPreparation(),
    "main": MainPreparation(),
}

def get_preparation(kind: str) -> PreparationTemplate:
    return PREPARATIONS.get(kind, PREPARATIONS["main"])
