import csv
import io
import json
import random
import re
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import HTTPException
from neo4j import ManagedTransaction, Transaction
from scipy.optimize import linear_sum_assignment

from . import cypher_queries as cq
from .db import get_session, query_records, run_statements
from .models import (
    AutoGenerateApplyRequest,
    ProjectCreate,
    ProjectRequirementsUpdate,
    StudentCreate,
    StudentUpdate,
    TeamAssignIn,
    TeamCreate,
    WhatIfChange,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "neo4j" / "01_schema.cypher"
SEED_FULL_KB_PATH = REPO_ROOT / "neo4j" / "02_seed_data.cypher"
SEED_SECTION6_PATH = REPO_ROOT / "backend" / "seeds" / "section6_seed.cypher"
PARITY_PATH = REPO_ROOT / "parity" / "owl_expected.json"
OWL_NS = "http://www.semanticweb.org/its/kbse/team-compatibility#"

PROFICIENCY_LABEL_TO_INT = {
    "beginner": 1,
    "novice": 1,
    "basic": 2,
    "intermediate": 3,
    "proficient": 4,
    "advanced": 5,
    "expert": 5,
}


def parse_proficiency(raw: int | str | None) -> int:
    if raw is None or raw == "":
        return 3
    if isinstance(raw, int):
        if 1 <= raw <= 5:
            return raw
        raise ValueError(f"Proficiency level must be 1-5, got {raw}")
    s = str(raw).strip()
    if s.isdigit():
        val = int(s)
        if 1 <= val <= 5:
            return val
        raise ValueError(f"Proficiency level must be 1-5, got {s}")
    mapped = PROFICIENCY_LABEL_TO_INT.get(s.lower())
    if mapped is not None:
        return mapped
    raise ValueError(
        f"Invalid proficiency '{raw}'. Use 1-5 or Beginner/Intermediate/Advanced."
    )


def _slug_name(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", raw.strip()).strip("_")
    return cleaned or "Item"


def derive_all(tx: ManagedTransaction | Transaction) -> None:
    """Derive HAS_PRIMARY_INTEREST, IS_RECOMMENDED_FOR, HAS_ALTERNATIVE_ROLE, NEEDS_ROLE, and SUGGESTED_FOR_TEAM in Cypher."""
    for stmt in cq.DERIVE_PREFERENCE_LINKS:
        tx.run(stmt).consume()
    for stmt in cq.DERIVE_NEEDS_AND_SUGGESTIONS:
        tx.run(stmt).consume()


def apply_schema(tx: Transaction | None = None) -> None:
    schema_text = SCHEMA_PATH.read_text(encoding="utf-8")
    if tx is not None:
        run_statements(tx, schema_text)
        return
    with get_session() as session:
        session.execute_write(lambda t: run_statements(t, schema_text))


def load_full_kb_dataset(project_name: str | None = None) -> dict[str, Any]:
    """Load the teammate's 20-student, 2-project knowledge base (neo4j/02_seed_data.cypher)."""
    with get_session() as session:
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
        session.execute_write(lambda tx: apply_schema(tx))
        with session.begin_transaction() as tx:
            run_statements(tx, SEED_FULL_KB_PATH.read_text(encoding="utf-8"))
            derive_all(tx)
            tx.commit()
    return get_dashboard(project_name=project_name)


def load_section6_dataset() -> dict[str, Any]:
    """Load the decoupled original 7-student Section 6 seed (backend/seeds/section6_seed.cypher)."""
    with get_session() as session:
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
        session.execute_write(lambda tx: apply_schema(tx))
        with session.begin_transaction() as tx:
            run_statements(tx, SEED_SECTION6_PATH.read_text(encoding="utf-8"))
            derive_all(tx)
            tx.commit()
    return get_dashboard()


def load_extended_dataset() -> dict[str, Any]:
    """Load the 14-student, 4-role (capacity=2) extended dataset with numeric 1-5 skills and SUPPORTS_ROLE."""
    with get_session() as session:
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
        session.execute_write(lambda tx: apply_schema(tx))
        with session.begin_transaction() as tx:
            run_statements(tx, cq.SEED_EXTENDED_DATASET)
            derive_all(tx)
            tx.commit()
    return get_dashboard()


def clear_database() -> dict[str, Any]:
    with get_session() as session:
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
    return get_dashboard()


def get_roles() -> list[dict[str, Any]]:
    with get_session() as session:
        session.execute_write(lambda tx: tx.run(cq.ENSURE_BASE_ROLES).consume())
        return query_records(
            session, "MATCH (r:Role) RETURN r.name AS name, r.label AS label ORDER BY r.name"
        )


def get_projects(runner: Any | None = None) -> list[dict[str, Any]]:
    cypher = """
    MATCH (p:Project)
    OPTIONAL MATCH (p)-[req:REQUIRES_ROLE]->(r:Role)
    WITH p, r, req
    ORDER BY r.name
    WITH p, collect(CASE WHEN r IS NOT NULL THEN {
      role: r.name,
      label: r.label,
      requiredCapacity: req.requiredCapacity
    } END) AS reqsRaw
    OPTIONAL MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p)
    WITH p, [x IN reqsRaw WHERE x IS NOT NULL] AS requirements, count(DISTINCT t) AS teamCount
    RETURN p.projectName AS projectName,
           requirements,
           reduce(s = 0, r IN requirements | s + toInteger(r.requiredCapacity)) AS teamSize,
           teamCount
    ORDER BY p.projectName
    """
    if runner is not None:
        return query_records(runner, cypher)
    with get_session() as session:
        return query_records(session, cypher)


def get_project_info(project_name: str | None = None) -> dict[str, Any]:
    projects = get_projects()
    if not projects:
        return {"projectName": None, "requirements": [], "teamSize": 0, "teamCount": 0}
    if project_name:
        for p in projects:
            if p["projectName"] == project_name:
                return p
        raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found")
    return projects[0]


def get_team_assessment(
    runner: Any | None = None, project_name: str | None = None
) -> list[dict[str, Any]]:
    params = {"projectName": project_name or None}
    if runner is not None:
        teams = query_records(runner, cq.QUERY_TEAM_ASSESSMENT, params)
        tie_breakers = query_records(runner, cq.QUERY_SKILL_TIE_BREAKERS, params)
    else:
        with get_session() as session:
            teams = query_records(session, cq.QUERY_TEAM_ASSESSMENT, params)
            tie_breakers = query_records(session, cq.QUERY_SKILL_TIE_BREAKERS, params)

    tb_by_team: dict[str, list[dict[str, Any]]] = {}
    for row in tie_breakers:
        tb_by_team.setdefault(row["team"], []).append(row)
    for t in teams:
        t["tieBreakers"] = tb_by_team.get(t["teamName"], [])
    return teams


def get_incompatible_assignments(project_name: str | None = None) -> list[dict[str, Any]]:
    with get_session() as session:
        return query_records(
            session, cq.QUERY_INCOMPATIBLE_ASSIGNMENTS, {"projectName": project_name or None}
        )


def get_skill_tie_breakers(project_name: str | None = None) -> list[dict[str, Any]]:
    with get_session() as session:
        return query_records(
            session, cq.QUERY_SKILL_TIE_BREAKERS, {"projectName": project_name or None}
        )


def get_student_recommendations(
    runner: Any | None = None, project_name: str | None = None
) -> list[dict[str, Any]]:
    params = {"projectName": project_name or None}
    if runner is not None:
        return query_records(runner, cq.QUERY_STUDENT_RECOMMENDATIONS, params)
    with get_session() as session:
        return query_records(session, cq.QUERY_STUDENT_RECOMMENDATIONS, params)


def get_dashboard(project_name: str | None = None) -> dict[str, Any]:
    with get_session() as session:
        projects = get_projects(session)
        selected_project: str | None = None
        if project_name:
            if not any(p["projectName"] == project_name for p in projects):
                raise HTTPException(status_code=404, detail=f"Project '{project_name}' not found")
            selected_project = project_name

        summary_rows = query_records(
            session, cq.QUERY_DASHBOARD_SUMMARY, {"projectName": selected_project}
        )
        summary = (
            summary_rows[0]
            if summary_rows
            else {"totalStudents": 0, "unassignedStudents": 0, "totalTeams": 0}
        )
        teams = get_team_assessment(session, project_name=selected_project)
        incompat_rows = query_records(
            session, cq.QUERY_INCOMPATIBLE_ASSIGNMENTS, {"projectName": selected_project}
        )

    cls_counts = {
        "DiverseTeam": 0,
        "BalancedTeam": 0,
        "TeamWithInterestClash": 0,
        "TeamWithMissingRole": 0,
        "TeamWithUnderfilledRole": 0,
        "HighlyIncompatibleAssignment": len(incompat_rows),
    }
    for t in teams:
        for c in t["classifications"]:
            if c in cls_counts:
                cls_counts[c] += 1

    active_proj = (
        next((p for p in projects if p["projectName"] == selected_project), None)
        if selected_project
        else (projects[0] if len(projects) == 1 else None)
    )

    scores = [t["compatibilityScore"] for t in teams]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    return {
        "isEmpty": summary["totalStudents"] == 0 and summary["totalTeams"] == 0,
        "totalStudents": summary["totalStudents"],
        "unassignedStudents": summary["unassignedStudents"],
        "totalTeams": summary["totalTeams"],
        "selectedProject": selected_project,
        "projects": projects,
        "projectName": active_proj["projectName"] if active_proj else None,
        "teamSize": active_proj["teamSize"] if active_proj else 0,
        "requirements": active_proj["requirements"] if active_proj else [],
        "averageScore": avg_score,
        "classificationCounts": cls_counts,
        "teams": teams,
    }


def _validate_ranks(ranks: list[tuple[int, str]], valid_roles: set[str]) -> None:
    seen_ranks: set[int] = set()
    seen_roles: set[str] = set()
    for rank, role in ranks:
        if rank in seen_ranks:
            raise HTTPException(status_code=400, detail=f"Duplicate rank {rank}")
        if role in seen_roles:
            raise HTTPException(status_code=400, detail=f"Duplicate role {role} in preferences")
        if role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Unknown role '{role}'")
        seen_ranks.add(rank)
        seen_roles.add(role)
    if 1 not in seen_ranks:
        raise HTTPException(status_code=400, detail="Preferences must include Rank 1")


def _upsert_student_tx(
    tx: Transaction,
    student_id: str,
    student_name: str,
    ranks: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    experiences: list[str],
    team_name: str | None,
    assigned_role: str | None,
    is_create: bool,
) -> None:
    if is_create:
        existing = query_records(
            tx, "MATCH (s:Student {studentID: $sid}) RETURN s.studentID AS id", {"sid": student_id}
        )
        if existing:
            raise HTTPException(status_code=409, detail=f"Student {student_id} already exists")

    tx.run(
        """
        MERGE (s:Student {studentID: $sid})
        SET s.studentName = $name
        """,
        {"sid": student_id, "name": student_name},
    ).consume()

    tx.run(
        """
        MATCH (s:Student {studentID: $sid})
        OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(p:InterestPreference)
        DETACH DELETE p
        WITH s
        OPTIONAL MATCH (s)-[hs:HAS_SKILL]->(:Skill)
        DELETE hs
        WITH s
        OPTIONAL MATCH (s)-[he:HAS_EXPERIENCE]->(:Experience)
        DELETE he
        WITH s
        OPTIONAL MATCH (s)-[at:ASSIGNED_TO]->(:Team)
        DELETE at
        WITH s
        OPTIONAL MATCH (:Team)-[hm:HAS_MEMBER]->(s)
        DELETE hm
        WITH s
        OPTIONAL MATCH (s)-[har:HAS_ASSIGNED_ROLE]->(:Role)
        DELETE har
        """,
        {"sid": student_id},
    ).consume()

    for rk in ranks:
        tx.run(
            """
            MATCH (s:Student {studentID: $sid})
            MATCH (r:Role {name: $role})
            MERGE (pref:InterestPreference {prefID: $pid})
            SET pref.hasRank = $rank
            MERGE (s)-[:HAS_PREFERENCE]->(pref)
            MERGE (pref)-[:PREFERS_FIELD]->(r)
            """,
            {
                "sid": student_id,
                "role": rk["role"],
                "pid": f"{student_id}_P{rk['rank']}",
                "rank": int(rk["rank"]),
            },
        ).consume()

    for sk in skills:
        raw_name = sk["name"].strip()
        if not raw_name:
            continue
        try:
            lvl = parse_proficiency(sk.get("proficiencyLevel", 3))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        tx.run(
            """
            MATCH (s:Student {studentID: $sid})
            MERGE (sk:Skill {name: $sname})
            ON CREATE SET sk.label = $sname
            MERGE (s)-[hs:HAS_SKILL]->(sk)
            SET hs.proficiencyLevel = $lvl
            """,
            {"sid": student_id, "sname": raw_name, "lvl": lvl},
        ).consume()
        sup_role = sk.get("supportsRole")
        if sup_role:
            tx.run(
                """
                MATCH (sk:Skill {name: $sname}), (r:Role {name: $role})
                MERGE (sk)-[:SUPPORTS_ROLE]->(r)
                """,
                {"sname": raw_name, "role": sup_role},
            ).consume()

    for ex in experiences:
        ex_clean = ex.strip()
        if not ex_clean:
            continue
        ex_key = _slug_name(ex_clean)
        tx.run(
            """
            MATCH (s:Student {studentID: $sid})
            MERGE (e:Experience {name: $ekey})
            ON CREATE SET e.label = $elabel
            MERGE (s)-[:HAS_EXPERIENCE]->(e)
            """,
            {"sid": student_id, "ekey": ex_key, "elabel": ex_clean},
        ).consume()

    if team_name:
        team_exists = query_records(
            tx, "MATCH (t:Team {teamName: $t}) RETURN t.teamName AS name", {"t": team_name}
        )
        if not team_exists:
            raise HTTPException(status_code=404, detail=f"Team '{team_name}' not found")
        tx.run(
            """
            MATCH (s:Student {studentID: $sid}), (t:Team {teamName: $t})
            MERGE (t)-[:HAS_MEMBER]->(s)
            MERGE (s)-[:ASSIGNED_TO]->(t)
            """,
            {"sid": student_id, "t": team_name},
        ).consume()

    if assigned_role:
        tx.run(
            """
            MATCH (s:Student {studentID: $sid}), (r:Role {name: $role})
            MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)
            """,
            {"sid": student_id, "role": assigned_role},
        ).consume()


def create_student(payload: StudentCreate) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    _validate_ranks([(r.rank, r.role) for r in payload.ranks], valid_roles)
    if payload.assignedRole and payload.assignedRole not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Unknown assignedRole '{payload.assignedRole}'")

    with get_session() as session:
        with session.begin_transaction() as tx:
            _upsert_student_tx(
                tx,
                payload.studentID.strip(),
                payload.studentName.strip(),
                [r.model_dump() for r in payload.ranks],
                [s.model_dump() for s in payload.skills],
                payload.experiences,
                payload.teamName,
                payload.assignedRole,
                is_create=True,
            )
            derive_all(tx)
            tx.commit()
    return next(
        s for s in get_student_recommendations() if s["studentID"] == payload.studentID.strip()
    )


def update_student(student_id: str, payload: StudentUpdate) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    _validate_ranks([(r.rank, r.role) for r in payload.ranks], valid_roles)
    if payload.assignedRole and payload.assignedRole not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Unknown assignedRole '{payload.assignedRole}'")

    with get_session() as session:
        existing = query_records(
            session, "MATCH (s:Student {studentID: $sid}) RETURN s.studentID AS id", {"sid": student_id}
        )
        if not existing:
            raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found")
        with session.begin_transaction() as tx:
            _upsert_student_tx(
                tx,
                student_id,
                payload.studentName.strip(),
                [r.model_dump() for r in payload.ranks],
                [s.model_dump() for s in payload.skills],
                payload.experiences,
                payload.teamName,
                payload.assignedRole,
                is_create=False,
            )
            derive_all(tx)
            tx.commit()
    return next(s for s in get_student_recommendations() if s["studentID"] == student_id)


def delete_student(student_id: str) -> dict[str, Any]:
    with get_session() as session:
        existing = query_records(
            session, "MATCH (s:Student {studentID: $sid}) RETURN s.studentID AS id", {"sid": student_id}
        )
        if not existing:
            raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found")
        with session.begin_transaction() as tx:
            tx.run(
                """
                MATCH (s:Student {studentID: $sid})
                OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(p:InterestPreference)
                DETACH DELETE p, s
                """,
                {"sid": student_id},
            ).consume()
            derive_all(tx)
            tx.commit()
    return {"deleted": student_id}


def create_team(payload: TeamCreate) -> dict[str, Any]:
    team_name = payload.teamName.strip()
    with get_session() as session:
        existing = query_records(
            session, "MATCH (t:Team {teamName: $t}) RETURN t.teamName AS name", {"t": team_name}
        )
        if existing:
            raise HTTPException(status_code=409, detail=f"Team '{team_name}' already exists")
        with session.begin_transaction() as tx:
            target_proj = payload.projectName
            if not target_proj:
                proj = query_records(
                    tx, "MATCH (p:Project) RETURN p.projectName AS pname ORDER BY p.projectName LIMIT 1"
                )
                if not proj:
                    raise HTTPException(
                        status_code=400,
                        detail="No Project exists yet. Configure project requirements or load a dataset first.",
                    )
                target_proj = proj[0]["pname"]
            else:
                exists_p = query_records(
                    tx, "MATCH (p:Project {projectName: $pname}) RETURN p.projectName AS pname", {"pname": target_proj}
                )
                if not exists_p:
                    raise HTTPException(status_code=404, detail=f"Project '{target_proj}' not found")
            tx.run(
                """
                MATCH (p:Project {projectName: $pname})
                CREATE (t:Team {teamName: $tname})
                MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
                """,
                {"pname": target_proj, "tname": team_name},
            ).consume()
            derive_all(tx)
            tx.commit()
    return next(t for t in get_team_assessment() if t["teamName"] == team_name)


def delete_team(team_name: str) -> dict[str, Any]:
    with get_session() as session:
        existing = query_records(
            session, "MATCH (t:Team {teamName: $t}) RETURN t.teamName AS name", {"t": team_name}
        )
        if not existing:
            raise HTTPException(status_code=404, detail=f"Team '{team_name}' not found")
        with session.begin_transaction() as tx:
            tx.run(
                """
                MATCH (t:Team {teamName: $t})
                OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[har:HAS_ASSIGNED_ROLE]->(:Role)
                DELETE har
                WITH t
                DETACH DELETE t
                """,
                {"t": team_name},
            ).consume()
            derive_all(tx)
            tx.commit()
    return {"deleted": team_name}


def assign_student(payload: TeamAssignIn) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    if payload.assignedRole and payload.assignedRole not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Unknown assignedRole '{payload.assignedRole}'")

    with get_session() as session:
        st = query_records(
            session,
            "MATCH (s:Student {studentID: $sid}) RETURN s.studentID AS id",
            {"sid": payload.studentID},
        )
        if not st:
            raise HTTPException(status_code=404, detail=f"Student '{payload.studentID}' not found")
        if payload.teamName:
            tm = query_records(
                session,
                "MATCH (t:Team {teamName: $t}) RETURN t.teamName AS name",
                {"t": payload.teamName},
            )
            if not tm:
                raise HTTPException(status_code=404, detail=f"Team '{payload.teamName}' not found")

        with session.begin_transaction() as tx:
            tx.run(
                """
                MATCH (s:Student {studentID: $sid})
                OPTIONAL MATCH (s)-[at:ASSIGNED_TO]->(:Team)
                DELETE at
                WITH s
                OPTIONAL MATCH (:Team)-[hm:HAS_MEMBER]->(s)
                DELETE hm
                WITH s
                OPTIONAL MATCH (s)-[har:HAS_ASSIGNED_ROLE]->(:Role)
                DELETE har
                """,
                {"sid": payload.studentID},
            ).consume()
            if payload.teamName:
                tx.run(
                    """
                    MATCH (s:Student {studentID: $sid}), (t:Team {teamName: $t})
                    MERGE (t)-[:HAS_MEMBER]->(s)
                    MERGE (s)-[:ASSIGNED_TO]->(t)
                    """,
                    {"sid": payload.studentID, "t": payload.teamName},
                ).consume()
                if payload.assignedRole:
                    tx.run(
                        """
                        MATCH (s:Student {studentID: $sid}), (r:Role {name: $role})
                        MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)
                        """,
                        {"sid": payload.studentID, "role": payload.assignedRole},
                    ).consume()
            derive_all(tx)
            tx.commit()
    return {"studentID": payload.studentID, "teamName": payload.teamName, "assignedRole": payload.assignedRole}


def create_project(payload: ProjectCreate) -> dict[str, Any]:
    target_name = payload.projectName.strip()
    if not target_name:
        raise HTTPException(status_code=400, detail="Project name cannot be empty")

    valid_roles = {r["name"] for r in get_roles()}
    seen: set[str] = set()
    for req in payload.requirements:
        if req.role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Unknown role '{req.role}'")
        if req.role in seen:
            raise HTTPException(status_code=400, detail=f"Duplicate role '{req.role}' in requirements")
        seen.add(req.role)

    with get_session() as session:
        session.execute_write(lambda tx: apply_schema(tx))
        session.execute_write(lambda tx: tx.run(cq.ENSURE_BASE_ROLES).consume())
        with session.begin_transaction() as tx:
            existing = tx.run(
                """
                MATCH (p:Project)
                WHERE toLower(trim(p.projectName)) = toLower($pname)
                RETURN p.projectName AS projectName
                LIMIT 1
                """,
                {"pname": target_name},
            ).single()
            if existing:
                raise HTTPException(
                    status_code=409,
                    detail=f"Project '{existing['projectName']}' already exists",
                )

            tx.run(
                "CREATE (p:Project {projectName: $pname})",
                {"pname": target_name},
            ).consume()
            for req in payload.requirements:
                tx.run(
                    """
                    MATCH (p:Project {projectName: $pname}), (r:Role {name: $role})
                    MERGE (p)-[rr:REQUIRES_ROLE]->(r)
                    SET rr.requiredCapacity = $cap
                    """,
                    {"pname": target_name, "role": req.role, "cap": int(req.requiredCapacity)},
                ).consume()
            derive_all(tx)
            tx.commit()
    return get_project_info(target_name)


def delete_project(project_name: str, force: bool = False) -> dict[str, Any]:
    target_name = project_name.strip()
    if not target_name:
        raise HTTPException(status_code=400, detail="Project name cannot be empty")

    with get_session() as session:
        with session.begin_transaction() as tx:
            exists = tx.run(
                "MATCH (p:Project {projectName: $pname}) RETURN p.projectName AS projectName",
                {"pname": target_name},
            ).single()
            if not exists:
                raise HTTPException(status_code=404, detail=f"Project '{target_name}' not found")

            team_rec = tx.run(
                """
                MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project {projectName: $pname})
                RETURN collect(t.teamName) AS teams
                """,
                {"pname": target_name},
            ).single()
            ref_teams = sorted(team_rec["teams"]) if team_rec and team_rec["teams"] else []

            if ref_teams and not force:
                team_preview = ", ".join(ref_teams[:5])
                if len(ref_teams) > 5:
                    team_preview += f" (+{len(ref_teams) - 5} more)"
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Cannot delete project '{target_name}' because it is still referenced by "
                        f"{len(ref_teams)} team(s): {team_preview}. Delete or reassign those teams first."
                    ),
                )

            if ref_teams and force:
                tx.run(
                    """
                    MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project {projectName: $pname})
                    OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[ar:HAS_ASSIGNED_ROLE]->(:Role)
                    DELETE ar
                    WITH DISTINCT t
                    DETACH DELETE t
                    """,
                    {"pname": target_name},
                ).consume()

            tx.run(
                "MATCH (p:Project {projectName: $pname}) DETACH DELETE p",
                {"pname": target_name},
            ).consume()
            derive_all(tx)
            tx.commit()

    return {"deleted": target_name, "deletedTeams": ref_teams if force else []}


