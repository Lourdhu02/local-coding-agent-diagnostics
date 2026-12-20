import sqlite3
from collections.abc import Callable, Mapping

from local_agent_doctor.store.records import SCHEMA_VERSION

TABLES = (
    """
    CREATE TABLE IF NOT EXISTS schema_meta (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS setups (
        setup_id TEXT PRIMARY KEY,
        model_name TEXT,
        server_kind TEXT,
        complete INTEGER NOT NULL,
        missing TEXT NOT NULL,
        data TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS runs (
        run_id TEXT PRIMARY KEY,
        setup_id TEXT NOT NULL REFERENCES setups(setup_id),
        started_at TEXT NOT NULL,
        status TEXT NOT NULL,
        sandbox TEXT NOT NULL,
        suite_version TEXT NOT NULL,
        data TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS task_outcomes (
        run_id TEXT NOT NULL REFERENCES runs(run_id),
        task_id TEXT NOT NULL,
        agent TEXT NOT NULL,
        repeat INTEGER NOT NULL,
        api_surface TEXT NOT NULL,
        outcome TEXT NOT NULL,
        category TEXT,
        data TEXT NOT NULL,
        PRIMARY KEY (run_id, task_id, agent, repeat)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS probe_findings (
        run_id TEXT NOT NULL REFERENCES runs(run_id),
        position INTEGER NOT NULL,
        probe TEXT NOT NULL,
        status TEXT NOT NULL,
        data TEXT NOT NULL,
        PRIMARY KEY (run_id, position)
    )
    """,
)

Migration = Callable[[sqlite3.Connection], None]

MIGRATIONS: Mapping[str, tuple[str, Migration]] = {}


class SchemaError(RuntimeError):
    pass


def stored_version(connection: sqlite3.Connection) -> str | None:
    row = connection.execute(
        "SELECT value FROM schema_meta WHERE key = 'schema_version'"
    ).fetchone()
    return str(row[0]) if row else None


def ensure_schema(
    connection: sqlite3.Connection, migrations: Mapping[str, tuple[str, Migration]] = MIGRATIONS
) -> None:
    for statement in TABLES:
        connection.execute(statement)
    version = stored_version(connection)
    if version is None:
        connection.execute(
            "INSERT INTO schema_meta (key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,)
        )
        connection.commit()
        return
    while version != SCHEMA_VERSION:
        step = migrations.get(version)
        if step is None:
            raise SchemaError(
                f"store schema {version} cannot be opened by this version ({SCHEMA_VERSION})"
            )
        next_version, migrate = step
        migrate(connection)
        connection.execute(
            "UPDATE schema_meta SET value = ? WHERE key = 'schema_version'", (next_version,)
        )
        version = next_version
    connection.commit()
