import os
import time
from contextlib import contextmanager
from typing import Any, Generator

from neo4j import Driver, GraphDatabase, ManagedTransaction, Session

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "kbse2026")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

_driver: Driver | None = None
_last_check_ts: float = 0.0
_last_online: bool = False
_last_error: str = ""
_OFFLINE_CACHE_SECONDS = 5.0


def get_driver() -> Driver:
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            connection_timeout=2.0,
        )
    return _driver


def close_driver() -> None:
    global _driver, _last_online, _last_check_ts
    if _driver is not None:
        try:
            _driver.close()
        except Exception:
            pass
        _driver = None
    _last_online = False
    _last_check_ts = 0.0


def mark_offline(reason: str = "") -> None:
    global _last_online, _last_check_ts, _last_error
    _last_online = False
    _last_check_ts = time.monotonic()
    _last_error = reason


def check_neo4j_status(force: bool = False) -> dict[str, Any]:
    global _last_online, _last_check_ts, _last_error
    now = time.monotonic()
    if not force and not _last_online and _last_check_ts > 0 and (now - _last_check_ts) < _OFFLINE_CACHE_SECONDS:
        return {
            "status": "ok",
            "neo4j": "offline",
            "dataSource": "Fallback Snapshot",
            "uri": NEO4J_URI,
            "message": _last_error or f"Neo4j unreachable at {NEO4J_URI}; serving read-only 50-student Fallback Snapshot.",
        }
    try:
        driver = get_driver()
        driver.verify_connectivity()
        _last_online = True
        _last_check_ts = now
        _last_error = ""
        return {
            "status": "ok",
            "neo4j": "connected",
            "dataSource": "Live Neo4j",
            "uri": NEO4J_URI,
            "message": f"Connected to live Neo4j at {NEO4J_URI}.",
        }
    except Exception as exc:
        _last_online = False
        _last_check_ts = now
        _last_error = f"Neo4j unreachable at {NEO4J_URI} ({type(exc).__name__}); serving read-only 50-student Fallback Snapshot."
        return {
            "status": "ok",
            "neo4j": "offline",
            "dataSource": "Fallback Snapshot",
            "uri": NEO4J_URI,
            "message": _last_error,
        }


def is_neo4j_online(force: bool = False) -> bool:
    return check_neo4j_status(force=force)["neo4j"] == "connected"


def reconnect_driver() -> dict[str, Any]:
    close_driver()
    return check_neo4j_status(force=True)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    driver = get_driver()
    with driver.session(database=NEO4J_DATABASE) as session:
        yield session


def run_statements(tx: ManagedTransaction | Session, cypher_text: str) -> None:
    """Split a Cypher script on semicolons (ignoring // comments) and execute each statement."""
    cleaned_lines: list[str] = []
    for line in cypher_text.lstrip("\ufeff").splitlines():
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        cleaned_lines.append(line)
    script = "\n".join(cleaned_lines)
    for stmt in script.split(";"):
        stmt = stmt.strip()
        if stmt:
            tx.run(stmt).consume()


def query_records(
    runner: Any, cypher: str, params: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    result = runner.run(cypher, params or {})
    return [record.data() for record in result]