def update_project_requirements(payload: ProjectRequirementsUpdate) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    seen: set[str] = set()
    for req in payload.requirements:
        if req.role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Unknown role '{req.role}'")
        if req.role in seen:
            raise HTTPException(status_code=400, detail=f"Duplicate role '{req.role}' in requirements")
        seen.add(req.role)

    target_name = payload.projectName.strip()
    with get_session() as session:
        session.execute_write(lambda tx: apply_schema(tx))
        session.execute_write(lambda tx: tx.run(cq.ENSURE_BASE_ROLES).consume())
        with session.begin_transaction() as tx:
            tx.run(
                """
                MERGE (p:Project {projectName: $pname})
                WITH p
                OPTIONAL MATCH (p)-[r:REQUIRES_ROLE]->(:Role)
                DELETE r
                """,
                {"pname": target_name},
            ).consume()
            for req in payload.requirements:
                tx.run(
                    """
                    MATCH (p:Project {projectName: $pname}), (r:Role {name: $role})
                    MERGE (p)-[rr:REQUIRES_ROLE]->(r)
                    SET rr.requiredCapacity = $cap
                    """,
                    {"pname": target_name, "role": req.role, "cap": int(req.requiredCapacity)},
                ).consume()
            derive_all(tx)
            tx.commit()
    return get_project_info(target_name)


