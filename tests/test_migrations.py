"""Models and migrations must match (no un-migrated model changes)."""

from alembic import command


def test_no_pending_model_changes(database):
    command.check(database)  # raises if autogenerate would produce a new migration
