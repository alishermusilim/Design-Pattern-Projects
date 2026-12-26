# Seed: Initial data (menu and tables) to ensure the site isn't empty upon its first launch.

"""Sample data so the website is usable on first run."""
from __future__ import annotations

from .models import Category, MenuItem, RestaurantTable

SEED_MENU = {
    ("Starters", "starter"): [
        ("Greek Salad", "Tomato, cucumber, olives and feta", 750),
        ("Garlic Bread", "Toasted ciabatta with garlic butter", 450),
        ("Tomato Soup", "Roasted tomato and basil", 600),
    ],
    ("Mains", "main"): [
        ("Margherita Pizza", "Tomato, mozzarella, basil", 1200),
        ("Beef Burger", "Beef patty, lettuce, tomato, onion", 1450),
        ("Grilled Salmon", "With lemon butter and vegetables", 1800),
        ("Mushroom Risotto", "Creamy arborio rice with mushrooms", 1300),
    ],
    ("Drinks", "drink"): [
        ("Lemonade", "Fresh and sparkling", 350),
        ("Cappuccino", "Espresso with steamed milk", 400),
        ("Sparkling Water", "0.5 L bottle", 250),
    ],
}

SEED_TABLES = [(1, 2), (2, 2), (3, 4), (4, 4), (5, 6), (6, 8)]


def seed_if_empty(session) -> bool:
    """Insert sample data only if the database has no categories yet."""
    if session.query(Category).first() is not None:
        return False
    for (name, prep_kind), items in SEED_MENU.items():
        category = Category(name=name, prep_kind=prep_kind)
        category.items = [
            MenuItem(name=n, description=d, price_cents=p, is_available=True) for n, d, p in items
        ]
        session.add(category)
    for number, seats in SEED_TABLES:
        session.add(RestaurantTable(number=number, seats=seats))
    session.commit()
    return True
