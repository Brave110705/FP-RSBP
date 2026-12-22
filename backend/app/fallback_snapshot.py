"""
Offline Fallback Snapshot Engine for TeamFit KBSE API.

Serves read-only Dashboard, Students, Teams, Suggestions, Graph, Parity,
Turtle export, and non-destructive What-If simulations matching the exact
TeamFit TypeScript/Pydantic contracts whenever Neo4j is unreachable.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from .fallback_data_50 import (
    EXPERIENCES,
    PROJECTS,
    ROLE_LABELS,
    ROLES,
    SKILL_MAP,
    SKILLS,
    STUDENTS,
    TEAMS,
    TECHNICAL_RULES,
)

OWL_NS = "http://www.semanticweb.org/its/kbse/team-compatibility#"


def get_technical_rules() -> dict[str, dict[str, str]]:
    return TECHNICAL_RULES


def _primary_role(st: dict[str, Any]) -> str | None:
    for p in st["preferences"]:
        if p["rank"] == 1:
            return p["role"]
    return None


def _pref_rank(st: dict[str, Any], role: str | None) -> int | None:
    if not role:
        return None
    for p in st["preferences"]:
        if p["role"] == role:
            return p["rank"]
    return None


def _alt_roles(st: dict[str, Any]) -> list[str]:
    return [
        p["role"]
        for p in sorted(st["preferences"], key=lambda x: x["rank"])
        if p["rank"] == 2
    ]


def get_roles() -> list[dict[str, str]]:
    return [{"name": r["name"], "label": r["label"]} for r in ROLES]


def _format_projects(
    projects_src: list[dict[str, Any]], teams_src: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    res: list[dict[str, Any]] = []
    for p in projects_src:
        reqs = [
            {
                "role": r["role"],
                "label": ROLE_LABELS.get(r["role"], r["role"]),
                "requiredCapacity": r["requiredCapacity"],
            }
            for r in p["requiredRoles"]
        ]
        t_cnt = sum(1 for t in teams_src if t["projectName"] == p["projectName"])
        res.append(
            {
                "projectName": p["projectName"],
                "requirements": reqs,
                "teamSize": sum(r["requiredCapacity"] for r in reqs),
                "teamCount": t_cnt,
            }
        )
    return res


def get_projects() -> list[dict[str, Any]]:
    return _format_projects(PROJECTS, TEAMS)


def get_project_info(project_name: str | None = None) -> dict[str, Any]:
    projs = get_projects()
    if project_name:
        for p in projs:
            if p["projectName"] == project_name:
                return p
    return projs[0]


def _compute_tie_breakers(
    projects_src: list[dict[str, Any]],
    teams_src: list[dict[str, Any]],
    students_src: list[dict[str, Any]],
    project_name: str | None = None,
) -> list[dict[str, Any]]:
    proj_map = {p["projectName"]: p for p in projects_src}
    out: list[dict[str, Any]] = []
    for t in teams_src:
        if project_name and t["projectName"] != project_name:
            continue
        proj = proj_map[t["projectName"]]
        mems = [s for s in students_src if s.get("teamName") == t["teamName"]]
        clashing = []
        missing = []
        for req in proj["requiredRoles"]:
            cnt = sum(1 for m in mems if _primary_role(m) == req["role"])
            if cnt > req["requiredCapacity"]:
                clashing.append(req["role"])
            if cnt == 0:
                missing.append(req["role"])
        for clash_role in clashing:
            competing = [m for m in mems if _primary_role(m) == clash_role]
            for miss_role in missing:
                rows = []
                for st in competing:
                    c_sk = [
                        sk
                        for sk in st.get("skills", [])
                        if SKILL_MAP.get(sk["name"], {}).get("supportsRole") == clash_role
                    ]
                    c_avg = (
                        round(sum(x["proficiencyLevel"] for x in c_sk) / len(c_sk), 2)
                        if c_sk
                        else 0.0
                    )
                    m_sk = [
                        sk
                        for sk in st.get("skills", [])
                        if SKILL_MAP.get(sk["name"], {}).get("supportsRole") == miss_role
                    ]
                    m_avg = (
                        round(sum(x["proficiencyLevel"] for x in m_sk) / len(m_sk), 2)
                        if m_sk
                        else 0.0
                    )
                    m_rank = _pref_rank(st, miss_role)
                    if m_rank == 2 and m_avg >= 3.0:
                        rec = "Recommended to Pivot (Rank 2 + Strong Skill)"
                    elif m_rank == 2:
                        rec = "Viable Pivot (Rank 2 Preference)"
                    elif m_avg >= 3.5:
                        rec = "Skill-Capable Fallback (Low Preference)"
                    else:
                        rec = "Keep in Clashing Role"
                    rows.append(
                        {
                            "team": t["teamName"],
                            "project": t["projectName"],
                            "clashingRole": clash_role,
                            "studentID": st["studentID"],
                            "student": st["studentName"],
                            "clashRoleSkillAvg": c_avg,
                            "clashRoleSkills": [
                                f"{x['name']}:{x['proficiencyLevel']}" for x in c_sk
                            ],
                            "candidateMissingRole": miss_role,
                            "prefRankForMissingRole": m_rank,
                            "missingRoleSkillAvg": m_avg,
                            "missingRoleSkills": [
                                f"{x['name']}:{x['proficiencyLevel']}" for x in m_sk
                            ],
                            "experiences": [
                                EXPERIENCES.get(e, e) for e in st.get("experiences", [])
                            ],
                            "tieBreakerRecommendation": rec,
                        }
                    )
                rows.sort(
                    key=lambda r: (
                        0 if r["prefRankForMissingRole"] == 2 else 1,
                        -r["missingRoleSkillAvg"],
                        r["clashRoleSkillAvg"],
                    )
                )
                out.extend(rows)
    return out


def _evaluate_teams(
    projects_src: list[dict[str, Any]],
    teams_src: list[dict[str, Any]],
    students_src: list[dict[str, Any]],
    project_name: str | None = None,
) -> list[dict[str, Any]]:
    proj_map = {p["projectName"]: p for p in projects_src}
    all_tbs = _compute_tie_breakers(projects_src, teams_src, students_src, project_name)
    tb_by_team: dict[str, list[dict[str, Any]]] = {}
    for tb in all_tbs:
        tb_by_team.setdefault(tb["team"], []).append(tb)

    assessments: list[dict[str, Any]] = []
    for t in teams_src:
        if project_name and t["projectName"] != project_name:
            continue
        proj = proj_map[t["projectName"]]
        mems = [s for s in students_src if s.get("teamName") == t["teamName"]]

        role_dist: list[dict[str, Any]] = []
        clashing: list[str] = []
        missing: list[str] = []
        underfilled: list[str] = []
        explanations: list[str] = []

        for req in proj["requiredRoles"]:
            rname = req["role"]
            cap = req["requiredCapacity"]
            matching = [m["studentName"] for m in mems if _primary_role(m) == rname]
            cnt = len(matching)
            is_miss = cnt == 0
            is_under = 0 < cnt < cap
            is_clash = cnt > cap
            is_met = cnt == cap
            role_dist.append(
                {
                    "role": rname,
                    "label": ROLE_LABELS.get(rname, rname),
                    "count": cnt,
                    "capacity": cap,
                    "students": matching,
                    "isMissing": is_miss,
                    "isUnderfilled": is_under,
                    "isClash": is_clash,
                    "isMet": is_met,
                }
            )
            if is_clash:
                clashing.append(rname)
                explanations.append(
                    f"TeamWithInterestClash: {', '.join(matching)} compete for {rname} ({cnt}/{cap})."
                )
            if is_miss:
                missing.append(rname)
                explanations.append(
                    f"TeamWithMissingRole: 0 members hold {rname} as Rank 1 (required: {cap})."
                )
            elif is_under:
                underfilled.append(rname)
                explanations.append(
                    f"TeamWithUnderfilledRole: {rname} has {cnt}/{cap} primary-interest members."
                )

        members_out: list[dict[str, Any]] = []
        incomp_tags: list[str] = []
        for m in mems:
            ar = m.get("assignedRole")
            ark = _pref_rank(m, ar)
            hi = bool(ar and ark is not None and ark >= 3)
            if hi:
                incomp_tags.append(f"{m['studentName']}->{ar}(Rank {ark})")
                explanations.append(
                    f"HighlyIncompatibleAssignment: {m['studentName']} is assigned {ar} (Rank {ark} >= 3)."
                )
            members_out.append(
                {
                    "studentID": m["studentID"],
                    "studentName": m["studentName"],
                    "primaryRole": _primary_role(m),
                    "assignedRole": ar,
                    "assignedRank": ark,
                    "highlyIncompatible": hi,
                }
            )

        clash_pen = len(clashing) * 20
        miss_pen = len(missing) * 25
        under_pen = len(underfilled) * 15
        incomp_pen = len(incomp_tags) * 15
        score = max(0, 100 - clash_pen - miss_pen - under_pen - incomp_pen)

        classifications: list[str] = []
        if not missing:
            classifications.append("DiverseTeam")
        if not clashing and not missing and not underfilled:
            classifications.append("BalancedTeam")
            explanations.append(
                f"BalancedTeam & DiverseTeam: all required roles for {t['projectName']} match exact capacity."
            )
        if clashing:
            classifications.append("TeamWithInterestClash")
        if missing:
            classifications.append("TeamWithMissingRole")
        if underfilled:
            classifications.append("TeamWithUnderfilledRole")

        reasons: list[str] = []
        if clashing:
            reasons.append(f"Interest clash on [{', '.join(clashing)}] (-{clash_pen})")
        if missing:
            reasons.append(f"Missing required role [{', '.join(missing)}] (-{miss_pen})")
        if underfilled:
            reasons.append(f"Underfilled role [{', '.join(underfilled)}] (-{under_pen})")
        if incomp_tags:
            reasons.append(
                f"Incompatible assignment [{', '.join(incomp_tags)}] (-{incomp_pen})"
            )

        if not reasons:
            trace = (
                f"{t['teamName']} scored 100/100 (DiverseTeam, BalancedTeam): "
                f"all required roles for {t['projectName']} are covered with "
                f"0 interest clashes and 0 incompatible assignments."
            )
        else:
            trace = (
                f"{t['teamName']} scored {score}/100 ({', '.join(classifications)}): "
                + " | ".join(reasons)
                + "."
            )

        assessments.append(
            {
                "teamName": t["teamName"],
                "projectName": t["projectName"],
                "memberCount": len(mems),
                "compatibilityScore": score,
                "reasoningTrace": trace,
                "roleDistribution": role_dist,
                "needsRole": sorted(missing + underfilled),
                "underfilledRoles": sorted(underfilled),
                "classifications": classifications,
                "isUnderfilled": len(underfilled) > 0,
                "hasIncompatibleAssignment": len(incomp_tags) > 0,
                "members": members_out,
                "explanations": explanations,
                "tieBreakers": tb_by_team.get(t["teamName"], []),
            }
        )
    return assessments


def get_team_assessment(project_name: str | None = None) -> list[dict[str, Any]]:
    return _evaluate_teams(PROJECTS, TEAMS, STUDENTS, project_name)


def get_skill_tie_breakers(project_name: str | None = None) -> list[dict[str, Any]]:
    return _compute_tie_breakers(PROJECTS, TEAMS, STUDENTS, project_name)


def get_incompatible_assignments(project_name: str | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for t in get_team_assessment(project_name):
        for m in t["members"]:
            if m["highlyIncompatible"]:
                out.append(
                    {
                        "team": t["teamName"],
                        "project": t["projectName"],
                        "studentID": m["studentID"],
                        "student": m["studentName"],
                        "assignedRole": m["assignedRole"],
                        "preferenceRank": m["assignedRank"],
                        "classification": "HighlyIncompatibleAssignment",
                    }
                )
    return out


def get_student_recommendations(project_name: str | None = None) -> list[dict[str, Any]]:
    teams_all = get_team_assessment()
    team_map = {t["teamName"]: t for t in teams_all}
    proj_map = {p["projectName"]: p for p in PROJECTS}

    out: list[dict[str, Any]] = []
    for st in STUDENTS:
        tname = st.get("teamName")
        t_obj = team_map.get(tname) if tname else None
        p_name = t_obj["projectName"] if t_obj else None
        if project_name and tname and p_name != project_name:
            continue

        primary = _primary_role(st)
        alts = _alt_roles(st)
        ar = st.get("assignedRole")
        ark = _pref_rank(st, ar)
        hi = bool(tname and ar and ark is not None and ark >= 3)
        in_clash = False
        clash_alts: list[dict[str, Any]] = []

        if t_obj and primary:
            rd_map = {r["role"]: r for r in t_obj["roleDistribution"]}
            in_clash = bool(rd_map.get(primary, {}).get("isClash"))
            if in_clash:
                proj_reqs = {
                    r["role"]: r["requiredCapacity"]
                    for r in proj_map[t_obj["projectName"]]["requiredRoles"]
                }
                for pref in sorted(st["preferences"], key=lambda x: x["rank"]):
                    if pref["rank"] >= 2:
                        r = pref["role"]
                        cur_cnt = rd_map.get(r, {}).get("count", 0)
                        req_cap = proj_reqs.get(r)
                        clash_alts.append(
                            {
                                "rank": pref["rank"],
                                "role": r,
                                "label": ROLE_LABELS.get(r, r),
                                "teamCurrentCount": cur_cnt,
                                "requiredCapacity": req_cap,
                                "resolvesDeficit": bool(req_cap is not None and cur_cnt < req_cap),
                                "avoidsNewClash": bool(req_cap is not None and cur_cnt + 1 <= req_cap),
                            }
                        )

        if not tname:
            expl = f"{st['studentName']} is unassigned; Rank 1 primary interest is {primary}."
        elif hi:
            expl = f"HighlyIncompatibleAssignment: assigned {ar} (Rank {ark} >= 3) in {tname}."
        elif in_clash:
            expl = f"In interest clash on {primary} within {tname}; Rank 2 alternative is {', '.join(alts)}."
        else:
            expl = f"Aligned with {tname} on primary interest {primary}."

        out.append(
            {
                "studentID": st["studentID"],
                "studentName": st["studentName"],
                "teamName": tname,
                "projectName": p_name,
                "isUnassigned": tname is None,
                "primaryRole": primary,
                "alternativeRoles": alts,
                "assignedRole": ar,
                "assignedRank": ark,
                "highlyIncompatible": hi,
                "inClash": in_clash,
                "ranks": [
                    {
                        "rank": p["rank"],
                        "role": p["role"],
                        "label": ROLE_LABELS.get(p["role"], p["role"]),
                    }
                    for p in sorted(st["preferences"], key=lambda x: x["rank"])
                ],
                "skills": [
                    {
                        "name": sk["name"],
                        "label": SKILL_MAP.get(sk["name"], {}).get("label", sk["name"]),
                        "proficiencyLevel": sk["proficiencyLevel"],
                        "supportsRole": SKILL_MAP.get(sk["name"], {}).get("supportsRole"),
                    }
                    for sk in st.get("skills", [])
                ],
                "experiences": [EXPERIENCES.get(e, e) for e in st.get("experiences", [])],
                "clashAlternatives": clash_alts,
                "explanation": expl,
            }
        )
    return out


def get_dashboard(project_name: str | None = None) -> dict[str, Any]:
    projs = get_projects()
    teams = get_team_assessment(project_name)
    students = get_student_recommendations(project_name)
    unassigned = sum(1 for s in students if s["isUnassigned"])
    avg_score = (
        round(sum(t["compatibilityScore"] for t in teams) / len(teams), 1) if teams else 0.0
    )

    counts = {
        "DiverseTeam": 0,
        "BalancedTeam": 0,
        "TeamWithInterestClash": 0,
        "TeamWithMissingRole": 0,
        "TeamWithUnderfilledRole": 0,
        "HighlyIncompatibleAssignment": 0,
    }
    for t in teams:
        for c in t["classifications"]:
            if c in counts:
                counts[c] += 1
        counts["HighlyIncompatibleAssignment"] += sum(
            1 for m in t["members"] if m["highlyIncompatible"]
        )

    sel_proj_obj = next(
        (p for p in projs if p["projectName"] == project_name), projs[0] if projs else None
    )

    return {
        "isEmpty": False,
        "dataSource": "Fallback Snapshot",
        "totalStudents": len(students),
        "unassignedStudents": unassigned,
        "totalTeams": len(teams),
        "selectedProject": project_name or None,
        "projects": projs,
        "projectName": sel_proj_obj["projectName"] if sel_proj_obj else None,
        "teamSize": sel_proj_obj["teamSize"] if sel_proj_obj else 0,
        "requirements": sel_proj_obj["requirements"] if sel_proj_obj else [],
        "averageScore": avg_score,
        "classificationCounts": counts,
        "teams": teams,
    }


def get_suggestions(project_name: str | None = None) -> dict[str, Any]:
    teams = get_team_assessment(project_name)
    proj_map = {p["projectName"]: p for p in PROJECTS}

    mixed: list[dict[str, Any]] = []
    for t in teams:
        for rd in t["roleDistribution"]:
            if rd["count"] < rd["capacity"]:
                for st in STUDENTS:
                    if st.get("teamName"):
                        continue
                    rk = _pref_rank(st, rd["role"])
                    if rk is not None and rk <= 2:
                        mixed.append(
                            {
                                "targetTeam": t["teamName"],
                                "projectName": t["projectName"],
                                "neededRole": rd["role"],
                                "neededRoleLabel": rd["label"],
                                "currentCount": rd["count"],
                                "requiredCapacity": rd["capacity"],
                                "needStatus": "Missing" if rd["count"] == 0 else "Underfilled",
                                "studentID": st["studentID"],
                                "studentName": st["studentName"],
                                "preferenceRank": rk,
                                "matchType": "Primary Match" if rk == 1 else "Alternative Match",
                                "explanation": (
                                    f"SWRL Rule 4 / Query #6: Unassigned student {st['studentName']} "
                                    f"ranks {rd['role']} #{rk}, filling {t['teamName']}'s deficit ({rd['count']}/{rd['capacity']})."
                                ),
                                "whatIfChanges": [
                                    {
                                        "type": "move_student",
                                        "studentID": st["studentID"],
                                        "targetTeamName": t["teamName"],
                                        "assignedRole": rd["role"],
                                    }
                                ],
                            }
                        )
    mixed.sort(key=lambda m: (m["preferenceRank"], m["projectName"], m["targetTeam"], m["studentID"]))

    swaps: list[dict[str, Any]] = []
    for t1 in teams:
        cap_map = {
            r["role"]: r["requiredCapacity"]
            for r in proj_map[t1["projectName"]]["requiredRoles"]
        }
        t1_rd = {r["role"]: r for r in t1["roleDistribution"]}
        clashing_roles = [r["role"] for r in t1["roleDistribution"] if r["isClash"]]
        missing_roles = [r["role"] for r in t1["roleDistribution"] if r["isMissing"]]
        for clash_role in clashing_roles:
            clash_mems = [m for m in t1["members"] if m["primaryRole"] == clash_role]
            for miss_role in missing_roles:
                for t2 in teams:
                    if t2["teamName"] == t1["teamName"] or t2["projectName"] != t1["projectName"]:
                        continue
                    t2_rd = {r["role"]: r for r in t2["roleDistribution"]}
                    t2_miss_cnt = t2_rd.get(miss_role, {}).get("count", 0)
                    t2_clash_cnt = t2_rd.get(clash_role, {}).get("count", 0)
                    if t2_miss_cnt == 0:
                        continue
                    t2_miss_mems = [m for m in t2["members"] if m["primaryRole"] == miss_role]
                    is_safe = t2_miss_cnt > cap_map[miss_role] and t2_clash_cnt < cap_map[clash_role]
                    safety = (
                        "Safe / Mutually Beneficial"
                        if is_safe
                        else "Unsafe (Breaks Partner Team Balance)"
                    )
                    for s1 in clash_mems:
                        for s2 in t2_miss_mems:
                            swaps.append(
                                {
                                    "clashingTeam": t1["teamName"],
                                    "projectName": t1["projectName"],
                                    "moveOutStudentID": s1["studentID"],
                                    "moveOutStudentName": s1["studentName"],
                                    "moveOutPrimaryRole": clash_role,
                                    "partnerTeam": t2["teamName"],
                                    "moveInStudentID": s2["studentID"],
                                    "moveInStudentName": s2["studentName"],
                                    "fillsRole": miss_role,
                                    "t2MissingRoleCount": t2_miss_cnt,
                                    "t2ClashRoleCount": t2_clash_cnt,
                                    "swapSafety": safety,
                                    "explanation": (
                                        f"Swap {s1['studentName']} ({t1['teamName']}, clashing on {clash_role}) with "
                                        f"{s2['studentName']} ({t2['teamName']}, primary {miss_role}) — {safety}."
                                    ),
                                    "whatIfChanges": [
                                        {
                                            "type": "move_student",
                                            "studentID": s1["studentID"],
                                            "targetTeamName": t2["teamName"],
                                        },
                                        {
                                            "type": "move_student",
                                            "studentID": s2["studentID"],
                                            "targetTeamName": t1["teamName"],
                                        },
                                    ],
                                }
                            )
    swaps.sort(
        key=lambda x: (
            0 if x["swapSafety"].startswith("Safe") else 1,
            x["projectName"],
            x["clashingTeam"],
            x["moveOutStudentID"],
        )
    )
    return {"mixedStateMatches": mixed, "crossTeamSwaps": swaps}


def get_graph_data(
    project_name: str | None = None,
    team_name: str | None = None,
    student_id: str | None = None,
) -> dict[str, Any]:
    teams_all = get_team_assessment()
    team_by_name = {t["teamName"]: t for t in teams_all}

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    node_ids: set[str] = set()
    edge_ids: set[str] = set()

    def add_node(nid: str, ntype: str, label: str, props: dict[str, Any]) -> None:
        if nid not in node_ids:
            node_ids.add(nid)
            nodes.append(
                {
                    "id": nid,
                    "labels": [ntype],
                    "type": ntype,
                    "displayLabel": label,
                    "properties": props,
                }
            )

    def add_edge(eid: str, src: str, tgt: str, etype: str, props: dict[str, Any] | None = None) -> None:
        if eid not in edge_ids and src in node_ids and tgt in node_ids:
            edge_ids.add(eid)
            edges.append(
                {
                    "id": eid,
                    "source": src,
                    "target": tgt,
                    "type": etype,
                    "properties": props or {},
                }
            )

    # Filter projects/teams/students
    sel_projects = [p for p in PROJECTS if not project_name or p["projectName"] == project_name]
    if team_name and team_name in team_by_name:
        sel_projects = [p for p in PROJECTS if p["projectName"] == team_by_name[team_name]["projectName"]]

    sel_teams = [
        t
        for t in TEAMS
        if (not project_name or t["projectName"] == project_name)
        and (not team_name or t["teamName"] == team_name)
    ]
    sel_team_names = {t["teamName"] for t in sel_teams}

    sel_students = [
        s
        for s in STUDENTS
        if (student_id and s["studentID"] == student_id)
        or (not student_id and team_name and s.get("teamName") == team_name)
        or (
            not student_id
            and not team_name
            and (s.get("teamName") in sel_team_names or s.get("teamName") is None)
        )
    ]

    # Add Projects & Roles
    for p in sel_projects:
        add_node(f"proj:{p['projectName']}", "Project", p["projectName"], {"projectName": p["projectName"]})
    for r in ROLES:
        add_node(f"role:{r['name']}", "Role", r["label"], {"name": r["name"], "label": r["label"]})
    for p in sel_projects:
        for req in p["requiredRoles"]:
            add_edge(
                f"req:{p['projectName']}:{req['role']}",
                f"proj:{p['projectName']}",
                f"role:{req['role']}",
                "REQUIRES_ROLE",
                {"requiredCapacity": req["requiredCapacity"]},
            )

    # Add Teams
    for t in sel_teams:
        ev = team_by_name[t["teamName"]]
        add_node(
            f"team:{t['teamName']}",
            "Team",
            t["teamName"],
            {
                "teamName": t["teamName"],
                "projectName": t["projectName"],
                "compatibilityScore": ev["compatibilityScore"],
                "classifications": ev["classifications"],
            },
        )
        add_edge(f"btp:{t['teamName']}", f"team:{t['teamName']}", f"proj:{t['projectName']}", "BELONGS_TO_PROJECT")
        for nr in ev["needsRole"]:
            add_edge(f"needs:{t['teamName']}:{nr}", f"team:{t['teamName']}", f"role:{nr}", "NEEDS_ROLE")

    # Add Students, Skills, Experiences & Edges
    for s in sel_students:
        sid = f"stu:{s['studentID']}"
        add_node(
            sid,
            "Student",
            s["studentName"],
            {
                "studentID": s["studentID"],
                "studentName": s["studentName"],
                "teamName": s.get("teamName"),
                "assignedRole": s.get("assignedRole"),
            },
        )
        if s.get("teamName"):
            add_edge(f"hm:{s['teamName']}:{s['studentID']}", f"team:{s['teamName']}", sid, "HAS_MEMBER")
            add_edge(f"at:{s['studentID']}:{s['teamName']}", sid, f"team:{s['teamName']}", "ASSIGNED_TO")
        pri = _primary_role(s)
        if pri:
            add_edge(f"pri:{s['studentID']}:{pri}", sid, f"role:{pri}", "HAS_PRIMARY_INTEREST")
        for alt in _alt_roles(s):
            add_edge(f"alt:{s['studentID']}:{alt}", sid, f"role:{alt}", "HAS_ALTERNATIVE_ROLE")
        if s.get("assignedRole"):
            add_edge(f"ar:{s['studentID']}:{s['assignedRole']}", sid, f"role:{s['assignedRole']}", "HAS_ASSIGNED_ROLE")
        for pref in s.get("preferences", []):
            pid = f"pref:{s['studentID']}_P{pref['rank']}"
            add_node(
                pid,
                "InterestPreference",
                f"Rank {pref['rank']}",
                {
                    "prefID": f"{s['studentID']}_P{pref['rank']}",
                    "hasRank": pref["rank"],
                    "role": pref["role"],
                },
            )
            add_edge(f"hp:{s['studentID']}:P{pref['rank']}", sid, pid, "HAS_PREFERENCE")
            add_edge(
                f"pf:{s['studentID']}:P{pref['rank']}:{pref['role']}",
                pid,
                f"role:{pref['role']}",
                "PREFERS_FIELD",
            )
        for sk in s.get("skills", []):
            sk_info = SKILL_MAP.get(sk["name"], {"label": sk["name"], "supportsRole": None})
            add_node(
                f"sk:{sk['name']}",
                "Skill",
                sk_info["label"],
                {"name": sk["name"], "label": sk_info["label"], "supportsRole": sk_info.get("supportsRole")},
            )
            add_edge(
                f"hs:{s['studentID']}:{sk['name']}",
                sid,
                f"sk:{sk['name']}",
                "HAS_SKILL",
                {"proficiencyLevel": sk["proficiencyLevel"]},
            )
            if sk_info.get("supportsRole"):
                add_edge(f"sr:{sk['name']}:{sk_info['supportsRole']}", f"sk:{sk['name']}", f"role:{sk_info['supportsRole']}", "SUPPORTS_ROLE")
        for ex in s.get("experiences", []):
            add_node(f"exp:{ex}", "Experience", EXPERIENCES.get(ex, ex), {"name": ex, "label": EXPERIENCES.get(ex, ex)})
            add_edge(f"he:{s['studentID']}:{ex}", sid, f"exp:{ex}", "HAS_EXPERIENCE")

    # Add SUGGESTED_FOR_TEAM edges for unassigned students
    sugs = get_suggestions(project_name)
    for m in sugs["mixedStateMatches"]:
        if m["preferenceRank"] == 1:
            add_edge(
                f"sug:{m['studentID']}:{m['targetTeam']}",
                f"stu:{m['studentID']}",
                f"team:{m['targetTeam']}",
                "SUGGESTED_FOR_TEAM",
                {"neededRole": m["neededRole"]},
            )

    return {"nodes": nodes, "edges": edges}


def simulate_what_if(
    changes: list[Any], project_name: str | None = None
) -> dict[str, Any]:
    """In-memory non-destructive What-If supporting all 5 TeamFit WhatIfChange types."""
    before_teams = _evaluate_teams(PROJECTS, TEAMS, STUDENTS, project_name)

    sim_projects = deepcopy(PROJECTS)
    sim_teams = deepcopy(TEAMS)
    sim_students = deepcopy(STUDENTS)

    proj_map = {p["projectName"]: p for p in sim_projects}
    st_map = {s["studentID"]: s for s in sim_students}

    for ch in changes:
        ctype = ch.type if hasattr(ch, "type") else ch["type"]
        getv = (lambda k: getattr(ch, k, None)) if hasattr(ch, "type") else (lambda k: ch.get(k))

        if ctype == "move_student":
            sid = getv("studentID")
            target_t = getv("targetTeamName")
            assigned_r = getv("assignedRole")
            if sid in st_map:
                st = st_map[sid]
                st["teamName"] = target_t or None
                if not target_t:
                    st["assignedRole"] = None
                elif assigned_r:
                    st["assignedRole"] = assigned_r
                else:
                    st["assignedRole"] = _primary_role(st)
        elif ctype == "change_ranks":
            sid = getv("studentID")
            ranks = getv("ranks") or []
            if sid in st_map and ranks:
                st_map[sid]["preferences"] = [
                    {
                        "rank": r.rank if hasattr(r, "rank") else r["rank"],
                        "role": r.role if hasattr(r, "role") else r["role"],
                    }
                    for r in ranks
                ]
        elif ctype in ("add_role", "change_capacity"):
            pname = getv("projectName") or project_name or sim_projects[0]["projectName"]
            role = getv("role")
            cap = int(getv("requiredCapacity") or 1)
            if pname in proj_map and role:
                reqs = proj_map[pname]["requiredRoles"]
                existing = next((r for r in reqs if r["role"] == role), None)
                if existing:
                    existing["requiredCapacity"] = cap
                else:
                    reqs.append({"role": role, "requiredCapacity": cap})
        elif ctype == "remove_role":
            pname = getv("projectName") or project_name or sim_projects[0]["projectName"]
            role = getv("role")
            if pname in proj_map and role:
                proj_map[pname]["requiredRoles"] = [
                    r for r in proj_map[pname]["requiredRoles"] if r["role"] != role
                ]

    after_teams = _evaluate_teams(sim_projects, sim_teams, sim_students, project_name)
    before_by = {t["teamName"]: t for t in before_teams}
    after_by = {t["teamName"]: t for t in after_teams}

    diffs: list[dict[str, Any]] = []
    for tname, after_t in after_by.items():
        before_t = before_by.get(tname)
        b_cls = before_t["classifications"] if before_t else []
        a_cls = after_t["classifications"]
        diffs.append(
            {
                "teamName": tname,
                "projectName": after_t["projectName"],
                "beforeScore": before_t["compatibilityScore"] if before_t else 0,
                "afterScore": after_t["compatibilityScore"],
                "beforeClassifications": b_cls,
                "afterClassifications": a_cls,
                "addedClassifications": [c for c in a_cls if c not in b_cls],
                "removedClassifications": [c for c in b_cls if c not in a_cls],
                "beforeNeedsRole": before_t["needsRole"] if before_t else [],
                "afterNeedsRole": after_t["needsRole"],
                "beforeExplanations": before_t["explanations"] if before_t else [],
                "afterExplanations": after_t["explanations"],
                "beforeReasoningTrace": before_t["reasoningTrace"] if before_t else "",
                "afterReasoningTrace": after_t["reasoningTrace"],
                "afterRoleDistribution": after_t["roleDistribution"],
            }
        )

    return {
        "beforeTeams": before_teams,
        "afterTeams": after_teams,
        "diff": diffs,
        "rolledBack": True,
        "verifiedUnchanged": True,
        "dataSource": "Fallback Snapshot",
    }


def get_parity_check(parity_path: Path) -> dict[str, Any]:
    expected = json.loads(parity_path.read_text(encoding="utf-8"))
    teams = {t["teamName"]: t for t in get_team_assessment()}
    students = {s["studentName"]: s for s in get_student_recommendations()}
    incomp_names = {r["student"] for r in get_incompatible_assignments()}
    sugs = get_suggestions()
    suggested_map: dict[str, set[str]] = {}
    for m in sugs["mixedStateMatches"]:
        if m["preferenceRank"] == 1:
            suggested_map.setdefault(m["studentName"], set()).add(m["targetTeam"])

    rows: list[dict[str, Any]] = []
    for t_exp in expected["teams"]:
        t_name = t_exp["neo4jTeamName"]
        t_act = teams.get(t_name)
        exp_cls = sorted(t_exp["expectedClassifications"])
        act_cls = sorted(t_act["classifications"]) if t_act else []
        rows.append(
            {
                "entity": f"{t_name} (Classifications)",
                "category": t_exp.get("projectName", "Team Classification"),
                "owlExpected": ", ".join(exp_cls),
                "neo4jActual": ", ".join(act_cls) if t_act else "Not in snapshot",
                "match": bool(t_act and exp_cls == act_cls),
            }
        )
        exp_needs = sorted(t_exp["expectedNeedsRole"])
        act_needs = sorted(t_act["needsRole"]) if t_act else []
        rows.append(
            {
                "entity": f"{t_name} (needsRole)",
                "category": "Derived Missing Role",
                "owlExpected": ", ".join(exp_needs) or "None",
                "neo4jActual": (", ".join(act_needs) or "None") if t_act else "Not in snapshot",
                "match": bool(t_act and exp_needs == act_needs),
            }
        )

    for s_exp in expected["students"]:
        s_name = s_exp["studentName"]
        s_act = students.get(s_name)
        rows.append(
            {
                "entity": f"{s_name} (Primary / Recommended)",
                "category": "SWRL RecommendPrimaryRole",
                "owlExpected": s_exp["expectedPrimaryRole"],
                "neo4jActual": (s_act["primaryRole"] or "None") if s_act else "Not in snapshot",
                "match": bool(s_act and s_act["primaryRole"] == s_exp["expectedPrimaryRole"]),
            }
        )
        rows.append(
            {
                "entity": f"{s_name} (Alternative Rank 2)",
                "category": "SWRL IdentifyAlternativeRole",
                "owlExpected": s_exp["expectedAlternativeRole"],
                "neo4jActual": (", ".join(s_act["alternativeRoles"]) or "None") if s_act else "Not in snapshot",
                "match": bool(s_act and s_exp["expectedAlternativeRole"] in s_act["alternativeRoles"]),
            }
        )
        if s_exp.get("expectedIncompatible") is True:
            rows.append(
                {
                    "entity": f"{s_name} (HighlyIncompatibleAssignment)",
                    "category": "SWRL DetectIncompatibleAssignment",
                    "owlExpected": "HighlyIncompatibleAssignment",
                    "neo4jActual": "HighlyIncompatibleAssignment" if s_name in incomp_names else "Compatible",
                    "match": s_name in incomp_names,
                }
            )
        if s_exp.get("expectedSuggestedForTeam"):
            act_sug = sorted(suggested_map.get(s_name, set()))
            exp_sug = sorted(s_exp["expectedSuggestedForTeam"])
            rows.append(
                {
                    "entity": f"{s_name} (suggestedForTeam)",
                    "category": "SWRL SuggestUnassignedForTeam",
                    "owlExpected": ", ".join(exp_sug),
                    "neo4jActual": ", ".join(act_sug) or "None",
                    "match": set(exp_sug).issubset(set(act_sug)),
                }
            )

    if expected.get("structuralRow"):
        sr = expected["structuralRow"]
        rows.append(
            {
                "entity": sr["entity"],
                "category": sr["category"],
                "owlExpected": sr["owlExpected"],
                "neo4jActual": sr["neo4jActual"],
                "match": False,
            }
        )

    return {
        "note": expected["note"],
        "knownDifferences": expected["knownDifferences"],
        "isFullKbLoaded": True,
        "isSection6Loaded": False,
        "rows": rows,
        "matchCount": sum(1 for r in rows if r["match"]),
        "totalCount": len(rows),
    }


def export_turtle() -> str:
    def _tid(raw: str) -> str:
        return "".join(c if c.isalnum() or c == "_" else "_" for c in raw.replace(" ", "_"))

    lines = [
        f"@prefix : <{OWL_NS}> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
        f"<{OWL_NS[:-1]}> a owl:Ontology .",
        "",
    ]
    for t in get_team_assessment():
        tid = _tid(t["teamName"])
        lines.append(f":{tid} a :Team ;")
        lines.append(f'    :teamName "{t["teamName"]}"^^xsd:string ;')
        for m in t["members"]:
            lines.append(f"    :hasMember :{_tid(m['studentName'])} ;")
        lines[-1] = lines[-1][:-1] + "."
        lines.append("")
    return "\n".join(lines)