# ---------------------------------------------------------------------------
# CSV Import (atomic, strict per-row validation, numeric 1-5 + label support)
# ---------------------------------------------------------------------------

def import_csv(kind: str, content: str, project_name: str | None = None) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(content.lstrip("\ufeff")))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail={"message": "CSV file is empty or missing header", "errors": []})

    rows = list(reader)
    if not rows:
        raise HTTPException(status_code=400, detail={"message": "CSV contains no data rows", "errors": []})

    valid_roles = {r["name"] for r in get_roles()}
    errors: list[dict[str, Any]] = []

    if kind == "students":
        required_cols = {"studentID", "studentName", "rank1", "rank2", "rank3"}
        missing_cols = required_cols - set(reader.fieldnames)
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail={"message": f"Missing required columns: {sorted(missing_cols)}", "errors": []},
            )
        parsed_students: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for idx, row in enumerate(rows, start=2):
            sid = (row.get("studentID") or "").strip()
            sname = (row.get("studentName") or "").strip()
            if not sid:
                errors.append({"row": idx, "field": "studentID", "message": "studentID is required"})
            elif sid in seen_ids:
                errors.append({"row": idx, "field": "studentID", "message": f"Duplicate studentID '{sid}' in CSV"})
            seen_ids.add(sid)
            if not sname:
                errors.append({"row": idx, "field": "studentName", "message": "studentName is required"})

            ranks: list[dict[str, Any]] = []
            seen_roles_row: set[str] = set()
            for r_num in (1, 2, 3, 4, 5, 6):
                col = f"rank{r_num}"
                r_val = (row.get(col) or "").strip()
                if r_num <= 3 and not r_val:
                    errors.append({"row": idx, "field": col, "message": f"{col} is required"})
                elif r_val:
                    if r_val not in valid_roles:
                        errors.append({"row": idx, "field": col, "message": f"Invalid role '{r_val}'"})
                    elif r_val in seen_roles_row:
                        errors.append({"row": idx, "field": col, "message": f"Duplicate role '{r_val}' in row"})
                    seen_roles_row.add(r_val)
                    ranks.append({"rank": r_num, "role": r_val})

            skills_list: list[dict[str, Any]] = []
            raw_skills = (row.get("skills") or "").strip()
            if raw_skills:
                for item in raw_skills.split(";"):
                    item = item.strip()
                    if not item:
                        continue
                    parts = item.split(":")
                    sk_name = parts[0].strip()
                    raw_lvl = parts[1].strip() if len(parts) >= 2 else "3"
                    sup_role = parts[2].strip() if len(parts) >= 3 and parts[2].strip() else None
                    try:
                        lvl_int = parse_proficiency(raw_lvl)
                    except ValueError as exc:
                        errors.append({"row": idx, "field": "skills", "message": str(exc)})
                        lvl_int = 3
                    if sup_role and sup_role not in valid_roles:
                        errors.append({"row": idx, "field": "skills", "message": f"Invalid supportsRole '{sup_role}'"})
                    skills_list.append(
                        {"name": sk_name, "proficiencyLevel": lvl_int, "supportsRole": sup_role}
                    )

            exp_raw = (row.get("experience") or "").strip()
            exps = [e.strip() for e in exp_raw.split(";") if e.strip()] if exp_raw else []
            parsed_students.append({
                "studentID": sid,
                "studentName": sname,
                "ranks": ranks,
                "skills": skills_list,
                "experiences": exps,
            })

        if errors:
            raise HTTPException(status_code=400, detail={"message": "CSV validation failed; no rows imported.", "errors": errors})

        with get_session() as session:
            session.execute_write(lambda tx: apply_schema(tx))
            with session.begin_transaction() as tx:
                for st in parsed_students:
                    _upsert_student_tx(
                        tx,
                        st["studentID"],
                        st["studentName"],
                        st["ranks"],
                        st["skills"],
                        st["experiences"],
                        team_name=None,
                        assigned_role=None,
                        is_create=False,
                    )
                derive_all(tx)
                tx.commit()
        return {"imported": len(parsed_students), "kind": "students"}

    elif kind == "teams":
        required_cols = {"teamName", "studentID"}
        missing_cols = required_cols - set(reader.fieldnames)
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail={"message": f"Missing required columns: {sorted(missing_cols)}", "errors": []},
            )
        with get_session() as session:
            existing_sids = {
                r["id"]
                for r in query_records(session, "MATCH (s:Student) RETURN s.studentID AS id")
            }
            projects = get_projects(session)
            if not projects:
                raise HTTPException(
                    status_code=400,
                    detail={"message": "No Project exists yet. Import requirements or load a dataset first.", "errors": []},
                )
            proj_names = {p["projectName"] for p in projects}
            default_proj = project_name if project_name in proj_names else projects[0]["projectName"]

        parsed_links: list[dict[str, Any]] = []
        seen_students: set[str] = set()
        for idx, row in enumerate(rows, start=2):
            tname = (row.get("teamName") or "").strip()
            sid = (row.get("studentID") or "").strip()
            arole = (row.get("assignedRole") or "").strip() or None
            row_proj = (row.get("projectName") or "").strip() or default_proj
            if not tname:
                errors.append({"row": idx, "field": "teamName", "message": "teamName is required"})
            if not sid:
                errors.append({"row": idx, "field": "studentID", "message": "studentID is required"})
            elif sid not in existing_sids:
                errors.append({"row": idx, "field": "studentID", "message": f"Student '{sid}' does not exist"})
            elif sid in seen_students:
                errors.append({"row": idx, "field": "studentID", "message": f"Student '{sid}' appears multiple times"})
            seen_students.add(sid)
            if arole and arole not in valid_roles:
                errors.append({"row": idx, "field": "assignedRole", "message": f"Invalid role '{arole}'"})
            if row_proj not in proj_names:
                errors.append({"row": idx, "field": "projectName", "message": f"Project '{row_proj}' does not exist"})
            parsed_links.append(
                {"teamName": tname, "studentID": sid, "assignedRole": arole, "projectName": row_proj}
            )

        if errors:
            raise HTTPException(status_code=400, detail={"message": "CSV validation failed; no rows imported.", "errors": errors})

        with get_session() as session:
            with session.begin_transaction() as tx:
                for link in parsed_links:
                    tx.run(
                        """
                        MATCH (p:Project {projectName: $pname})
                        MERGE (t:Team {teamName: $tname})
                        ON CREATE SET t._created = true
                        WITH t, p
                        OPTIONAL MATCH (t)-[oldProj:BELONGS_TO_PROJECT]->(:Project)
                        FOREACH (_ IN CASE WHEN oldProj IS NULL THEN [1] ELSE [] END |
                          MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
                        )
                        REMOVE t._created
                        WITH t
                        MATCH (s:Student {studentID: $sid})
                        OPTIONAL MATCH (s)-[at:ASSIGNED_TO]->(:Team)
                        DELETE at
                        WITH t, s
                        OPTIONAL MATCH (:Team)-[hm:HAS_MEMBER]->(s)
                        DELETE hm
                        WITH t, s
                        OPTIONAL MATCH (s)-[har:HAS_ASSIGNED_ROLE]->(:Role)
                        DELETE har
                        WITH t, s
                        MERGE (t)-[:HAS_MEMBER]->(s)
                        MERGE (s)-[:ASSIGNED_TO]->(t)
                        """,
                        {"pname": link["projectName"], "tname": link["teamName"], "sid": link["studentID"]},
                    ).consume()
                    if link["assignedRole"]:
                        tx.run(
                            """
                            MATCH (s:Student {studentID: $sid}), (r:Role {name: $role})
                            MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)
                            """,
                            {"sid": link["studentID"], "role": link["assignedRole"]},
                        ).consume()
                derive_all(tx)
                tx.commit()
        return {"imported": len(parsed_links), "kind": "teams"}

    elif kind == "requirements":
        required_cols = {"role", "requiredCapacity"}
        missing_cols = required_cols - set(reader.fieldnames)
        if missing_cols:
            raise HTTPException(
                status_code=400,
                detail={"message": f"Missing required columns: {sorted(missing_cols)}", "errors": []},
            )
        reqs: list[dict[str, Any]] = []
        seen_roles: set[str] = set()
        for idx, row in enumerate(rows, start=2):
            role = (row.get("role") or "").strip()
            cap_raw = (row.get("requiredCapacity") or "").strip()
            if role not in valid_roles:
                errors.append({"row": idx, "field": "role", "message": f"Invalid role '{role}'"})
            elif role in seen_roles:
                errors.append({"row": idx, "field": "role", "message": f"Duplicate role '{role}'"})
            seen_roles.add(role)
            try:
                cap = int(cap_raw)
                if cap < 1:
                    raise ValueError()
            except ValueError:
                cap = 0
                errors.append({"row": idx, "field": "requiredCapacity", "message": f"Capacity must be positive integer, got '{cap_raw}'"})
            reqs.append({"role": role, "requiredCapacity": cap})

        if errors:
            raise HTTPException(status_code=400, detail={"message": "CSV validation failed; no rows imported.", "errors": errors})

        target_proj = project_name
        if not target_proj:
            projects = get_projects()
            target_proj = projects[0]["projectName"] if projects else "KBSE Final Project"
        update_project_requirements(
            ProjectRequirementsUpdate(
                projectName=target_proj,
                requirements=[{"role": r["role"], "requiredCapacity": r["requiredCapacity"]} for r in reqs],
            )
        )
        return {"imported": len(reqs), "kind": "requirements"}

    else:
        raise HTTPException(status_code=404, detail=f"Unknown CSV kind '{kind}'")


