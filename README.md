# Table Service: Restaurant Ordering System

A Python (Flask) web app. A waiter selects a table and dishes, adds customizations (for example, "double cheese"), and the order is sent to the kitchen. A manager can edit the menu.

**Tech stack:** Python 3.11+, Flask, SQLite (via SQLAlchemy), pytest.

## How to Run

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py

```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 run.py

```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. On first run, the database is created automatically and populated with sample menu items and 6 tables.
Run tests with `pytest`.

## Site Overview

| Page | Available Actions |
| --- | --- |
| `/` | Create an order: table, dishes, quantity, add-ons, note |
| `/orders` | View orders, update status, edit note, delete an order |
| `/kitchen` | View kitchen orders and mark them as "in progress" or "ready" |
| `/admin/menu` | Add, edit, or delete a menu item |

## Design Patterns

The project includes 6 patterns: 5 GoF patterns plus Repository (per the assignment, the data-access layer can count as one of the patterns). Each solves a specific problem.

| # | Pattern | File | Role (in plain terms) |
| --- | --- | --- | --- |
| 1 | **Builder** (creational) | `patterns/builder.py` | An order is assembled step by step: table, dishes, note. The builder constructs it and calculates the price. |
| 2 | **Decorator** (structural) | `patterns/decorator.py` | Any customizations can be added to a dish (cheese, gluten-free, large portion). Each option "wraps" the dish and updates the price—no separate class needed for every combination. |
| 3 | **Chain of Responsibility** (behavioral) | `patterns/chain.py` | An order passes through a chain of checks: non-empty, table exists, dish is available, quantity between 1 and 10. If one check fails, validation stops. |
| 4 | **Template Method** (behavioral) | `patterns/template.py` | All dishes share the same kitchen workflow (prep, cook, serve), while the bar, cold station, and hot station have different steps. |
| 5 | **Observer** (behavioral) | `patterns/observer.py` | When an order is created, a kitchen ticket must be made and history recorded. The service simply announces the event, and subscribers handle their tasks. |
| 6 | **Repository** (data-access layer) | `repositories.py` | All SQL lives in one place: each table has its own repository class with create, read, update, and delete methods. Views, services, and patterns never query the database directly. |

Repository is required by the assignment (all database access must go through a Repository or DAO) and counts as the sixth pattern.

## Database

SQLite with 8 tables in 3NF linked by primary and foreign keys.

| Table | Contents |
| --- | --- |
| `categories` | Menu sections (appetizers, mains, drinks) |
| `menu_items` | Dishes |
| `restaurant_tables` | Tables |
| `orders` | Orders |
| `order_items` | Dishes within an order |
| `order_item_options` | Add-ons for dishes in an order |
| `kitchen_tickets` | Tickets for the kitchen |
| `order_status_events` | Order status history |

Main relationships: category → dishes → order items → order → table.

Why 3NF: data is not duplicated. For example, a dish's name is stored only in `menu_items`, while `order_items` references it. The dish price is copied into the order intentionally so that future menu price changes do not alter historical orders.

**Full CRUD** (create, read, update, delete) is implemented for two entities: menu items and orders.

### Database Connection: Why Not Singleton

We do not use a Singleton. The application creates one `Database` object with a connection pool, and each request gets its own separate session.

Why: sharing a single connection across concurrent requests could cause them to interfere with each other. A pool gives each request its own connection and is safe across multiple threads. SQLAlchemy's engine already acts as a pool, so no extra code is needed. Avoiding a global variable also makes testing easier.

## SOLID Principles Mapping

* **S (Single Responsibility):** repositories only talk to the database, services only hold business rules, and each chain handler validates a single rule.
* **O (Open/Closed):** a new add-on is a new decorator class; a new validation rule is a new handler; a new kitchen station is a new template subclass. Existing code stays untouched.
* **L (Liskov Substitution):** any decorator can be used in place of a dish, and any handler in place of the base handler.
* **I (Interface Segregation):** an observer has one `update` method; a handler has only `check` and `set_next`.
* **D (Dependency Inversion):** `OrderService` receives repositories, the event publisher, and the validation chain via its constructor (wired in `container.py`), making them easy to swap out in tests.

## Project Structure

```
run.py              app entry point
restaurant/
  app.py            Flask app factory
  routes.py         web routes (no SQL)
  services.py       business logic
  repositories.py   database access (all SQL here)
  models.py         tables
  database.py       database connection
  domain.py         shared classes and errors
  container.py      dependency wiring
  seed.py           sample data
  patterns/         GoF patterns (builder, decorator, chain, template, observer)
  templates/        HTML templates
  static/           stylesheets (CSS)
tests/              pytest suite

```

## Tests

Each pattern has dedicated tests (`test_builder`, `test_decorator`, `test_chain`, `test_template`, `test_observer`), alongside tests for repositories, services, and routes. There are 61 tests in total, with roughly 98% code coverage (60% minimum required).

## Git Workflow

* `main` always holds working code that passes tests.
* Each feature is developed in its own branch, e.g., `feature/data-layer`.
* Commits are small with clear messages.
* Changes merge via pull request, with each contributor owning their commits.

## Team

| Name | Contributions |
| --- | --- |
| Musilim Alisher | Repository, Chain of Responsibility; domain.py, models.py, database.py, repositories.py, patterns/chain.py, static/style.css |
| Shoraeva Asel | Decorator, Builder; patterns/decorator.py, patterns/builder.py, services.py, container.py, seed.py |
| Talgat Ramil | Template Method, Observer; patterns/template.py, patterns/observer.py, app.py, routes.py, run.py |
