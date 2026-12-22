from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from . import fallback_snapshot as fb
from . import services
from .db import (
    check_neo4j_status,
    close_driver,
    is_neo4j_online,
    mark_offline,
    reconnect_driver,
)
from .models import (
    AutoGenerateApplyRequest,
    ProjectCreate,
    ProjectRequirementsUpdate,
    StudentCreate,
    StudentUpdate,
    TeamAssignIn,
    TeamCreate,
    WhatIfRequest,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = REPO_ROOT / "samples"
PARITY_PATH = REPO_ROOT / "parity" / "owl_expected.json"

T = TypeVar("T")


def _with_fallback(live_fn: Callable[[], T], fallback_fn: Callable[[], T]) -> T:
    """Execute against live Neo4j when online; seamlessly fall back to 50-student snapshot when offline."""
    if is_neo4j_online():
        try:
            return live_fn()
        except HTTPException:
            raise
        except Exception as exc:
            mark_offline(f"Live Neo4j error ({type(exc).__name__}); switched to Fallback Snapshot.")
    return fallback_fn()


def _require_live_neo4j() -> None:
    """Guard write/mutation endpoints so offline Fallback Snapshot stays cleanly read-only."""
    if not is_neo4j_online():
        raise HTTPException(
            status_code=503,
            detail=(
                "Neo4j is currently offline (running in read-only Fallback Snapshot mode). "
                "Start Neo4j and click Reconnect to perform write or dataset mutations."
            ),
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if is_neo4j_online(force=True):
        try:
            services.apply_schema()
        except Exception:
            pass
    yield
    close_driver()


app = FastAPI(
    title="TeamFit KBSE API",
    description="Knowledge-Based Student Team Compatibility Assessment & Role Recommendation System",
    version="2.0.0",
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
    return check_neo4j_status(force=False)


@app.post("/api/health/reconnect")
def reconnect():
    status = reconnect_driver()
    if status["neo4j"] == "connected":
        try:
            services.apply_schema()
        except Exception:
            pass
    return status


@app.get("/api/technical-rules")
def get_technical_rules():
    return fb.get_technical_rules()


@app.get("/api/dashboard")
def get_dashboard(projectName: Optional[str] = None):
    def _live():
        data = services.get_dashboard(project_name=projectName)
        data["dataSource"] = "Live Neo4j"
        return data

    return _with_fallback(_live, lambda: fb.get_dashboard(project_name=projectName))


@app.post("/api/datasets/full")
def load_full_kb(projectName: Optional[str] = None):
    _require_live_neo4j()
    data = services.load_full_kb_dataset(project_name=projectName)
    data["dataSource"] = "Live Neo4j"
    return data


@app.post("/api/datasets/section6")
def load_section6():
    _require_live_neo4j()
    data = services.load_section6_dataset()
    data["dataSource"] = "Live Neo4j"
    return data


@app.post("/api/datasets/extended")
def load_extended():
    _require_live_neo4j()
    data = services.load_extended_dataset()
    data["dataSource"] = "Live Neo4j"
    return data


@app.post("/api/datasets/clear")
def clear_db():
    _require_live_neo4j()
    return services.clear_database()


@app.get("/api/roles")
def list_roles():
    return _with_fallback(services.get_roles, fb.get_roles)


@app.get("/api/projects")
def list_projects():
    return _with_fallback(services.get_projects, fb.get_projects)


@app.post("/api/projects", status_code=201)
def create_project(payload: ProjectCreate):
    _require_live_neo4j()
    return services.create_project(payload)


@app.delete("/api/projects/{project_name}")
def delete_project(project_name: str, force: bool = False):
    _require_live_neo4j()
    return services.delete_project(project_name, force=force)


@app.get("/api/project")
def get_project(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_project_info(project_name=projectName),
        lambda: fb.get_project_info(project_name=projectName),
    )


@app.put("/api/project/requirements")
def put_project_requirements(payload: ProjectRequirementsUpdate):
    _require_live_neo4j()
    return services.update_project_requirements(payload)


@app.get("/api/teams/assessment")
def get_team_assessment(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_team_assessment(project_name=projectName),
        lambda: fb.get_team_assessment(project_name=projectName),
    )


@app.get("/api/incompatible-assignments")
def get_incompatible_assignments(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_incompatible_assignments(project_name=projectName),
        lambda: fb.get_incompatible_assignments(project_name=projectName),
    )


@app.get("/api/tie-breakers")
def get_tie_breakers(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_skill_tie_breakers(project_name=projectName),
        lambda: fb.get_skill_tie_breakers(project_name=projectName),
    )


@app.post("/api/teams")
def create_team(payload: TeamCreate):
    _require_live_neo4j()
    return services.create_team(payload)


@app.delete("/api/teams/{team_name}")
def delete_team(team_name: str):
    _require_live_neo4j()
    return services.delete_team(team_name)


@app.post("/api/teams/assign")
def assign_student(payload: TeamAssignIn):
    _require_live_neo4j()
    return services.assign_student(payload)


@app.get("/api/students")
def list_students(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_student_recommendations(project_name=projectName),
        lambda: fb.get_student_recommendations(project_name=projectName),
    )


@app.post("/api/students")
def add_student(payload: StudentCreate):
    _require_live_neo4j()
    return services.create_student(payload)


@app.put("/api/students/{student_id}")
def edit_student(student_id: str, payload: StudentUpdate):
    _require_live_neo4j()
    return services.update_student(student_id, payload)


@app.delete("/api/students/{student_id}")
def remove_student(student_id: str):
    _require_live_neo4j()
    return services.delete_student(student_id)


@app.post("/api/csv/upload/{kind}")
async def upload_csv(
    kind: str, file: UploadFile = File(...), projectName: Optional[str] = None
):
    _require_live_neo4j()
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
    return _with_fallback(
        lambda: {
            **services.simulate_what_if(payload.changes, project_name=payload.projectName),
            "dataSource": "Live Neo4j",
        },
        lambda: fb.simulate_what_if(payload.changes, project_name=payload.projectName),
    )


@app.post("/api/auto-generate/preview")
def preview_auto_generate(
    projectName: Optional[str] = None, include_baseline: bool = True, seed: int = 42
):
    _require_live_neo4j()
    return services.preview_auto_generate(
        project_name=projectName, include_baseline=include_baseline, seed=seed
    )


@app.post("/api/auto-generate/apply")
def apply_auto_generate(payload: AutoGenerateApplyRequest):
    _require_live_neo4j()
    return services.apply_auto_generate(payload)


@app.get("/api/suggestions")
def get_suggestions(projectName: Optional[str] = None):
    return _with_fallback(
        lambda: services.get_suggestions(project_name=projectName),
        lambda: fb.get_suggestions(project_name=projectName),
    )


@app.get("/api/graph")
def get_graph(
    projectName: Optional[str] = None,
    teamName: Optional[str] = None,
    studentID: Optional[str] = None,
):
    return _with_fallback(
        lambda: services.get_graph_data(
            project_name=projectName, team_name=teamName, student_id=studentID
        ),
        lambda: fb.get_graph_data(
            project_name=projectName, team_name=teamName, student_id=studentID
        ),
    )


@app.get("/api/parity")
def get_parity():
    return _with_fallback(
        services.get_parity_check,
        lambda: fb.get_parity_check(PARITY_PATH),
    )


@app.get("/api/export/turtle")
def export_turtle():
    ttl = _with_fallback(services.export_turtle, fb.export_turtle)
    return PlainTextResponse(
        ttl,
        media_type="text/turtle",
        headers={"Content-Disposition": 'attachment; filename="team_compatibility_export.ttl"'},
    )