# ---------------------------------------------------------------------------
# Tier 1: What-If Simulator (explicit Neo4j transaction + ROLLBACK)
# ---------------------------------------------------------------------------

def _apply_whatif_change(
    tx: Transaction, ch: WhatIfChange, valid_roles: set[str], default_project: str | None
) -> None:
    target_proj = ch.projectName or default_project

    if ch.type == "move_student":
        if not ch.studentID:
            raise HTTPException(status_code=400, detail="move_student requires studentID")
        st = query_records(tx, "MATCH (s:Student {studentID: $sid}) RETURN s.studentID AS id", {"sid": ch.studentID})
        if not st:
            raise HTTPException(status_code=404, detail=f"Student '{ch.studentID}' not found")
        tx.run(
            """
            MATCH (s:Student {studentID: $sid})
            OPTIONAL MATCH (s)-[at:ASSIGNED_TO]->(:Team)
            DELETE at
            WITH s
            OPTIONAL MATCH (:Team)-[hm:HAS_MEMBER]->(s)
            DELETE hm
            WITH s
            OPTIONAL MATCH (s)-[har:HAS_ASSIGNED_ROLE]->(:Role)
            DELETE har
            """,
            {"sid": ch.studentID},
        ).consume()
        if ch.targetTeamName:
            tm = query_records(tx, "MATCH (t:Team {teamName: $t}) RETURN t.teamName AS name", {"t": ch.targetTeamName})
            if not tm:
                raise HTTPException(status_code=404, detail=f"Team '{ch.targetTeamName}' not found")
            tx.run(
                """
                MATCH (s:Student {studentID: $sid}), (t:Team {teamName: $t})
                MERGE (t)-[:HAS_MEMBER]->(s)
                MERGE (s)-[:ASSIGNED_TO]->(t)
                """,
                {"sid": ch.studentID, "t": ch.targetTeamName},
            ).consume()
            if ch.assignedRole:
                tx.run(
                    "MATCH (s:Student {studentID: $sid}), (r:Role {name: $role}) MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)",
                    {"sid": ch.studentID, "role": ch.assignedRole},
                ).consume()

    elif ch.type == "change_ranks":
        if not ch.studentID or not ch.ranks:
            raise HTTPException(status_code=400, detail="change_ranks requires studentID and ranks")
        _validate_ranks([(r.rank, r.role) for r in ch.ranks], valid_roles)
        tx.run(
            """
            MATCH (s:Student {studentID: $sid})
            OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(p:InterestPreference)
            DETACH DELETE p
            """,
            {"sid": ch.studentID},
        ).consume()
        for rk in ch.ranks:
            tx.run(
                """
                MATCH (s:Student {studentID: $sid}), (r:Role {name: $role})
                CREATE (pref:InterestPreference {prefID: $pid, hasRank: $rank})
                CREATE (s)-[:HAS_PREFERENCE]->(pref)
                CREATE (pref)-[:PREFERS_FIELD]->(r)
                """,
                {
                    "sid": ch.studentID,
                    "role": rk.role,
                    "pid": f"{ch.studentID}_WHATIF_P{rk.rank}",
                    "rank": int(rk.rank),
                },
            ).consume()

    elif ch.type == "add_role":
        if not ch.role or not ch.requiredCapacity:
            raise HTTPException(status_code=400, detail="add_role requires role and requiredCapacity")
        if ch.role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Unknown role '{ch.role}'")
        if not target_proj:
            raise HTTPException(status_code=400, detail="No target project specified")
        tx.run(
            """
            MATCH (p:Project {projectName: $pname}), (r:Role {name: $role})
            MERGE (p)-[rr:REQUIRES_ROLE]->(r)
            SET rr.requiredCapacity = $cap
            """,
            {"pname": target_proj, "role": ch.role, "cap": int(ch.requiredCapacity)},
        ).consume()

    elif ch.type == "remove_role":
        if not ch.role:
            raise HTTPException(status_code=400, detail="remove_role requires role")
        if not target_proj:
            raise HTTPException(status_code=400, detail="No target project specified")
        tx.run(
            """
            MATCH (p:Project {projectName: $pname})-[rr:REQUIRES_ROLE]->(r:Role {name: $role})
            DELETE rr
            """,
            {"pname": target_proj, "role": ch.role},
        ).consume()

    elif ch.type == "change_capacity":
        if not ch.role or not ch.requiredCapacity:
            raise HTTPException(status_code=400, detail="change_capacity requires role and requiredCapacity")
        if not target_proj:
            raise HTTPException(status_code=400, detail="No target project specified")
        tx.run(
            """
            MATCH (p:Project {projectName: $pname})-[rr:REQUIRES_ROLE]->(r:Role {name: $role})
            SET rr.requiredCapacity = $cap
            """,
            {"pname": target_proj, "role": ch.role, "cap": int(ch.requiredCapacity)},
        ).consume()


