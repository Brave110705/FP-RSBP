from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = REPO_ROOT / "samples"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["neo4j"] == "connected"


def test_section6_team_assessment_and_recommendations(client: TestClient):
    res = client.post("/api/datasets/section6")
    assert res.status_code == 200

    teams_res = client.get("/api/teams/assessment")
    assert teams_res.status_code == 200
    teams = {t["teamName"]: t for t in teams_res.json()}

    red = teams["Team Red"]
    red_dist = {r["role"]: r for r in red["roleDistribution"]}
    assert red_dist["FrontendField"]["count"] == 2
    assert red_dist["FrontendField"]["capacity"] == 1
    assert set(red_dist["FrontendField"]["students"]) == {"Andi", "Budi"}
    assert red_dist["BackendField"]["count"] == 0
    assert red_dist["UIUXField"]["count"] == 1
    assert set(red_dist["UIUXField"]["students"]) == {"Citra"}

    assert "TeamWithInterestClash" in red["classifications"]
    assert "TeamWithMissingRole" in red["classifications"]
    assert "DiverseTeam" not in red["classifications"]
    assert "BalancedTeam" not in red["classifications"]
    assert red["needsRole"] == ["BackendField"]
    assert any("Andi" in e and "Budi" in e and "FrontendField" in e for e in red["explanations"])

    blue = teams["Team Blue"]
    blue_dist = {r["role"]: r for r in blue["roleDistribution"]}
    assert blue_dist["FrontendField"]["students"] == ["Deni"]
    assert blue_dist["BackendField"]["students"] == ["Eka"]
    assert blue_dist["UIUXField"]["students"] == ["Fajar"]
    assert set(blue["classifications"]) == {"DiverseTeam", "BalancedTeam"}
    assert blue["needsRole"] == []

    # Student recommendations & clash alternatives
    students_res = client.get("/api/students")
    assert students_res.status_code == 200
    students = {s["studentName"]: s for s in students_res.json()}

    assert students["Andi"]["primaryRole"] == "FrontendField"
    assert "BackendField" in students["Andi"]["alternativeRoles"]
    assert any(a["role"] == "BackendField" and a["rank"] == 2 for a in students["Andi"]["clashAlternatives"])

    assert students["Budi"]["primaryRole"] == "FrontendField"
    assert "UIUXField" in students["Budi"]["alternativeRoles"]
    assert any(a["role"] == "UIUXField" and a["rank"] == 2 for a in students["Budi"]["clashAlternatives"])

    assert students["Gita"]["isUnassigned"] is True
    assert students["Gita"]["primaryRole"] == "BackendField"


