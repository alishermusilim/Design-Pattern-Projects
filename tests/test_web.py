"""End-to-end tests through the Flask routes."""
from restaurant.models import MenuItem


def first_item_id(client, name):
    app = client.application
    with app.extensions["database"].session() as session:
        return session.query(MenuItem).filter_by(name=name).one().id


def place(client, **extra):
    burger = first_item_id(client, "Beef Burger")
    data = {"table_id": "2", f"qty_{burger}": "2", f"opt_{burger}": ["extra_cheese"], "notes": "hi"}
    data.update(extra)
    return client.post("/orders", data=data, follow_redirects=True)


def test_home_page_shows_menu_and_tables(client):
    html = client.get("/").get_data(as_text=True)
    assert "Beef Burger" in html and "Table 3" in html and "Extra cheese" in html


def test_placing_an_order_shows_its_detail_and_kitchen_ticket(client):
    response = place(client)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Order #1" in html and "Extra cheese" in html and "$32.00" in html
    assert "Hot kitchen" in client.get("/kitchen").get_data(as_text=True)


def test_invalid_order_shows_an_error(client):
    html = client.post("/orders", data={"table_id": "1"}, follow_redirects=True).get_data(as_text=True)
    assert "Choose at least one dish" in html


def test_status_flow_through_the_website(client):
    place(client)
    client.post("/orders/1/status", data={"status": "PREPARING"})
    html = client.get("/orders/1").get_data(as_text=True)
    assert "PREPARING" in html
    bad = client.post("/orders/1/status", data={"status": "SERVED"}, follow_redirects=True)
    assert "cannot become" in bad.get_data(as_text=True)


def test_order_list_notes_and_delete(client):
    place(client)
    assert "Open" in client.get("/orders").get_data(as_text=True)
    client.post("/orders/1/notes", data={"notes": "updated note"})
    assert "updated note" in client.get("/orders/1").get_data(as_text=True)
    client.post("/orders/1/delete")
    assert client.get("/orders/1", follow_redirects=True).status_code == 200
    assert "No orders yet" in client.get("/orders").get_data(as_text=True)


def test_menu_admin_crud(client):
    category_id = 3  # Drinks
    client.post("/admin/menu", data={"name": "Iced Tea", "description": "Peach", "price": "3.25",
                                     "category_id": category_id, "is_available": "on"})
    assert "Iced Tea" in client.get("/admin/menu").get_data(as_text=True)

    item_id = first_item_id(client, "Iced Tea")
    client.post(f"/admin/menu/{item_id}/edit", data={"name": "Iced Tea XL", "description": "", "price": "4.00",
                                                     "category_id": category_id})
    html = client.get("/admin/menu").get_data(as_text=True)
    assert "Iced Tea XL" in html and "$4.00" in html

    client.post(f"/admin/menu/{item_id}/delete")
    assert "Iced Tea XL" not in client.get("/admin/menu").get_data(as_text=True)


def test_bad_price_is_reported(client):
    html = client.post("/admin/menu", data={"name": "X", "price": "abc", "category_id": 1},
                       follow_redirects=True).get_data(as_text=True)
    assert "Enter the price as a number" in html