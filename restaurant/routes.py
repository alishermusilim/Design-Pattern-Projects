# О файле: веб-маршруты (URL). Принимают запрос, вызывают сервисы и
# отдают HTML-шаблон или делают редирект. SQL здесь нет.

"""Web routes. They only parse requests and call services, with no SQL in here."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .domain import OrderStatus, RestaurantError
from .patterns.decorator import options_for_kind

bp = Blueprint("main", __name__)


def _parse_price_cents(raw: str) -> int:
    try:
        return int((Decimal(raw) * 100).to_integral_value())
    except (InvalidOperation, TypeError):
        raise RestaurantError("Enter the price as a number, for example 12.50.") from None


# ---------- customer ordering ----------

@bp.get("/")
def new_order():
    services = g.services
    return render_template(
        "new_order.html",
        categories=services.category_repo.list_all(),
        tables=services.table_repo.list_all(),
        options_by_kind={
            kind: options_for_kind(kind) for kind in ("starter", "main", "drink")
        },
    )


@bp.post("/orders")
def place_order():
    services = g.services
    lines = []
    for item in services.menu_repo.list_available():
        quantity = request.form.get(f"qty_{item.id}", type=int, default=0)
        if quantity:
            lines.append(
                {
                    "menu_item_id": item.id,
                    "quantity": quantity,
                    "option_keys": request.form.getlist(f"opt_{item.id}"),
                }
            )
    try:
        order = services.order_service.place_order(
            request.form.get("table_id", type=int),
            lines,
            request.form.get("notes", ""),
        )
    except RestaurantError as error:
        flash(str(error), "error")
        return redirect(url_for("main.new_order"))
    flash(f"Order #{order.id} sent to the kitchen.", "success")
    return redirect(url_for("main.order_detail", order_id=order.id))


# ---------- order management ----------

@bp.get("/orders")
def order_list():
    return render_template("orders.html", orders=g.services.order_service.list_orders())


@bp.get("/orders/<int:order_id>")
def order_detail(order_id: int):
    services = g.services
    try:
        order = services.order_service.get_order(order_id)
    except RestaurantError as error:
        flash(str(error), "error")
        return redirect(url_for("main.order_list"))
    return render_template(
        "order_detail.html",
        order=order,
        events=services.event_repo.list_for_order(order_id),
        next_statuses=OrderStatus.next_options(order.status),
    )


@bp.post("/orders/<int:order_id>/status")
def change_status(order_id: int):
    try:
        g.services.order_service.change_status(order_id, request.form.get("status", ""))
        flash("Status updated.", "success")
    except RestaurantError as error:
        flash(str(error), "error")
    return redirect(request.form.get("next") or url_for("main.order_detail", order_id=order_id))


@bp.post("/orders/<int:order_id>/notes")
def update_notes(order_id: int):
    try:
        g.services.order_service.update_notes(order_id, request.form.get("notes", ""))
        flash("Notes saved.", "success")
    except RestaurantError as error:
        flash(str(error), "error")
    return redirect(url_for("main.order_detail", order_id=order_id))


@bp.post("/orders/<int:order_id>/delete")
def delete_order(order_id: int):
    try:
        g.services.order_service.delete_order(order_id)
        flash(f"Order #{order_id} deleted.", "success")
    except RestaurantError as error:
        flash(str(error), "error")
    return redirect(url_for("main.order_list"))


@bp.get("/kitchen")
def kitchen():
    return render_template("kitchen.html", tickets=g.services.ticket_repo.list_active())


# ---------- menu administration ----------

@bp.get("/admin/menu")
def menu_admin():
    services = g.services
    return render_template(
        "menu_admin.html",
        items=services.menu_service.list_items(),
        categories=services.menu_service.list_categories(),
    )


@bp.post("/admin/menu")
def menu_create():
    service = g.services.menu_service
    try:
        service.create_item(
            request.form.get("name", ""),
            request.form.get("description", ""),
            _parse_price_cents(request.form.get("price", "")),
            request.form.get("category_id", type=int),
            request.form.get("is_available") == "on",
        )
        flash("Dish added.", "success")
    except RestaurantError as error:
        flash(str(error), "error")
    return redirect(url_for("main.menu_admin"))


@bp.route("/admin/menu/<int:item_id>/edit", methods=["GET", "POST"])
def menu_edit(item_id: int):
    service = g.services.menu_service
    try:
        item = service.get_item(item_id)
        if request.method == "POST":
            service.update_item(
                item_id,
                request.form.get("name", ""),
                request.form.get("description", ""),
                _parse_price_cents(request.form.get("price", "")),
                request.form.get("category_id", type=int),
                request.form.get("is_available") == "on",
            )
            flash("Dish updated.", "success")
            return redirect(url_for("main.menu_admin"))
    except RestaurantError as error:
        flash(str(error), "error")
        if request.method == "GET":
            return redirect(url_for("main.menu_admin"))
        return redirect(url_for("main.menu_edit", item_id=item_id))
    return render_template(
        "menu_edit.html", item=item, categories=service.list_categories()
    )


@bp.post("/admin/menu/<int:item_id>/delete")
def menu_delete(item_id: int):
    try:
        g.services.menu_service.delete_item(item_id)
        flash("Dish deleted.", "success")
    except RestaurantError as error:
        flash(str(error), "error")
    return redirect(url_for("main.menu_admin"))