def test_section6_suggestions_and_whatif_non_destructive(client: TestClient):
    client.post("/api/datasets/section6")

    sug_res = client.get("/api/suggestions")
    assert sug_res.status_code == 200
    sugs = sug_res.json()

    # Gita suggested for Team Red as Primary Match
    gita_matches = [
        m for m in sugs["mixedStateMatches"]
        if m["studentName"] == "Gita" and m["targetTeam"] == "Team Red"
    ]
    assert len(gita_matches) == 1
    assert gita_matches[0]["matchType"] == "Primary Match"
    assert gita_matches[0]["neededRole"] == "BackendField"

    # Cross-team swap suggestion: Andi or Budi (Team Red) with Eka (Team Blue)
    swaps = sugs["crossTeamSwaps"]
    assert any(
        sw["clashingTeam"] == "Team Red"
        and sw["partnerTeam"] == "Team Blue"
        and sw["moveOutStudentName"] in {"Andi", "Budi"}
        and sw["moveInStudentName"] == "Eka"
        for sw in swaps
    )

    # Pure swap Andi <-> Eka: Team Red becomes Diverse + Balanced, real data unchanged
    sim_swap = client.post(
        "/api/whatif/simulate",
        json={
            "changes": [
                {"type": "move_student", "studentID": "S001", "targetTeamName": "Team Blue"},
                {"type": "move_student", "studentID": "S005", "targetTeamName": "Team Red"},
            ]
        },
    )
    assert sim_swap.status_code == 200
    body = sim_swap.json()
    assert body["rolledBack"] is True
    assert body["verifiedUnchanged"] is True
    after_teams = {t["teamName"]: t for t in body["afterTeams"]}
    assert set(after_teams["Team Red"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}

    # Full resolution via What-If (move Gita to Team Red + unassign Budi -> both teams Diverse + Balanced)
    sim_both = client.post(
        "/api/whatif/simulate",
        json={
            "changes": [
                {"type": "move_student", "studentID": "S007", "targetTeamName": "Team Red"},
                {"type": "move_student", "studentID": "S002", "targetTeamName": None},
            ]
        },
    )
    assert sim_both.status_code == 200
    both_body = sim_both.json()
    assert both_body["verifiedUnchanged"] is True
    both_after = {t["teamName"]: t for t in both_body["afterTeams"]}
    assert set(both_after["Team Red"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}
    assert set(both_after["Team Blue"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}

    # Confirm real DB is still original Section 6
    real_teams = {t["teamName"]: t for t in client.get("/api/teams/assessment").json()}
    assert "TeamWithInterestClash" in real_teams["Team Red"]["classifications"]
    assert "TeamWithMissingRole" in real_teams["Team Red"]["classifications"]


def test_extended_dataset_classifications_and_incompatible_assignment(client: TestClient):
    res = client.post("/api/datasets/extended")
    assert res.status_code == 200
    dash = res.json()

    assert dash["totalStudents"] == 14
    assert dash["unassignedStudents"] == 6
    assert dash["teamSize"] == 5

    counts = dash["classificationCounts"]
    assert counts["DiverseTeam"] >= 1
    assert counts["BalancedTeam"] >= 1
    assert counts["TeamWithInterestClash"] >= 1
    assert counts["TeamWithMissingRole"] >= 1
    assert counts["Understaffed"] >= 1
    assert counts["HighlyIncompatibleAssignment"] >= 1

    students = {s["studentID"]: s for s in client.get("/api/students").json()}
    assert students["S007"]["highlyIncompatible"] is True
    assert students["S007"]["assignedRole"] == "DatabaseField"
    assert len(students["S001"]["skills"]) >= 1
    assert len(students["S001"]["experiences"]) >= 1


def test_preference_update_rederives_primary_and_team_status(client: TestClient):
    client.post("/api/datasets/section6")

    # Change Budi (S002) Rank 1 from FrontendField to BackendField
    res = client.put(
        "/api/students/S002",
        json={
            "studentName": "Budi",
            "ranks": [
                {"rank": 1, "role": "BackendField"},
                {"rank": 2, "role": "FrontendField"},
                {"rank": 3, "role": "UIUXField"},
            ],
            "skills": [],
            "experiences": [],
            "teamName": "Team Red",
        },
    )
    assert res.status_code == 200
    assert res.json()["primaryRole"] == "BackendField"
    assert "FrontendField" in res.json()["alternativeRoles"]

    teams = {t["teamName"]: t for t in client.get("/api/teams/assessment").json()}
    assert set(teams["Team Red"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}


def test_csv_validation_atomic_and_import(client: TestClient):
    client.post("/api/datasets/section6")

    # Bad CSV: invalid role on row 3 -> must reject entirely and NOT insert row 2 (S901)
    bad_csv = (
        "studentID,studentName,rank1,rank2,rank3,skills,experience\n"
        "S901,ValidStudent,FrontendField,BackendField,UIUXField,HTML:Advanced,Web\n"
        "S902,BadStudent,InvalidRole,BackendField,UIUXField,CSS:Intermediate,App\n"
    )
    bad_res = client.post(
        "/api/csv/upload/students",
        files={"file": ("students.csv", bad_csv.encode("utf-8"), "text/csv")},
    )
    assert bad_res.status_code == 400
    detail = bad_res.json()["detail"]
    assert len(detail["errors"]) == 1
    assert detail["errors"][0]["row"] == 3

    students = {s["studentID"]: s for s in client.get("/api/students").json()}
    assert "S901" not in students

    # Valid sample CSV import
    sample_csv = (SAMPLES_DIR / "students.csv").read_bytes()
    ok_res = client.post(
        "/api/csv/upload/students",
        files={"file": ("students.csv", sample_csv, "text/csv")},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["imported"] == 5


def test_auto_generate_preview_and_apply(client: TestClient):
    client.post("/api/datasets/extended")

    prev = client.post("/api/auto-generate/preview")
    assert prev.status_code == 200
    data = prev.json()
    assert data["teamSize"] == 5
    assert data["unassignedCount"] == 6
    assert data["numTeamsGenerated"] == 1
    assert len(data["leftoverStudents"]) == 1
    assert data["optimizedMetrics"]["clashes"] == 0
    assert data["optimizedMetrics"]["missingRoles"] == 0
    assert data["randomBaseline"] is not None

    # Preview must NOT persist
    teams_before = client.get("/api/teams/assessment").json()
    assert len(teams_before) == 2

    # Apply preview
    apply_payload = {
        "teams": [
            {
                "teamName": t["teamName"],
                "members": [
                    {"studentID": m["studentID"], "assignedRole": m["assignedRole"]}
                    for m in t["members"]
                ],
            }
            for t in data["optimizedTeams"]
        ]
    }
    ap_res = client.post("/api/auto-generate/apply", json=apply_payload)
    assert ap_res.status_code == 200
    assert ap_res.json()["totalTeams"] == 3
    assert ap_res.json()["unassignedStudents"] == 1


def test_graph_parity_and_turtle_export(client: TestClient):
    client.post("/api/datasets/section6")

    g_res = client.get("/api/graph?teamName=Team%20Red")
    assert g_res.status_code == 200
    graph = g_res.json()
    assert len(graph["nodes"]) > 0
    assert len(graph["edges"]) > 0

    p_res = client.get("/api/parity")
    assert p_res.status_code == 200
    parity = p_res.json()
    assert parity["isSection6Loaded"] is True
    assert parity["matchCount"] == parity["totalCount"]

    ttl_res = client.get("/api/export/turtle")
    assert ttl_res.status_code == 200
    assert ":Team_Red a :Team" in ttl_res.text
    assert ":Andi a :Student" in ttl_res.text
