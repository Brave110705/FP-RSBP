# TeamFit KBSE — Student Team Compatibility & Role Recommendation
Local demo web app powered by **Neo4j Cypher**, **FastAPI**, and **React + Vite**.
1. Ensure Docker (with `neo4j/docker-compose.yml`) or local Neo4j is available, plus Python 3.11+ and Node 20+.
2. Run `start.bat` (Windows) or `./start.sh` (Linux/macOS) from the project root.
3. Open **http://localhost:5173** and click **Load Section 6 demo dataset** or **Load extended dataset**.
4. Backend tests: `cd backend && PYTHONPATH=. .venv/Scripts/pytest tests/test_acceptance.py -v`
5. Protégé ontology remains unchanged in `ontology/team_compatibility.owl` (verify parity in **Parity** tab).
