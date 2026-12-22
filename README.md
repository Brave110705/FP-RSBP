# TeamFit KBSE — Student Team Compatibility & Role Recommendation

Localhost web application powered by **Neo4j Cypher**, **FastAPI**, and **React + Vite**, paired with the **Protégé OWL 2 + SWRL** ontology in [`ontology/team_compatibility.owl`](ontology/team_compatibility.owl).

---

## Prerequisites

- **Neo4j**: Either **Neo4j Desktop 2.3.1+** *or* **Docker Desktop** (for [`neo4j/docker-compose.yml`](neo4j/docker-compose.yml))
- **Python**: 3.11+
- **Node.js**: 20+

---

## 1. Set Up Neo4j (Choose One)

### Option A: Neo4j Desktop (2.x)
1. Open **Neo4j Desktop** and select or create a project.
2. Click **Create** to create a new **Instance** (Neo4j 5.x) with password **`kbse2026`**.
3. Click **Start** and wait until the instance is **Running** on `bolt://localhost:7687`.
   *(If your instance uses a different Bolt port or password, set `NEO4J_URI` / `NEO4J_PASSWORD` before starting the backend.)*

### Option B: Docker
1. Open **Docker Desktop** and wait until it says **Engine running**.
2. Start the Neo4j container:
   ```powershell
   docker compose -f neo4j/docker-compose.yml up -d
   ```
   This runs Neo4j 5 Community on `bolt://localhost:7687` (Browser: `http://localhost:7474`, credentials: `neo4j` / `kbse2026`).

---

## 2. Install Backend & Frontend Dependencies

### Backend (Python)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
*(On Linux/macOS, use `.venv/bin/python -m pip install -r requirements.txt`.)*

### Frontend (Node.js)
```powershell
cd frontend
npm install
```

---

## 3. Start the Application

### Quick Start
With Neo4j (or Docker Desktop) running, run from the project root:
- **Windows**: `.\start.bat`
- **Linux/macOS**: `./start.sh`

### Manual Start (Two Terminals)
1. **Terminal 1 — Backend** (`http://127.0.0.1:8000`, docs at `/docs`):
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Terminal 2 — Frontend** (`http://localhost:5173`):
   ```powershell
   cd frontend
   npm run dev -- --port 5173
   ```

---

## 4. Load Data & Explore

1. Open **http://localhost:5173** in your browser.
2. On the **Dashboard**, click one of the dataset buttons to seed Neo4j (or run immediately in read-only **Fallback Snapshot** mode if Neo4j is offline):
   - **Load full KB (50)** *(default: `neo4j/02_seed_data.cypher` — 50 students S001–S050, 4 projects, 9 teams, 6 roles, 10 skills, 4 experiences)*
   - **Section 6 (7)** *(`backend/seeds/section6_seed.cypher` — 7-student baseline + `Gita`)*
   - **Extended (14)** *(14-student, 4-role dataset with `capacity=2`)*

---

## 5. Tests & Protégé Ontology

- **Backend Acceptance Tests** (with Neo4j running):
  ```powershell
  cd backend
  $env:PYTHONPATH = "."
  .\.venv\Scripts\pytest.exe tests/test_acceptance.py -v
  ```
- **Protégé Ontology**: Open [`ontology/team_compatibility.owl`](ontology/team_compatibility.owl) in **Protégé Desktop** and run **Pellet** (or **SWRLTab → Drools + HermiT**). Compare live backend results against expected OWL inferences in the web app's **Parity** tab.
