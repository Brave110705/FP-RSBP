@echo off
setlocal
cd /d "%~dp0"

echo [1/3] Starting Neo4j...
where docker >nul 2>&1
if %errorlevel%==0 (
  docker compose -f neo4j\docker-compose.yml up -d
) else (
  powershell -NoProfile -Command "if (-not (Get-NetTCPConnection -LocalPort 7687 -ErrorAction SilentlyContinue)) { if (-not (Test-Path 'neo4j\.local-neo4j') -and (Test-Path \"$env:USERPROFILE\.Neo4jDesktop2\Cache\dbmss\neo4j-enterprise-2026.10.1\")) { Copy-Item -Recurse -Force \"$env:USERPROFILE\.Neo4jDesktop2\Cache\dbmss\neo4j-enterprise-2026.10.1\" 'neo4j\.local-neo4j' }; if (Test-Path 'neo4j\.local-neo4j') { Start-Process powershell -ArgumentList '-NoExit', '-Command', \"`$env:JAVA_HOME='$env:USERPROFILE\.Neo4jDesktop2\Cache\runtime\zulu25.38.107-ca-jre25.0.5-win_x64'; & 'neo4j\.local-neo4j\bin\neo4j.bat' console\" } else { Write-Host 'Start Neo4j via Docker or Neo4j Desktop on bolt://localhost:7687 (neo4j/kbse2026).' } }"
)

echo [2/3] Starting FastAPI backend on http://localhost:8000 ...
if not exist "backend\.venv\Scripts\python.exe" (
  python -m venv backend\.venv
  backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
)
start "TeamFit KBSE Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000"

echo [3/3] Starting React frontend on http://localhost:5173 ...
if not exist "frontend\node_modules" (
  pushd frontend && call npm install && popd
)
start "TeamFit KBSE Frontend" cmd /k "cd /d %~dp0frontend && npm run dev -- --port 5173"

echo App ready at http://localhost:5173 (API: http://localhost:8000/docs)
