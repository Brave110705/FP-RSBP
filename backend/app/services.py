import csv
import io
import json
import random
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
    ProjectRequirementsUpdate,
    StudentCreate,
    StudentUpdate,
    TeamAssignIn,
    TeamCreate,
    WhatIfChange,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = REPO_ROOT / "neo4j" / "01_schema.cypher"
SEED_SECTION6_PATH = REPO_ROOT / "neo4j" / "02_seed_data.cypher"
PARITY_PATH = REPO_ROOT / "parity" / "owl_expected.json"
OWL_NS = "http://www.semanticweb.org/its/kbse/team-compatibility#"


def derive_all(tx: ManagedTransaction | Transaction) -> None:
    """Derive HAS_PRIMARY_INTEREST, IS_RECOMMENDED_FOR, HAS_ALTERNATIVE_ROLE, NEEDS_ROLE, and SUGGESTED_FOR_TEAM in Cypher."""
    for stmt in cq.DERIVE_PREFERENCE_LINKS:
        tx.run(stmt).consume()
    for stmt in cq.DERIVE_NEEDS_AND_SUGGESTIONS:
        tx.run(stmt).consume()


def _apply_schema(tx: Transaction) -> None:
    run_statements(tx, SCHEMA_PATH.read_text(encoding="utf-8"))
    for stmt in cq.EXTRA_SCHEMA_STATEMENTS:
        tx.run(stmt).consume()


def load_section6_dataset() -> dict[str, Any]:
    with get_session() as session:
        # Schema statements must run in their own transaction (auto-commit / schema tx)
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
        session.execute_write(lambda tx: _apply_schema(tx))
        with session.begin_transaction() as tx:
            run_statements(tx, SEED_SECTION6_PATH.read_text(encoding="utf-8"))
            derive_all(tx)
            tx.commit()
    return get_dashboard()


def load_extended_dataset() -> dict[str, Any]:
    with get_session() as session:
        with session.begin_transaction() as tx:
            tx.run(cq.RESET_DB).consume()
            tx.commit()
        session.execute_write(lambda tx: _apply_schema(tx))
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


def get_project_info() -> dict[str, Any]:
    with get_session() as session:
        rows = query_records(
            session,
            """
            MATCH (p:Project)
            OPTIONAL MATCH (p)-[req:REQUIRES_ROLE]->(r:Role)
            WITH p, r, req
            ORDER BY r.name
            RETURN p.projectName AS projectName,
                   collect(CASE WHEN r IS NOT NULL THEN {
                     role: r.name,
                     label: r.label,
                     requiredCapacity: req.requiredCapacity
                   } END) AS requirementsRaw
            LIMIT 1
            """,
        )
        if not rows:
            return {"projectName": None, "requirements": [], "teamSize": 0}
        row = rows[0]
        reqs = [r for r in row["requirementsRaw"] if r is not None]
        return {
            "projectName": row["projectName"],
            "requirements": reqs,
            "teamSize": sum(int(r["requiredCapacity"]) for r in reqs),
        }


def get_team_assessment(runner: Any | None = None) -> list[dict[str, Any]]:
    if runner is not None:
        return query_records(runner, cq.QUERY_TEAM_ASSESSMENT)
    with get_session() as session:
        return query_records(session, cq.QUERY_TEAM_ASSESSMENT)


def get_student_recommendations(runner: Any | None = None) -> list[dict[str, Any]]:
    if runner is not None:
        return query_records(runner, cq.QUERY_STUDENT_RECOMMENDATIONS)
    with get_session() as session:
        return query_records(session, cq.QUERY_STUDENT_RECOMMENDATIONS)


