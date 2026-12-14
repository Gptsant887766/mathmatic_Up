"""Entrypoint: `python -m app.main` (runs migrations + seed, then serves on $PORT)."""

from __future__ import annotations

import logging
import os
import sys

import uvicorn


def configure_logging(level: str) -> None:
    logging.basicConfig(stream=sys.stdout, level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)  # access logs can contain query strings


def prepare_database() -> None:
    from alembic import command
    from alembic.config import Config

    from app.seed import main as seed_main

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = Config(os.path.join(root, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(root, "migrations"))
    cfg.attributes["configure_logger"] = False  # keep the app's logging config
    command.upgrade(cfg, "head")
    seed_main()


def main() -> None:
    from app.config import get_settings

    settings = get_settings()
    configure_logging(settings.log_level)
    if os.environ.get("RUN_MIGRATIONS_ON_START", "true").lower() in {"1", "true", "yes"}:
        prepare_database()
    from app.server import create_app

    app = create_app(settings)
    logging.getLogger("uptgt").info("UPTGT_AI_TEACHER listening; MCP endpoint %s", settings.mcp_url)
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), proxy_headers=True, forwarded_allow_ips="*",
                log_level=settings.log_level.lower())


if __name__ == "__main__":
    main()
