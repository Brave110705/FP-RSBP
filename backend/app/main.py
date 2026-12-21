from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from . import services
from .db import close_driver, get_driver
from .models import (
    AutoGenerateApplyRequest,
    ProjectRequirementsUpdate,
    StudentCreate,
    StudentUpdate,
    TeamAssignIn,
    TeamCreate,
    WhatIfRequest,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = REPO_ROOT / "samples"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Apply neo4j/01_schema.cypher at startup as required
    try:
        services.apply_schema()
    except Exception:
        # Neo4j may still be booting when backend starts; dataset loaders also apply schema.
        pass
    yield
    close_driver()


app = FastAPI(
    title="TeamFit KBSE API",
    description="Knowledge-Based Student Team Compatibility Assessment & Role Recommendation System",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    try:
        driver = get_driver()
        driver.verify_connectivity()
        return {"status": "ok", "neo4j": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Neo4j unavailable: {exc}") from exc


@app.get("/api/dashboard")
def get_dashboard(projectName: Optional[str] = None):
    return services.get_dashboard(project_name=projectName)


@app.post("/api/datasets/full")
def load_full_kb(projectName: Optional[str] = None):
    return services.load_full_kb_dataset(project_name=projectName)


@app.post("/api/datasets/section6")
def load_section6():
    return services.load_section6_dataset()


@app.post("/api/datasets/extended")
def load_extended():
    return services.load_extended_dataset()


@app.post("/api/datasets/clear")
def clear_db():
    return services.clear_database()


@app.get("/api/roles")
def list_roles():
    return services.get_roles()


@app.get("/api/projects")
def list_projects():
    return services.get_projects()


@app.get("/api/project")
def get_project(projectName: Optional[str] = None):
    return services.get_project_info(project_name=projectName)


@app.put("/api/project/requirements")
def put_project_requirements(payload: ProjectRequirementsUpdate):
    return services.update_project_requirements(payload)


@app.get("/api/teams/assessment")
def get_team_assessment(projectName: Optional[str] = None):
    return services.get_team_assessment(project_name=projectName)


@app.get("/api/incompatible-assignments")
def get_incompatible_assignments(projectName: Optional[str] = None):
    return services.get_incompatible_assignments(project_name=projectName)


@app.get("/api/tie-breakers")
def get_tie_breakers(projectName: Optional[str] = None):
    return services.get_skill_tie_breakers(project_name=projectName)


@app.post("/api/teams")
def create_team(payload: TeamCreate):
    return services.create_team(payload)


@app.delete("/api/teams/{team_name}")
def delete_team(team_name: str):
    return services.delete_team(team_name)


@app.post("/api/teams/assign")
def assign_student(payload: TeamAssignIn):
    return services.assign_student(payload)


@app.get("/api/students")
def list_students(projectName: Optional[str] = None):
    return services.get_student_recommendations(project_name=projectName)


@app.post("/api/students")
def add_student(payload: StudentCreate):
    return services.create_student(payload)


@app.put("/api/students/{student_id}")
def edit_student(student_id: str, payload: StudentUpdate):
    return services.update_student(student_id, payload)


@app.delete("/api/students/{student_id}")
def remove_student(student_id: str):
    return services.delete_student(student_id)


@app.post("/api/csv/upload/{kind}")
async def upload_csv(
    kind: str, file: UploadFile = File(...), projectName: Optional[str] = None
):
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return services.import_csv(kind, text, project_name=projectName)


@app.get("/api/csv/samples/{kind}")
def download_sample_csv(kind: str):
    if kind not in {"students", "teams", "requirements"}:
        raise HTTPException(status_code=404, detail="Unknown sample CSV kind")
    path = SAMPLES_DIR / f"{kind}.csv"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample CSV file not found")
    return PlainTextResponse(
        path.read_text(encoding="utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{kind}.csv"'},
    )


@app.post("/api/whatif/simulate")
def simulate_what_if(payload: WhatIfRequest):
    return services.simulate_what_if(payload.changes, project_name=payload.projectName)


@app.post("/api/auto-generate/preview")
def preview_auto_generate(
    projectName: Optional[str] = None, include_baseline: bool = True, seed: int = 42
):
    return services.preview_auto_generate(
        project_name=projectName, include_baseline=include_baseline, seed=seed
    )


@app.post("/api/auto-generate/apply")
def apply_auto_generate(payload: AutoGenerateApplyRequest):
    return services.apply_auto_generate(payload)


@app.get("/api/suggestions")
def get_suggestions(projectName: Optional[str] = None):
    return services.get_suggestions(project_name=projectName)


@app.get("/api/graph")
def get_graph(
    projectName: Optional[str] = None,
    teamName: Optional[str] = None,
    studentID: Optional[str] = None,
):
    return services.get_graph_data(
        project_name=projectName, team_name=teamName, student_id=studentID
    )


@app.get("/api/parity")
def get_parity():
    return services.get_parity_check()


@app.get("/api/export/turtle")
def export_turtle():
    ttl = services.export_turtle()
    return PlainTextResponse(
        ttl,
        media_type="text/turtle",
        headers={"Content-Disposition": 'attachment; filename="team_compatibility_export.ttl"'},
    )
