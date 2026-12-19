# FP-RSBP — Student Team Compatibility Assessment & Role Recommendation

Knowledge-Based System Engineering Final Project

## Project Structure

- [`ontology/team_compatibility.owl`](ontology/team_compatibility.owl) — Protégé OWL 2 + SWRL ontology (classes, properties, OWL axioms, SWRL rules, and Section 6 test scenario individuals).
- [`neo4j/01_schema.cypher`](neo4j/01_schema.cypher) — Neo4j constraints and indexes.
- [`neo4j/02_seed_data.cypher`](neo4j/02_seed_data.cypher) — Seed data for the Section 6 scenario (`Andi`–`Fajar`, `Team Red`, `Team Blue`, `KBSE Final Project`).
- [`neo4j/03_queries.cypher`](neo4j/03_queries.cypher) — Graph diagnostics, clash/missing-role detection, and alternative role recommendation queries.
- [`neo4j/docker-compose.yml`](neo4j/docker-compose.yml) — Optional Docker setup for local Neo4j 5 Community.

## 1. Protégé Ontology Usage

1. Open **Protégé Desktop**.
2. Go to **File → Open...** and select `ontology/team_compatibility.owl`.
3. Choose a SWRL-capable reasoner (**Reasoner → Pellet** or **HermiT** — note: Pellet/Openllet executes the SWRL rules directly alongside OWL class axioms).
4. Click **Reasoner → Start reasoner**.
5. Expected inferences on the Section 6 scenario:
   - **Individual Recommendations**: `Andi`, `Budi`, `Deni` → `FrontendField_Role`; `Eka` → `BackendField_Role`; `Citra`, `Fajar` → `UIUXField_Role`.
   - **Team Classifications**:
     - `Team_Red` → `TeamWithInterestClash` and `TeamWithMissingRole`
     - `Team_Blue` → `DiverseTeam` and `BalancedTeam`

## 2. Neo4j Graph Database Usage

### Option A: Using Docker
```powershell
cd neo4j
docker compose up -d
```
Open Neo4j Browser at `http://localhost:7474` (User: `neo4j`, Password: `kbse2026`).

### Option B: Using Neo4j Desktop (2.x)
1. Open **Neo4j Desktop** and select or create a project.
2. Click **Create** to create a new **Instance** (choose a Neo4j 5.x version and set a password), then click **Start**.
3. Once running, click **Connect → Query** on the instance card (or open **Query** from the left sidebar).
4. Run the scripts in order in the Query editor:
   1. `neo4j/01_schema.cypher`
   2. `neo4j/02_seed_data.cypher`
   3. Any queries from `neo4j/03_queries.cypher`