def get_dashboard() -> dict[str, Any]:
    with get_session() as session:
        summary_rows = query_records(session, cq.QUERY_DASHBOARD_SUMMARY)
        summary = summary_rows[0] if summary_rows else {
            "totalStudents": 0,
            "unassignedStudents": 0,
            "incompatibleAssignments": 0,
            "totalTeams": 0,
            "projectName": None,
        }
        teams = query_records(session, cq.QUERY_TEAM_ASSESSMENT)
        proj = get_project_info()

    cls_counts = {
        "DiverseTeam": 0,
        "BalancedTeam": 0,
        "TeamWithInterestClash": 0,
        "TeamWithMissingRole": 0,
        "Understaffed": 0,
        "HighlyIncompatibleAssignment": summary["incompatibleAssignments"],
    }
    for t in teams:
        for c in t["classifications"]:
            if c in cls_counts:
                cls_counts[c] += 1
        if t.get("isUnderstaffed"):
            cls_counts["Understaffed"] += 1

    return {
        "isEmpty": summary["totalStudents"] == 0 and summary["totalTeams"] == 0,
        "totalStudents": summary["totalStudents"],
        "unassignedStudents": summary["unassignedStudents"],
        "totalTeams": summary["totalTeams"],
        "projectName": summary["projectName"],
        "teamSize": proj["teamSize"],
        "requirements": proj["requirements"],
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

    # Clear old preferences, skills, experiences, team links, assigned role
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
        if sk["name"].strip():
            tx.run(
                """
                MATCH (s:Student {studentID: $sid})
                MERGE (sk:Skill {name: $sname})
                MERGE (s)-[hs:HAS_SKILL]->(sk)
                SET hs.proficiencyLevel = $lvl
                """,
                {
                    "sid": student_id,
                    "sname": sk["name"].strip(),
                    "lvl": sk.get("proficiencyLevel", "Intermediate"),
                },
            ).consume()

    for ex in experiences:
        if ex.strip():
            tx.run(
                """
                MATCH (s:Student {studentID: $sid})
                MERGE (e:Experience {name: $ename})
                MERGE (s)-[:HAS_EXPERIENCE]->(e)
                """,
                {"sid": student_id, "ename": ex.strip()},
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
            if payload.projectName:
                tx.run(
                    """
                    MERGE (p:Project {projectName: $pname})
                    CREATE (t:Team {teamName: $tname})
                    MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
                    """,
                    {"pname": payload.projectName, "tname": team_name},
                ).consume()
            else:
                proj = query_records(
                    tx, "MATCH (p:Project) RETURN p.projectName AS pname LIMIT 1"
                )
                if not proj:
                    raise HTTPException(
                        status_code=400,
                        detail="No Project exists yet. Configure project requirements or load a dataset first.",
                    )
                tx.run(
                    """
                    MATCH (p:Project {projectName: $pname})
                    CREATE (t:Team {teamName: $tname})
                    MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
                    """,
                    {"pname": proj[0]["pname"], "tname": team_name},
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


def update_project_requirements(payload: ProjectRequirementsUpdate) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    seen: set[str] = set()
    for req in payload.requirements:
        if req.role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Unknown role '{req.role}'")
        if req.role in seen:
            raise HTTPException(status_code=400, detail=f"Duplicate role '{req.role}' in requirements")
        seen.add(req.role)

    with get_session() as session:
        session.execute_write(lambda tx: _apply_schema(tx))
        with session.begin_transaction() as tx:
            proj = query_records(tx, "MATCH (p:Project) RETURN p.projectName AS pname LIMIT 1")
            target_name = payload.projectName or (proj[0]["pname"] if proj else "KBSE Final Project")
            if proj:
                old_name = proj[0]["pname"]
                tx.run(
                    """
                    MATCH (p:Project {projectName: $old})
                    SET p.projectName = $new
                    WITH p
                    OPTIONAL MATCH (p)-[r:REQUIRES_ROLE]->(:Role)
                    DELETE r
                    """,
                    {"old": old_name, "new": target_name},
                ).consume()
            else:
                tx.run(
                    "MERGE (p:Project {projectName: $new})",
                    {"new": target_name},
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
    return get_project_info()


# ---------------------------------------------------------------------------
# CSV Import & Sample Downloads (atomic, strict per-row validation)
# ---------------------------------------------------------------------------

def import_csv(kind: str, content: str) -> dict[str, Any]:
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
            for r_num in (1, 2, 3, 4):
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
                    if ":" in item:
                        sk_name, sk_lvl = item.split(":", 1)
                        skills_list.append({"name": sk_name.strip(), "proficiencyLevel": sk_lvl.strip() or "Intermediate"})
                    else:
                        skills_list.append({"name": item, "proficiencyLevel": "Intermediate"})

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
            session.execute_write(lambda tx: _apply_schema(tx))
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
            proj_rows = query_records(session, "MATCH (p:Project) RETURN p.projectName AS pname LIMIT 1")
            if not proj_rows:
                raise HTTPException(
                    status_code=400,
                    detail={"message": "No Project exists yet. Import requirements or load a dataset first.", "errors": []},
                )
            proj_name = proj_rows[0]["pname"]

        parsed_links: list[dict[str, Any]] = []
        seen_students: set[str] = set()
        for idx, row in enumerate(rows, start=2):
            tname = (row.get("teamName") or "").strip()
            sid = (row.get("studentID") or "").strip()
            arole = (row.get("assignedRole") or "").strip() or None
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
            parsed_links.append({"teamName": tname, "studentID": sid, "assignedRole": arole})

        if errors:
            raise HTTPException(status_code=400, detail={"message": "CSV validation failed; no rows imported.", "errors": errors})

        with get_session() as session:
            with session.begin_transaction() as tx:
                for link in parsed_links:
                    tx.run(
                        """
                        MATCH (p:Project {projectName: $pname})
                        MERGE (t:Team {teamName: $tname})
                        MERGE (t)-[:BELONGS_TO_PROJECT]->(p)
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
                        {"pname": proj_name, "tname": link["teamName"], "sid": link["studentID"]},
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

        update_project_requirements(
            ProjectRequirementsUpdate(
                requirements=[{"role": r["role"], "requiredCapacity": r["requiredCapacity"]} for r in reqs]
            )
        )
        return {"imported": len(reqs), "kind": "requirements"}

    else:
        raise HTTPException(status_code=404, detail=f"Unknown CSV kind '{kind}'")


# ---------------------------------------------------------------------------
# Tier 1: What-If Simulator (explicit Neo4j transaction + ROLLBACK)
# ---------------------------------------------------------------------------

def _apply_whatif_change(tx: Transaction, ch: WhatIfChange, valid_roles: set[str]) -> None:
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
        tx.run(
            """
            MATCH (p:Project), (r:Role {name: $role})
            MERGE (p)-[rr:REQUIRES_ROLE]->(r)
            SET rr.requiredCapacity = $cap
            """,
            {"role": ch.role, "cap": int(ch.requiredCapacity)},
        ).consume()

    elif ch.type == "remove_role":
        if not ch.role:
            raise HTTPException(status_code=400, detail="remove_role requires role")
        tx.run(
            """
            MATCH (p:Project)-[rr:REQUIRES_ROLE]->(r:Role {name: $role})
            DELETE rr
            """,
            {"role": ch.role},
        ).consume()

    elif ch.type == "change_capacity":
        if not ch.role or not ch.requiredCapacity:
            raise HTTPException(status_code=400, detail="change_capacity requires role and requiredCapacity")
        tx.run(
            """
            MATCH (p:Project)-[rr:REQUIRES_ROLE]->(r:Role {name: $role})
            SET rr.requiredCapacity = $cap
            """,
            {"role": ch.role, "cap": int(ch.requiredCapacity)},
        ).consume()


def simulate_what_if(changes: list[WhatIfChange]) -> dict[str, Any]:
    valid_roles = {r["name"] for r in get_roles()}
    with get_session() as session:
        before_teams = get_team_assessment(session)
        before_students = get_student_recommendations(session)

        tx = session.begin_transaction()
        try:
            for ch in changes:
                _apply_whatif_change(tx, ch, valid_roles)
            derive_all(tx)
            after_teams = get_team_assessment(tx)
            after_students = get_student_recommendations(tx)
        finally:
            tx.rollback()

        after_rollback_teams = get_team_assessment(session)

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
            "beforeClassifications": b["classifications"] if b else [],
            "afterClassifications": a["classifications"] if a else [],
            "addedClassifications": sorted(a_cls - b_cls),
            "removedClassifications": sorted(b_cls - a_cls),
            "beforeNeedsRole": b["needsRole"] if b else [],
            "afterNeedsRole": a["needsRole"] if a else [],
            "beforeExplanations": b["explanations"] if b else [],
            "afterExplanations": a["explanations"] if a else [],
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
    all_assessments = get_team_assessment(tx)
    generated_names = {t["teamName"] for t in team_defs}
    return [t for t in all_assessments if t["teamName"] in generated_names]


def preview_auto_generate(include_baseline: bool = True, seed: int = 42) -> dict[str, Any]:
    proj = get_project_info()
    if not proj["projectName"] or not proj["requirements"]:
        raise HTTPException(status_code=400, detail="Project requirements must be defined before auto-generating teams.")

    team_size = proj["teamSize"]
    role_slots_single: list[str] = []
    for req in proj["requirements"]:
        role_slots_single.extend([req["role"]] * int(req["requiredCapacity"]))

    with get_session() as session:
        unassigned_rows = query_records(
            session,
            """
            MATCH (s:Student)
            WHERE NOT (s)-[:ASSIGNED_TO]->(:Team)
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
            "teamSize": team_size,
            "unassignedCount": len(unassigned),
            "numTeamsGenerated": 0,
            "optimizedTeams": [],
            "optimizedAssessments": [],
            "optimizedMetrics": {"clashes": 0, "missingRoles": 0, "averageRank": 0, "diverseTeams": 0, "balancedTeams": 0},
            "randomBaseline": None,
            "leftoverStudents": [
                {"studentID": s["studentID"], "studentName": s["studentName"]} for s in unassigned
            ],
            "message": f"Need at least {team_size} unassigned students to form 1 full team (currently {len(unassigned)}).",
        }

    # Generate unique team names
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
                f"{st['studentName']} assigned to {role} (Preference Rank #{rk}) via minimum-total-rank optimization."
                if rk is not None
                else f"{st['studentName']} assigned to {role} (unranked fallback) to fill required slot."
            ),
        })

    leftovers = [
        {"studentID": s["studentID"], "studentName": s["studentName"]}
        for s in unassigned
        if s["studentID"] not in assigned_sids
    ]

    # Evaluate optimized teams inside an explicit rolled-back Neo4j transaction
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
    proj = get_project_info()
    if not proj["projectName"]:
        raise HTTPException(status_code=400, detail="No active Project found.")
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
    return get_dashboard()


# ---------------------------------------------------------------------------
# Tier 1: Mixed-State Completion & Cross-Team Swap Suggestions + Graph Explorer
# ---------------------------------------------------------------------------

def get_suggestions() -> dict[str, Any]:
    with get_session() as session:
        mixed = query_records(session, cq.QUERY_MIXED_STATE_SUGGESTIONS)
        swaps = query_records(session, cq.QUERY_CROSS_TEAM_SWAPS)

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


def get_graph_data(team_name: str | None = None, student_id: str | None = None) -> dict[str, Any]:
    with get_session() as session:
        rows = query_records(
            session,
            cq.QUERY_GRAPH_DATA,
            {"teamName": team_name or None, "studentID": student_id or None},
        )
    if not rows:
        return {"nodes": [], "edges": []}
    return {"nodes": rows[0]["nodes"], "edges": rows[0]["edgesRaw"]}


# ---------------------------------------------------------------------------
# Tier 2: Parity Check (OWL Expected vs Live Neo4j) & Turtle Export
# ---------------------------------------------------------------------------

def get_parity_check() -> dict[str, Any]:
    if not PARITY_PATH.exists():
        raise HTTPException(status_code=500, detail="parity/owl_expected.json is missing")
    expected = json.loads(PARITY_PATH.read_text(encoding="utf-8"))
    teams = {t["teamName"]: t for t in get_team_assessment()}
    students = {s["studentName"]: s for s in get_student_recommendations()}
    is_section6 = (
        "Team Red" in teams
        and "Team Blue" in teams
        and "Andi" in students
        and "Gita" in students
        and len(students) == 7
    )

    with get_session() as session:
        suggested_rows = query_records(
            session,
            """
            MATCH (s:Student)-[sg:SUGGESTED_FOR_TEAM]->(t:Team)
            RETURN s.studentName AS studentName, t.teamName AS teamName, sg.matchType AS matchType
            """,
        )
    suggested_map: dict[str, list[str]] = {}
    for r in suggested_rows:
        suggested_map.setdefault(r["studentName"], []).append(r["teamName"])

    rows: list[dict[str, Any]] = []
    for t_exp in expected["teams"]:
        t_name = t_exp["neo4jTeamName"]
        t_act = teams.get(t_name)
        exp_cls = sorted(t_exp["expectedClassifications"])
        act_cls = sorted(t_act["classifications"]) if t_act else []
        rows.append({
            "entity": f"{t_name} (Classifications)",
            "category": "Team Classification",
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
        if s_exp.get("expectedSuggestedForTeam"):
            act_sug = sorted(suggested_map.get(s_name, []))
            exp_sug = sorted(s_exp["expectedSuggestedForTeam"])
            rows.append({
                "entity": f"{s_name} (suggestedForTeam)",
                "category": "SWRL SuggestUnassignedForTeam",
                "owlExpected": ", ".join(exp_sug),
                "neo4jActual": (", ".join(act_sug) or "None") if s_act else "Not in current DB",
                "match": bool(s_act and exp_sug == act_sug),
            })

    return {
        "note": expected["note"],
        "knownDifferences": expected["knownDifferences"],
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
    proj = get_project_info()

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

    if proj["projectName"]:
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
        if proj["projectName"]:
            lines.append(f'    :belongsToProject :{_ttl_id("Project_" + proj["projectName"])} ;')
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