def simulate_what_if(
    changes: list[WhatIfChange], project_name: str | None = None
) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    projects = get_projects()
    default_proj = project_name or (projects[0]["projectName"] if projects else None)

    with get_session() as session:
        before_teams = get_team_assessment(session, project_name=project_name)
        before_students = get_student_recommendations(session, project_name=project_name)

        tx = session.begin_transaction()
        try:
            for ch in changes:
                _apply_whatif_change(tx, ch, valid_roles, default_proj)
            derive_all(tx)
            after_teams = get_team_assessment(tx, project_name=project_name)
            after_students = get_student_recommendations(tx, project_name=project_name)
        finally:
            tx.rollback()

        after_rollback_teams = get_team_assessment(session, project_name=project_name)

    before_map = {t["teamName"]: t for t in before_teams}
    after_map = {t["teamName"]: t for t in after_teams}
    all_names = sorted(set(before_map) | set(after_map))

    diff = []
    for name in all_names:
        b = before_map.get(name)
        a = after_map.get(name)
        b_cls = set(b["classifications"]) if b else set()
        a_cls = set(a["classifications"]) if a else set()
        diff.append({
            "teamName": name,
            "projectName": (a or b)["projectName"],
            "beforeScore": b["compatibilityScore"] if b else 0,
            "afterScore": a["compatibilityScore"] if a else 0,
            "beforeClassifications": b["classifications"] if b else [],
            "afterClassifications": a["classifications"] if a else [],
            "addedClassifications": sorted(a_cls - b_cls),
            "removedClassifications": sorted(b_cls - a_cls),
            "beforeNeedsRole": b["needsRole"] if b else [],
            "afterNeedsRole": a["needsRole"] if a else [],
            "beforeExplanations": b["explanations"] if b else [],
            "afterExplanations": a["explanations"] if a else [],
            "beforeReasoningTrace": b["reasoningTrace"] if b else "",
            "afterReasoningTrace": a["reasoningTrace"] if a else "",
            "afterRoleDistribution": a["roleDistribution"] if a else [],
        })

    return {
        "beforeTeams": before_teams,
        "afterTeams": after_teams,
        "diff": diff,
        "afterStudents": after_students,
        "beforeStudents": before_students,
        "rolledBack": True,
        "verifiedUnchanged": before_teams == after_rollback_teams,
    }


