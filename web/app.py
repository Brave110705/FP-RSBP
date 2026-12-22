"""
FastAPI backend for the Student Team Compatibility Assessment & Role Recommendation System.

Connects to Neo4j via the official `neo4j` driver (env vars with localhost defaults)
and falls back cleanly to the built-in 20-student snapshot if Neo4j is offline or unseeded.
All endpoints are strictly read-only / non-destructive.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:
    from neo4j import GraphDatabase
except ImportError:  # pragma: no cover - allows running even before neo4j driver is installed
    GraphDatabase = None  # type: ignore

try:
    from web.fallback_data import (
        PROJECTS,
        build_fallback_dashboard,
        build_graph_payload,
        simulate_what_if,
    )
except ImportError:
    from fallback_data import (  # type: ignore
        PROJECTS,
        build_fallback_dashboard,
        build_graph_payload,
        simulate_what_if,
    )

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "kbse2026")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


class Neo4jState:
    def __init__(self) -> None:
        self.driver: Any = None
        self.connected: bool = False
        self.status_message: str = "Not connected"

    def connect(self) -> bool:
        self.close()
        if GraphDatabase is None:
            self.connected = False
            self.status_message = "neo4j Python package not installed; using fallback snapshot."
            return False
        try:
            driver = GraphDatabase.driver(
                NEO4J_URI,
                auth=(NEO4J_USER, NEO4J_PASSWORD),
                connection_timeout=2.5,
            )
            driver.verify_connectivity()
            # Verify the database actually has seeded teams
            with driver.session(database=NEO4J_DATABASE) as session:
                rec = session.run("MATCH (t:Team) RETURN count(t) AS cnt").single()
                cnt = rec["cnt"] if rec else 0
            if cnt == 0:
                driver.close()
                self.connected = False
                self.status_message = (
                    f"Connected to {NEO4J_URI}, but database is empty (run 01_schema.cypher "
                    f"& 02_seed_data.cypher); using fallback snapshot."
                )
                return False
            self.driver = driver
            self.connected = True
            self.status_message = f"Connected to live Neo4j at {NEO4J_URI} ({cnt} teams loaded)."
            return True
        except Exception as exc:
            self.connected = False
            self.status_message = (
                f"Neo4j unreachable at {NEO4J_URI} ({type(exc).__name__}); using fallback snapshot."
            )
            return False

    def close(self) -> None:
        if self.driver is not None:
            try:
                self.driver.close()
            except Exception:
                pass
            self.driver = None
        self.connected = False


neo4j_state = Neo4jState()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    neo4j_state.connect()
    yield
    neo4j_state.close()


app = FastAPI(
    title="KBSE Team Compatibility & Role Recommendation Dashboard",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _load_live_dataset_from_neo4j() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Read projects, teams, and students (preferences, assigned role, skills, experiences) via Cypher 5."""
    assert neo4j_state.driver is not None
    with neo4j_state.driver.session(database=NEO4J_DATABASE) as session:
        # 1. Projects & required roles
        proj_rows = session.run(
            """
            MATCH (p:Project)-[req:REQUIRES_ROLE]->(r:Role)
            RETURN p.projectName AS projectName,
                   collect({role: r.name, requiredCapacity: req.requiredCapacity}) AS requiredRoles
            ORDER BY projectName
            """
        )
        proj_desc_map = {p["projectName"]: p.get("description", "") for p in PROJECTS}
        proj_code_map = {p["projectName"]: p.get("code", p["projectName"]) for p in PROJECTS}
        projects = [
            {
                "projectName": rec["projectName"],
                "code": proj_code_map.get(rec["projectName"], rec["projectName"]),
                "description": proj_desc_map.get(rec["projectName"], ""),
                "requiredRoles": rec["requiredRoles"],
            }
            for rec in proj_rows
        ]

        # 2. Teams & project link
        team_rows = session.run(
            """
            MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)
            RETURN t.teamName AS teamName, p.projectName AS projectName
            ORDER BY projectName, teamName
            """
        )
        teams = [
            {"teamName": rec["teamName"], "projectName": rec["projectName"]}
            for rec in team_rows
        ]

        # 3. Students, preferences, assigned roles, skills & experiences
        student_rows = session.run(
            """
            MATCH (s:Student)
            OPTIONAL MATCH (t:Team)-[:HAS_MEMBER]->(s)
            OPTIONAL MATCH (s)-[:HAS_ASSIGNED_ROLE]->(ar:Role)
            WITH s, t, ar
            OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(pr:Role)
            WITH s, t, ar,
                 [x IN collect(DISTINCT CASE WHEN pr IS NOT NULL THEN {role: pr.name, rank: pref.hasRank} ELSE NULL END) WHERE x IS NOT NULL] AS preferences
            OPTIONAL MATCH (s)-[hs:HAS_SKILL]->(sk:Skill)
            WITH s, t, ar, preferences,
                 [x IN collect(DISTINCT CASE WHEN sk IS NOT NULL THEN {name: sk.name, proficiencyLevel: hs.proficiencyLevel} ELSE NULL END) WHERE x IS NOT NULL] AS skills
            OPTIONAL MATCH (s)-[:HAS_EXPERIENCE]->(exp:Experience)
            RETURN s.studentID AS studentID,
                   s.studentName AS studentName,
                   t.teamName AS teamName,
                   ar.name AS assignedRole,
                   preferences,
                   skills,
                   [x IN collect(DISTINCT exp.name) WHERE x IS NOT NULL] AS experiences
            ORDER BY studentID
            """
        )
        students = [dict(rec) for rec in student_rows]
    return projects, teams, students


