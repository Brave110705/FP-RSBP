import os
from contextlib import contextmanager
from typing import Any, Generator

from neo4j import Driver, GraphDatabase, ManagedTransaction, Session

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "kbse2026")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

_driver: Driver | None = None


def get_driver() -> Driver:
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    return _driver


def close_driver() -> None:
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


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
