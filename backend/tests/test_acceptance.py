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


def test_section6_decoupled_assessment_and_swap_behavior(client: TestClient):
    res = client.post("/api/datasets/section6")
    assert res.status_code == 200
    dash = res.json()
    assert dash["totalStudents"] == 7
    assert dash["totalTeams"] == 2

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
    assert 0 <= red["compatibilityScore"] <= 100
    assert any("Andi" in e and "Budi" in e and "FrontendField" in e for e in red["explanations"])

    blue = teams["Team Blue"]
    blue_dist = {r["role"]: r for r in blue["roleDistribution"]}
    assert blue_dist["FrontendField"]["students"] == ["Deni"]
    assert blue_dist["BackendField"]["students"] == ["Eka"]
    assert blue_dist["UIUXField"]["students"] == ["Fajar"]
    assert set(blue["classifications"]) == {"DiverseTeam", "BalancedTeam"}
    assert blue["needsRole"] == []
    assert blue["compatibilityScore"] == 100

    # Student recommendations & clash alternatives
    students = {s["studentName"]: s for s in client.get("/api/students").json()}
    assert students["Andi"]["primaryRole"] == "FrontendField"
    assert "BackendField" in students["Andi"]["alternativeRoles"]
    assert any(a["role"] == "BackendField" and a["rank"] == 2 for a in students["Andi"]["clashAlternatives"])

    assert students["Budi"]["primaryRole"] == "FrontendField"
    assert "UIUXField" in students["Budi"]["alternativeRoles"]
    assert any(a["role"] == "UIUXField" and a["rank"] == 2 for a in students["Budi"]["clashAlternatives"])

    assert students["Gita"]["isUnassigned"] is True
    assert students["Gita"]["primaryRole"] == "BackendField"

    # Suggestions: Gita Primary Match + Query #7 labels Andi/Budi <-> Eka swap Unsafe
    sugs = client.get("/api/suggestions").json()
    gita_matches = [
        m for m in sugs["mixedStateMatches"]
        if m["studentName"] == "Gita" and m["targetTeam"] == "Team Red"
    ]
    assert len(gita_matches) == 1
    assert gita_matches[0]["matchType"] == "Primary Match"
    assert gita_matches[0]["neededRole"] == "BackendField"

    swaps = sugs["crossTeamSwaps"]
    eka_swaps = [
        sw for sw in swaps
        if sw["clashingTeam"] == "Team Red"
        and sw["partnerTeam"] == "Team Blue"
        and sw["moveOutStudentName"] in {"Andi", "Budi"}
        and sw["moveInStudentName"] == "Eka"
    ]
    assert len(eka_swaps) >= 1
    assert all("Unsafe" in sw["swapSafety"] for sw in eka_swaps)

    # Simulate Andi <-> Eka swap: Team Red becomes Diverse + Balanced, Team Blue does NOT
    sim_swap = client.post(
        "/api/whatif/simulate",
        json={
            "projectName": "KBSE Final Project",
            "changes": [
                {"type": "move_student", "studentID": "S001", "targetTeamName": "Team Blue"},
                {"type": "move_student", "studentID": "S005", "targetTeamName": "Team Red"},
            ],
        },
    )
    assert sim_swap.status_code == 200
    body = sim_swap.json()
    assert body["rolledBack"] is True
    assert body["verifiedUnchanged"] is True
    after_teams = {t["teamName"]: t for t in body["afterTeams"]}
    assert set(after_teams["Team Red"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}
    assert "DiverseTeam" not in after_teams["Team Blue"]["classifications"]
    assert "BalancedTeam" not in after_teams["Team Blue"]["classifications"]
    assert "TeamWithInterestClash" in after_teams["Team Blue"]["classifications"]
    assert "TeamWithMissingRole" in after_teams["Team Blue"]["classifications"]

    # Real DB remains unchanged
    real_teams = {t["teamName"]: t for t in client.get("/api/teams/assessment").json()}
    assert "TeamWithInterestClash" in real_teams["Team Red"]["classifications"]
    assert set(real_teams["Team Blue"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}


def test_full_kb_50_students_multiproject_scoring_and_whatif(client: TestClient):
    res = client.post("/api/datasets/full")
    assert res.status_code == 200
    dash = res.json()
    assert dash["totalStudents"] == 50
    assert dash["totalTeams"] == 9
    assert dash["unassignedStudents"] == 5
    assert len(dash["projects"]) == 4

    # Multi-project filtering
    kbse_teams = client.get("/api/teams/assessment?projectName=KBSE%20Final%20Project").json()
    campus_teams = client.get("/api/teams/assessment?projectName=Campus%20App%20Platform").json()
    transit_teams = client.get("/api/teams/assessment?projectName=Smart%20Campus%20Transit").json()
    health_teams = client.get("/api/teams/assessment?projectName=Student%20Health%20Portal").json()
    assert {t["teamName"] for t in kbse_teams} == {"Team Red", "Team Blue", "Team Silver"}
    assert {t["teamName"] for t in campus_teams} == {"Team Green", "Team Yellow"}
    assert {t["teamName"] for t in transit_teams} == {"Team Cobalt", "Team Amber"}
    assert {t["teamName"] for t in health_teams} == {"Team Teal", "Team Coral"}

    # Every team has score between 0 and 100 and reasoningTrace
    all_teams = {t["teamName"]: t for t in client.get("/api/teams/assessment").json()}
    for t in all_teams.values():
        assert 0 <= t["compatibilityScore"] <= 100
        assert isinstance(t["reasoningTrace"], str) and len(t["reasoningTrace"]) > 0
    assert all_teams["Team Blue"]["compatibilityScore"] == 100
    assert all_teams["Team Green"]["compatibilityScore"] == 100
    assert all_teams["Team Cobalt"]["compatibilityScore"] == 100

    # Query #10: Budi, Yogi, Hana, Vino, Arya are HighlyIncompatibleAssignment
    incomp = client.get("/api/incompatible-assignments").json()
    incomp_names = {r["student"] for r in incomp}
    assert {"Budi", "Yogi", "Hana", "Vino", "Arya"}.issubset(incomp_names)

    # Query #11: Skill tie-breaker present on clashing teams
    tbs = client.get("/api/tie-breakers").json()
    assert any(r["team"] == "Team Red" for r in tbs)
    assert any(r["team"] == "Team Yellow" for r in tbs)
    assert any(r["team"] == "Team Amber" for r in tbs)

    # Query #7: Safe / Mutually Beneficial cross-team swap between Team Red & Team Silver
    sugs = client.get("/api/suggestions?projectName=KBSE%20Final%20Project").json()
    assert any(
        sw["clashingTeam"] == "Team Red"
        and sw["partnerTeam"] == "Team Silver"
        and sw["swapSafety"].startswith("Safe")
        for sw in sugs["crossTeamSwaps"]
    )

    # Technical rules endpoint returns SWRL & Cypher snippets
    rules_res = client.get("/api/technical-rules")
    assert rules_res.status_code == 200
    assert "incompatible_assignment" in rules_res.json()

    # What-If on 50-student KB leaves DB unchanged
    sim = client.post(
        "/api/whatif/simulate",
        json={
            "projectName": "KBSE Final Project",
            "changes": [
                {"type": "move_student", "studentID": "S002", "targetTeamName": "Team Silver"},
                {"type": "move_student", "studentID": "S046", "targetTeamName": "Team Red"},
            ],
        },
    )
    assert sim.status_code == 200
    assert sim.json()["rolledBack"] is True
    assert sim.json()["verifiedUnchanged"] is True

    # Parity check on 50-student KB: all student/team rows match except the structural note row
    parity = client.get("/api/parity").json()
    assert parity["isFullKbLoaded"] is True
    non_struct = [r for r in parity["rows"] if r["category"] != "Structural Parity Note"]
    assert all(r["match"] for r in non_struct)


def test_extended_dataset_underfilled_and_incompatible(client: TestClient):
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
    assert counts["TeamWithUnderfilledRole"] >= 1
    assert counts["HighlyIncompatibleAssignment"] >= 1

    students = {s["studentID"]: s for s in client.get("/api/students").json()}
    assert students["S007"]["highlyIncompatible"] is True
    assert students["S007"]["assignedRole"] == "DatabaseField"
    assert all(isinstance(sk["proficiencyLevel"], int) for sk in students["S001"]["skills"])


def test_preference_update_and_csv_numeric_plus_label_proficiency(client: TestClient):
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
            "skills": [{"name": "NodeJS", "proficiencyLevel": 4, "supportsRole": "BackendField"}],
            "experiences": ["Web Development Internship"],
            "teamName": "Team Red",
        },
    )
    assert res.status_code == 200
    assert res.json()["primaryRole"] == "BackendField"
    assert "FrontendField" in res.json()["alternativeRoles"]

    teams = {t["teamName"]: t for t in client.get("/api/teams/assessment").json()}
    assert set(teams["Team Red"]["classifications"]) == {"DiverseTeam", "BalancedTeam"}

    # Bad CSV rejected atomically
    bad_csv = (
        "studentID,studentName,rank1,rank2,rank3,skills,experience\n"
        "S901,ValidStudent,FrontendField,BackendField,UIUXField,React:4,Web\n"
        "S902,BadStudent,InvalidRole,BackendField,UIUXField,CSS:Intermediate,App\n"
    )
    bad_res = client.post(
        "/api/csv/upload/students",
        files={"file": ("students.csv", bad_csv.encode("utf-8"), "text/csv")},
    )
    assert bad_res.status_code == 400
    assert len(bad_res.json()["detail"]["errors"]) == 1
    assert "S901" not in {s["studentID"] for s in client.get("/api/students").json()}

    # Mixed numeric (1-5) and label (Beginner=1, Intermediate=3, Advanced=5) CSV import
    mixed_csv = (
        "studentID,studentName,rank1,rank2,rank3,skills,experience\n"
        "S910,LabelUser,FrontendField,BackendField,UIUXField,HTML:Beginner;CSS:Intermediate;React:Advanced,Campus\n"
        "S911,NumUser,BackendField,FrontendField,UIUXField,Python:5:BackendField;SQL:2:DatabaseField,API\n"
    )
    ok_mixed = client.post(
        "/api/csv/upload/students",
        files={"file": ("students.csv", mixed_csv.encode("utf-8"), "text/csv")},
    )
    assert ok_mixed.status_code == 200
    students = {s["studentID"]: s for s in client.get("/api/students").json()}
    lbl_skills = {sk["name"]: sk["proficiencyLevel"] for sk in students["S910"]["skills"]}
    assert lbl_skills == {"HTML": 1, "CSS": 3, "React": 5}
    num_skills = {sk["name"]: sk for sk in students["S911"]["skills"]}
    assert num_skills["Python"]["proficiencyLevel"] == 5
    assert num_skills["Python"]["supportsRole"] == "BackendField"
    assert num_skills["SQL"]["proficiencyLevel"] == 2

    # Sample CSV import
    sample_csv = (SAMPLES_DIR / "students.csv").read_bytes()
    ok_res = client.post(
        "/api/csv/upload/students",
        files={"file": ("students.csv", sample_csv, "text/csv")},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["imported"] == 5


def test_auto_generate_per_project_and_turtle_export(client: TestClient):
    client.post("/api/datasets/extended")
    prev = client.post("/api/auto-generate/preview?projectName=KBSE%20Extended%20Capstone")
    assert prev.status_code == 200
    data = prev.json()
    assert data["projectName"] == "KBSE Extended Capstone"
    assert data["teamSize"] == 5
    assert data["numTeamsGenerated"] == 1
    assert len(data["leftoverStudents"]) == 1
    assert data["optimizedMetrics"]["clashes"] == 0
    assert data["optimizedMetrics"]["missingRoles"] == 0

    apply_res = client.post(
        "/api/auto-generate/apply",
        json={
            "projectName": data["projectName"],
            "teams": [
                {
                    "teamName": t["teamName"],
                    "members": [
                        {"studentID": m["studentID"], "assignedRole": m["assignedRole"]}
                        for m in t["members"]
                    ],
                }
                for t in data["optimizedTeams"]
            ],
        },
    )
    assert apply_res.status_code == 200
    assert apply_res.json()["totalTeams"] == 3
    assert apply_res.json()["unassignedStudents"] == 1

    ttl_res = client.get("/api/export/turtle")
    assert ttl_res.status_code == 200
    assert ":Team_Alpha a :Team" in ttl_res.text