def _get_active_dashboard() -> Tuple[str, Dict[str, Any]]:
    """Return ('neo4j' | 'fallback', dashboard_payload)."""
    if neo4j_state.connected and neo4j_state.driver is not None:
        try:
            projects, teams, students = _load_live_dataset_from_neo4j()
            payload = build_fallback_dashboard(
                projects_override=projects,
                teams_override=teams,
                students_override=students,
            )
            return "neo4j", payload
        except Exception as exc:
            neo4j_state.connected = False
            neo4j_state.status_message = (
                f"Live Neo4j query failed ({type(exc).__name__}); switched to fallback snapshot."
            )
    return "fallback", build_fallback_dashboard()


class SimulateRequest(BaseModel):
    mode: str = "replace"  # 'replace' | 'assign' | 'swap'
    targetTeam: str
    addStudentID: Optional[str] = None
    removeStudentID: Optional[str] = None
    partnerTeam: Optional[str] = None
    partnerStudentID: Optional[str] = None


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def get_health() -> Dict[str, Any]:
    return {
        "source": "neo4j" if neo4j_state.connected else "fallback",
        "sourceLabel": "Live Neo4j" if neo4j_state.connected else "Fallback Snapshot",
        "neo4jUri": NEO4J_URI,
        "message": neo4j_state.status_message,
    }


@app.post("/api/reconnect")
def reconnect_neo4j() -> Dict[str, Any]:
    neo4j_state.connect()
    return get_health()


@app.get("/api/dashboard")
def get_dashboard() -> Dict[str, Any]:
    source, payload = _get_active_dashboard()
    return {
        "source": source,
        "sourceLabel": "Live Neo4j" if source == "neo4j" else "Fallback Snapshot",
        "statusMessage": neo4j_state.status_message,
        **payload,
    }


@app.get("/api/graph")
def get_graph() -> Dict[str, Any]:
    source, payload = _get_active_dashboard()
    graph = build_graph_payload(payload)
    return {
        "source": source,
        "sourceLabel": "Live Neo4j" if source == "neo4j" else "Fallback Snapshot",
        **graph,
    }


@app.post("/api/simulate")
def run_simulation(req: SimulateRequest) -> Dict[str, Any]:
    """
    Non-destructive What-If simulation.
    Reads current live Neo4j state when connected (zero write queries executed),
    or runs against the fallback snapshot when offline.
    """
    source = "fallback"
    projects_src = teams_src = students_src = None
    if neo4j_state.connected and neo4j_state.driver is not None:
        try:
            projects_src, teams_src, students_src = _load_live_dataset_from_neo4j()
            source = "neo4j"
        except Exception:
            source = "fallback"
    try:
        result = simulate_what_if(
            mode=req.mode,
            target_team=req.targetTeam,
            add_student_id=req.addStudentID,
            remove_student_id=req.removeStudentID,
            partner_team=req.partnerTeam,
            partner_student_id=req.partnerStudentID,
            projects_src=projects_src,
            teams_src=teams_src,
            students_src=students_src,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err

    return {
        "source": source,
        "sourceLabel": "Live Neo4j" if source == "neo4j" else "Fallback Snapshot",
        **result,
    }
