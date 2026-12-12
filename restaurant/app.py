# О файле: фабрика приложения. Создаёт Flask, базу данных и подключает
# маршруты, а также открывает/закрывает сессию БД на каждый запрос.

"""Flask application factory."""
from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, g

from .container import build_container
from .database import Database
from .seed import seed_if_empty


def create_app(database_url: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    if database_url is None:
        database_url = os.environ.get("DATABASE_URL")
    if database_url is None:
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{Path(app.instance_path) / 'restaurant.db'}"

    database = Database(database_url)
    database.create_all()
    with database.session() as session:
        seed_if_empty(session)
    app.extensions["database"] = database

    @app.before_request
    def open_session():
        g.session = database.session()
        g.services = build_container(g.session)

    @app.teardown_appcontext
    def close_session(_exc):
        session = g.pop("session", None)
        if session is not None:
            session.close()

    @app.template_filter("money")
    def money(cents: int) -> str:
        return f"${cents / 100:,.2f}"

    @app.template_filter("when")
    def when(moment) -> str:
        return moment.strftime("%d %b %Y, %H:%M")

    from .routes import bp

    app.register_blueprint(bp)
    return app