# ---------------------------------------------------------------------------
# Tier 1: Auto Team Formation (scipy linear_sum_assignment + Neo4j assessment)
# ---------------------------------------------------------------------------

def _evaluate_team_assignments_in_tx(
    tx: Transaction,
    proj_name: str,
    team_defs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    for tdef in team_defs:
        tx.run(
            """
            MATCH (p:Project {projectName: $pname})
            CREATE (t:Team {teamName: $tname})
            MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
            """,
            {"pname": proj_name, "tname": tdef["teamName"]},
        ).consume()
        for m in tdef["members"]:
            tx.run(
                """
                MATCH (t:Team {teamName: $tname}), (s:Student {studentID: $sid}), (r:Role {name: $role})
                MERGE (t)-[:HAS_MEMBER]->(s)
                MERGE (s)-[:ASSIGNED_TO]->(t)
                MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)
                """,
                {"tname": tdef["teamName"], "sid": m["studentID"], "role": m["assignedRole"]},
            ).consume()
    derive_all(tx)
    all_assessments = get_team_assessment(tx, project_name=proj_name)
    generated_names = {t["teamName"] for t in team_defs}
    return [t for t in all_assessments if t["teamName"] in generated_names]


def preview_auto_generate(
    project_name: str | None = None, include_baseline: bool = True, seed: int = 42
) -> dict[str, Any]:
    proj = get_project_info(project_name)
    if not proj["projectName"] or not proj["requirements"]:
        raise HTTPException(
            status_code=400,
            detail="Project requirements must be defined before auto-generating teams.",
        )

    team_size = proj["teamSize"]
    role_slots_single: list[str] = []
    for req in proj["requirements"]:
        role_slots_single.extend([req["role"]] * int(req["requiredCapacity"]))

    with get_session() as session:
        unassigned_rows = query_records(
            session,
            """
            MATCH (s:Student)
            WHERE NOT EXISTS { (s)-[:ASSIGNED_TO]->(:Team) }
            OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(p:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
            WITH s, p, r ORDER BY p.hasRank ASC
            RETURN s.studentID AS studentID,
                   s.studentName AS studentName,
                   collect(CASE WHEN p IS NOT NULL THEN {rank: p.hasRank, role: r.name} END) AS ranksRaw
            ORDER BY s.studentID
            """,
        )
        existing_teams = {
            r["name"] for r in query_records(session, "MATCH (t:Team) RETURN t.teamName AS name")
        }

    unassigned = [
        {
            "studentID": r["studentID"],
            "studentName": r["studentName"],
            "rankMap": {rk["role"]: rk["rank"] for rk in r["ranksRaw"] if rk is not None},
        }
        for r in unassigned_rows
    ]

    num_teams = len(unassigned) // team_size if team_size > 0 else 0
    if num_teams == 0:
        return {
            "projectName": proj["projectName"],
            "teamSize": team_size,
            "unassignedCount": len(unassigned),
            "numTeamsGenerated": 0,
            "optimizedTeams": [],
            "optimizedAssessments": [],
            "optimizedMetrics": {
                "clashes": 0,
                "missingRoles": 0,
                "averageRank": 0,
                "diverseTeams": 0,
                "balancedTeams": 0,
            },
            "randomBaseline": None,
            "leftoverStudents": [
                {"studentID": s["studentID"], "studentName": s["studentName"]} for s in unassigned
            ],
            "message": f"Need at least {team_size} unassigned students for {proj['projectName']} to form 1 full team (currently {len(unassigned)}).",
        }

    def next_team_names(prefix: str, count: int) -> list[str]:
        names: list[str] = []
        idx = 1
        while len(names) < count:
            candidate = f"{prefix} {idx}"
            if candidate not in existing_teams:
                names.append(candidate)
            idx += 1
        return names

    opt_names = next_team_names("Auto Team", num_teams)
    all_slots = role_slots_single * num_teams
    unranked_penalty = 1000.0
    cost_matrix = np.zeros((len(unassigned), len(all_slots)), dtype=float)
    for i, st in enumerate(unassigned):
        for j, role in enumerate(all_slots):
            cost_matrix[i, j] = float(st["rankMap"].get(role, unranked_penalty))

    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    opt_teams: list[dict[str, Any]] = [
        {"teamName": opt_names[t_idx], "members": []} for t_idx in range(num_teams)
    ]
    assigned_sids: set[str] = set()
    opt_ranks: list[float] = []
    for r_i, c_j in zip(row_ind, col_ind):
        st = unassigned[r_i]
        role = all_slots[c_j]
        team_idx = c_j // team_size
        rk = st["rankMap"].get(role)
        opt_ranks.append(float(rk) if rk is not None else unranked_penalty)
        assigned_sids.add(st["studentID"])
        opt_teams[team_idx]["members"].append({
            "studentID": st["studentID"],
            "studentName": st["studentName"],
            "assignedRole": role,
            "preferenceRank": rk,
            "explanation": (
                f"{st['studentName']} assigned to {role} (Preference Rank #{rk}) for {proj['projectName']} via minimum-total-rank optimization."
                if rk is not None
                else f"{st['studentName']} assigned to {role} (unranked fallback) to fill required slot."
            ),
        })

    leftovers = [
        {"studentID": s["studentID"], "studentName": s["studentName"]}
        for s in unassigned
        if s["studentID"] not in assigned_sids
    ]

    with get_session() as session:
        tx = session.begin_transaction()
        try:
            opt_assessments = _evaluate_team_assignments_in_tx(tx, proj["projectName"], opt_teams)
        finally:
            tx.rollback()

    def summarize_metrics(assessments: list[dict[str, Any]], ranks_list: list[float]) -> dict[str, Any]:
        return {
            "clashes": sum(1 for a in assessments if "TeamWithInterestClash" in a["classifications"]),
            "missingRoles": sum(len(a["needsRole"]) for a in assessments),
            "diverseTeams": sum(1 for a in assessments if "DiverseTeam" in a["classifications"]),
            "balancedTeams": sum(1 for a in assessments if "BalancedTeam" in a["classifications"]),
            "averageRank": round(sum(ranks_list) / len(ranks_list), 2) if ranks_list else 0.0,
        }

    baseline_data = None
    if include_baseline:
        rng = random.Random(seed)
        shuffled = list(unassigned)
        rng.shuffle(shuffled)
        chosen = shuffled[: num_teams * team_size]
        rand_names = next_team_names("Random Team", num_teams)
        rand_teams: list[dict[str, Any]] = [
            {"teamName": rand_names[t_idx], "members": []} for t_idx in range(num_teams)
        ]
        rand_ranks: list[float] = []
        for idx_s, st in enumerate(chosen):
            t_idx = idx_s // team_size
            slot_idx = idx_s % team_size
            role = role_slots_single[slot_idx]
            rk = st["rankMap"].get(role)
            rand_ranks.append(float(rk) if rk is not None else unranked_penalty)
            rand_teams[t_idx]["members"].append({
                "studentID": st["studentID"],
                "studentName": st["studentName"],
                "assignedRole": role,
                "preferenceRank": rk,
            })

        with get_session() as session:
            tx = session.begin_transaction()
            try:
                rand_assessments = _evaluate_team_assignments_in_tx(tx, proj["projectName"], rand_teams)
            finally:
                tx.rollback()

        baseline_data = {
            "teams": rand_teams,
            "assessments": rand_assessments,
            "metrics": summarize_metrics(rand_assessments, rand_ranks),
        }

    return {
        "projectName": proj["projectName"],
        "teamSize": team_size,
        "unassignedCount": len(unassigned),
        "numTeamsGenerated": num_teams,
        "optimizedTeams": opt_teams,
        "optimizedAssessments": opt_assessments,
        "optimizedMetrics": summarize_metrics(opt_assessments, opt_ranks),
        "randomBaseline": baseline_data,
        "leftoverStudents": leftovers,
    }


def apply_auto_generate(payload: AutoGenerateApplyRequest) -> dict[str, Any]:
    proj = get_project_info(payload.projectName)
    with get_session() as session:
        with session.begin_transaction() as tx:
            for t in payload.teams:
                existing = query_records(
                    tx, "MATCH (tm:Team {teamName: $t}) RETURN tm.teamName AS name", {"t": t.teamName}
                )
                if existing:
                    raise HTTPException(status_code=409, detail=f"Team '{t.teamName}' already exists")
                tx.run(
                    """
                    MATCH (p:Project {projectName: $pname})
                    CREATE (tm:Team {teamName: $tname})
                    MERGE (tm)-[:BELONGS_TO_PROJECT]->(p)
                    """,
                    {"pname": proj["projectName"], "tname": t.teamName},
                ).consume()
                for m in t.members:
                    tx.run(
                        """
                        MATCH (tm:Team {teamName: $tname}), (s:Student {studentID: $sid}), (r:Role {name: $role})
                        OPTIONAL MATCH (s)-[at:ASSIGNED_TO]->(:Team)
                        DELETE at
                        WITH tm, s, r
                        OPTIONAL MATCH (:Team)-[hm:HAS_MEMBER]->(s)
                        DELETE hm
                        WITH tm, s, r
                        OPTIONAL MATCH (s)-[har:HAS_ASSIGNED_ROLE]->(:Role)
                        DELETE har
                        WITH tm, s, r
                        MERGE (tm)-[:HAS_MEMBER]->(s)
                        MERGE (s)-[:ASSIGNED_TO]->(tm)
                        MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r)
                        """,
                        {"tname": t.teamName, "sid": m.studentID, "role": m.assignedRole},
                    ).consume()
            derive_all(tx)
            tx.commit()
    return get_dashboard(project_name=proj["projectName"])


# ---------------------------------------------------------------------------
# Tier 1: Mixed-State Completion & Cross-Team Swap Suggestions + Graph Explorer
# ---------------------------------------------------------------------------

def get_suggestions(project_name: str | None = None) -> dict[str, Any]:
    params = {"projectName": project_name or None}
    with get_session() as session:
        mixed = query_records(session, cq.QUERY_MIXED_STATE_SUGGESTIONS, params)
        swaps = query_records(session, cq.QUERY_CROSS_TEAM_SWAPS, params)

    for item in mixed:
        item["whatIfChanges"] = [
            {
                "type": "move_student",
                "studentID": item["studentID"],
                "targetTeamName": item["targetTeam"],
                "assignedRole": item["neededRole"],
            }
        ]

    for sw in swaps:
        sw["whatIfChanges"] = [
            {
                "type": "move_student",
                "studentID": sw["moveOutStudentID"],
                "targetTeamName": sw["partnerTeam"],
            },
            {
                "type": "move_student",
                "studentID": sw["moveInStudentID"],
                "targetTeamName": sw["clashingTeam"],
            },
        ]

    return {
        "mixedStateMatches": mixed,
        "crossTeamSwaps": swaps,
    }


def get_graph_data(
    project_name: str | None = None,
    team_name: str | None = None,
    student_id: str | None = None,
) -> dict[str, Any]:
    with get_session() as session:
        rows = query_records(
            session,
            cq.QUERY_GRAPH_DATA,
            {
                "projectName": project_name or None,
                "teamName": team_name or None,
                "studentID": student_id or None,
            },
        )
    if not rows:
        return {"nodes": [], "edges": []}
    seen_nodes: dict[str, dict[str, Any]] = {}
    for n in rows[0].get("nodes") or []:
        nid = str(n.get("id") or "")
        if nid and nid not in seen_nodes:
            seen_nodes[nid] = n
    seen_edges: dict[str, dict[str, Any]] = {}
    for e in rows[0].get("edgesRaw") or []:
        eid = str(e.get("id") or "")
        src = str(e.get("source") or "")
        tgt = str(e.get("target") or "")
        if eid and eid not in seen_edges and src in seen_nodes and tgt in seen_nodes:
            seen_edges[eid] = e
    return {"nodes": list(seen_nodes.values()), "edges": list(seen_edges.values())}


# ---------------------------------------------------------------------------
# Tier 2: Parity Check (OWL Expected vs Live Neo4j) & Turtle Export
# ---------------------------------------------------------------------------

def get_parity_check() -> dict[str, Any]:
    if not PARITY_PATH.exists():
        raise HTTPException(status_code=500, detail="parity/owl_expected.json is missing")
    expected = json.loads(PARITY_PATH.read_text(encoding="utf-8"))
    teams = {t["teamName"]: t for t in get_team_assessment()}
    students = {s["studentName"]: s for s in get_student_recommendations()}
    is_full_kb = (
        len(students) == 50
        and "Team Green" in teams
        and "Team Yellow" in teams
        and "Team Cobalt" in teams
        and "Team Silver" in teams
    )
    is_section6 = len(students) == 7 and "Team Red" in teams and "Team Blue" in teams

    with get_session() as session:
        suggested_rows = query_records(
            session,
            """
            MATCH (s:Student)-[sg:SUGGESTED_FOR_TEAM]->(t:Team)
            RETURN s.studentName AS studentName, t.teamName AS teamName
            """,
        )
        incompat_rows = query_records(session, cq.QUERY_INCOMPATIBLE_ASSIGNMENTS, {"projectName": None})

    suggested_map: dict[str, set[str]] = {}
    for r in suggested_rows:
        suggested_map.setdefault(r["studentName"], set()).add(r["teamName"])
    incompat_names = {r["student"] for r in incompat_rows}

    rows: list[dict[str, Any]] = []
    for t_exp in expected["teams"]:
        t_name = t_exp["neo4jTeamName"]
        t_act = teams.get(t_name)
        exp_cls = sorted(t_exp["expectedClassifications"])
        act_cls = sorted(t_act["classifications"]) if t_act else []
        rows.append({
            "entity": f"{t_name} (Classifications)",
            "category": t_exp.get("projectName", "Team Classification"),
            "owlExpected": ", ".join(exp_cls),
            "neo4jActual": ", ".join(act_cls) if t_act else "Not in current DB",
            "match": bool(t_act and exp_cls == act_cls),
        })
        exp_needs = sorted(t_exp["expectedNeedsRole"])
        act_needs = sorted(t_act["needsRole"]) if t_act else []
        rows.append({
            "entity": f"{t_name} (needsRole)",
            "category": "Derived Missing Role",
            "owlExpected": ", ".join(exp_needs) or "None",
            "neo4jActual": (", ".join(act_needs) or "None") if t_act else "Not in current DB",
            "match": bool(t_act and exp_needs == act_needs),
        })

    for s_exp in expected["students"]:
        s_name = s_exp["studentName"]
        s_act = students.get(s_name)
        rows.append({
            "entity": f"{s_name} (Primary / Recommended)",
            "category": "SWRL RecommendPrimaryRole",
            "owlExpected": s_exp["expectedPrimaryRole"],
            "neo4jActual": (s_act["primaryRole"] or "None") if s_act else "Not in current DB",
            "match": bool(s_act and s_act["primaryRole"] == s_exp["expectedPrimaryRole"]),
        })
        rows.append({
            "entity": f"{s_name} (Alternative Rank 2)",
            "category": "SWRL IdentifyAlternativeRole",
            "owlExpected": s_exp["expectedAlternativeRole"],
            "neo4jActual": (", ".join(s_act["alternativeRoles"]) or "None") if s_act else "Not in current DB",
            "match": bool(s_act and s_exp["expectedAlternativeRole"] in s_act["alternativeRoles"]),
        })
        if s_exp.get("expectedIncompatible") is True:
            rows.append({
                "entity": f"{s_name} (HighlyIncompatibleAssignment)",
                "category": "SWRL DetectIncompatibleAssignment",
                "owlExpected": "HighlyIncompatibleAssignment",
                "neo4jActual": (
                    "HighlyIncompatibleAssignment"
                    if s_name in incompat_names
                    else ("Compatible / Not Assigned" if s_act else "Not in current DB")
                ),
                "match": bool(s_act and s_name in incompat_names),
            })
        if s_exp.get("expectedSuggestedForTeam"):
            act_sug = sorted(suggested_map.get(s_name, set()))
            exp_sug = sorted(s_exp["expectedSuggestedForTeam"])
            rows.append({
                "entity": f"{s_name} (suggestedForTeam)",
                "category": "SWRL SuggestUnassignedForTeam",
                "owlExpected": ", ".join(exp_sug),
                "neo4jActual": (", ".join(act_sug) or "None") if s_act else "Not in current DB",
                "match": bool(s_act and set(exp_sug).issubset(set(act_sug))),
            })

    # Explicit structural parity row documenting OWL's fixed 3-role axioms vs Neo4j's dynamic ProjectRequirement
    if expected.get("structuralRow"):
        sr = expected["structuralRow"]
        rows.append({
            "entity": sr["entity"],
            "category": sr["category"],
            "owlExpected": sr["owlExpected"],
            "neo4jActual": sr["neo4jActual"],
            "match": False,
        })

    return {
        "note": expected["note"],
        "knownDifferences": expected["knownDifferences"],
        "isFullKbLoaded": is_full_kb,
        "isSection6Loaded": is_section6,
        "rows": rows,
        "matchCount": sum(1 for r in rows if r["match"]),
        "totalCount": len(rows),
    }


def _ttl_id(raw: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in raw.replace(" ", "_"))


def export_turtle() -> str:
    teams = get_team_assessment()
    students = get_student_recommendations()
    projects = get_projects()

    lines = [
        f"@prefix : <{OWL_NS}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
        f"<{OWL_NS[:-1]}> a owl:Ontology .",
        "",
    ]

    for proj in projects:
        p_id = _ttl_id(f"Project_{proj['projectName']}")
        lines.append(f":{p_id} a :Project ;")
        lines.append(f'    :projectName "{proj["projectName"]}"^^xsd:string ;')
        for r in proj["requirements"]:
            lines.append(f"    :requiresRole :{r['role']}_Role ;")
        lines[-1] = lines[-1][:-1] + "."
        lines.append("")

    for t in teams:
        t_id = _ttl_id(t["teamName"])
        lines.append(f":{t_id} a :Team ;")
        lines.append(f'    :teamName "{t["teamName"]}"^^xsd:string ;')
        if t.get("projectName"):
            lines.append(f'    :belongsToProject :{_ttl_id("Project_" + t["projectName"])} ;')
        for nr in t["needsRole"]:
            lines.append(f"    :needsRole :{nr}_Role ;")
        for m in t["members"]:
            lines.append(f"    :hasMember :{_ttl_id(m['studentName'])} ;")
        lines[-1] = lines[-1][:-1] + "."
        lines.append("")

    for st in students:
        s_id = _ttl_id(st["studentName"])
        cls = " :Student, :UnassignedStudent" if st["isUnassigned"] else " :Student"
        lines.append(f":{s_id} a{cls} ;")
        lines.append(f'    :studentID "{st["studentID"]}"^^xsd:string ;')
        lines.append(f'    :studentName "{st["studentName"]}"^^xsd:string ;')
        if st["teamName"]:
            lines.append(f'    :assignedTo :{_ttl_id(st["teamName"])} ;')
        if st["assignedRole"]:
            lines.append(f'    :hasAssignedRole :{st["assignedRole"]}_Role ;')
        for rk in st["ranks"]:
            pref_id = f"{s_id}_Pref{rk['rank']}"
            lines.append(f"    :hasPreference :{pref_id} ;")
        lines[-1] = lines[-1][:-1] + "."
        lines.append("")
        for rk in st["ranks"]:
            pref_id = f"{s_id}_Pref{rk['rank']}"
            lines.append(f":{pref_id} a :InterestPreference ;")
            lines.append(f"    :prefersField :{rk['role']}_Role ;")
            lines.append(f'    :hasRank "{rk["rank"]}"^^xsd:integer .')
            lines.append("")

    return "\n".join(lines)
