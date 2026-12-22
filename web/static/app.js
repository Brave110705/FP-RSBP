/**
 * TeamCompat Analytics — NodeXL-Inspired Network & Ontology Decision Support SPA
 * Endpoints: /api/dashboard, /api/graph, /api/simulate, /api/reconnect
 */

const state = {
  dashboard: null,
  graphData: null,
  network: null,
  physicsEnabled: true,
  activeTab: "overview",
  activeSheet: "students",
  projectFilter: "ALL",
  searchQuery: "",
  simMode: "replace",
  showTechnicalRules: false,
  draggedStudentID: null,
  studentSort: { col: "studentID", asc: true },
  teamSort: { col: "compatibilityScore", asc: false },
  pendingFocusNodeId: null,
};

// -------------------- Utilities --------------------

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function shortRole(roleName) {
  const map = {
    FrontendField: "Frontend",
    BackendField: "Backend",
    UIUXField: "UI/UX",
    DatabaseField: "Database",
    ProjectManagementField: "PM",
    QualityAssuranceField: "QA",
  };
  return map[roleName] || roleName || "—";
}

function scoreTone(score) {
  if (score >= 85) return { bar: "bg-emerald-600", text: "text-emerald-700", badge: "bg-emerald-50 text-emerald-800 border-emerald-200" };
  if (score >= 40) return { bar: "bg-amber-500", text: "text-amber-700", badge: "bg-amber-50 text-amber-800 border-amber-200" };
  return { bar: "bg-rose-600", text: "text-rose-700", badge: "bg-rose-50 text-rose-800 border-rose-200" };
}

function badgeClass(cls) {
  const styles = {
    BalancedTeam: "bg-emerald-50 text-emerald-800 border-emerald-200",
    DiverseTeam: "bg-teal-50 text-teal-800 border-teal-200",
    TeamWithInterestClash: "bg-rose-50 text-rose-800 border-rose-200",
    TeamWithMissingRole: "bg-amber-50 text-amber-800 border-amber-200",
    TeamWithUnderfilledRole: "bg-orange-50 text-orange-800 border-orange-200",
    HighlyIncompatibleAssignment: "bg-red-50 text-red-800 border-red-300",
  };
  return styles[cls] || "bg-slate-50 text-slate-700 border-slate-200";
}

function matchesSearch(haystack) {
  const q = state.searchQuery.trim().toLowerCase();
  if (!q) return true;
  return String(haystack || "").toLowerCase().includes(q);
}

function renderScoreBar(score) {
  const t = scoreTone(score);
  return `
    <div class="flex items-center gap-2 min-w-[110px]">
      <div class="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div class="h-full ${t.bar}" style="width: ${Math.max(0, Math.min(100, score))}%"></div>
      </div>
      <span class="font-mono-num text-xs font-semibold ${t.text} w-11 text-right">${score}/100</span>
    </div>
  `;
}

function renderTechnicalRuleBlock(ruleKey) {
  const rule = state.dashboard?.technicalRules?.[ruleKey];
  if (!rule) return "";
  return `
    <div class="bg-slate-900 text-slate-100 rounded-lg p-3.5 border border-slate-800 space-y-2.5">
      <div class="flex items-center justify-between">
        <span class="text-xs font-semibold text-slate-200">${escapeHtml(rule.title)}</span>
        <span class="text-[10px] font-mono-num uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">SWRL + Cypher 5</span>
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-3">
        <div class="bg-slate-950/70 rounded p-2.5 border border-slate-800">
          <div class="text-[10px] font-semibold uppercase text-amber-400 mb-1">OWL 2 / SWRL Rule</div>
          <pre class="tech-code text-slate-200">${escapeHtml(rule.swrl)}</pre>
        </div>
        <div class="bg-slate-950/70 rounded p-2.5 border border-slate-800">
          <div class="text-[10px] font-semibold uppercase text-sky-400 mb-1">Neo4j Cypher 5</div>
          <pre class="tech-code text-slate-200">${escapeHtml(rule.cypher)}</pre>
        </div>
      </div>
    </div>
  `;
}

// -------------------- Data Loading & Global Filters --------------------

function updateSourceBadge(source, sourceLabel, message) {
  const badge = document.getElementById("source-badge");
  const dot = document.getElementById("source-dot");
  const label = document.getElementById("source-label");
  const footer = document.getElementById("footer-status");

  label.textContent = sourceLabel;
  badge.title = message || sourceLabel;
  footer.textContent = message || sourceLabel;

  if (source === "neo4j") {
    badge.className = "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-emerald-50 text-emerald-800 border border-emerald-200";
    dot.className = "w-2 h-2 rounded-full bg-emerald-500";
  } else {
    badge.className = "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium bg-amber-50 text-amber-800 border border-amber-200";
    dot.className = "w-2 h-2 rounded-full bg-amber-500";
  }
}

function populateGlobalProjectFilter() {
  const sel = document.getElementById("global-project-filter");
  const current = state.projectFilter;
  sel.innerHTML =
    `<option value="ALL">All Projects (${state.dashboard.projects.length})</option>` +
    state.dashboard.projects
      .map((p) => `<option value="${escapeHtml(p.projectName)}">${escapeHtml(p.projectName)}</option>`)
      .join("");
  sel.value = current;
}

async function loadAllData() {
  const [dashRes, graphRes] = await Promise.all([
    fetch("/api/dashboard"),
    fetch("/api/graph"),
  ]);
  if (!dashRes.ok || !graphRes.ok) {
    throw new Error("Failed to load backend API data.");
  }
  state.dashboard = await dashRes.json();
  state.graphData = await graphRes.json();

  updateSourceBadge(
    state.dashboard.source,
    state.dashboard.sourceLabel,
    state.dashboard.statusMessage
  );

  const s = state.dashboard.summary;
  document.getElementById("header-meta").innerHTML = `
    <span>${s.totalStudents} Students</span><span>&middot;</span>
    <span>${s.totalTeams} Teams</span><span>&middot;</span>
    <span>${s.totalProjects} Projects</span><span>&middot;</span>
    <span>${s.totalSkills} Skills</span>
  `;

  populateGlobalProjectFilter();
  renderAllViews();
  initSimulatorControls();
  renderSimulatorDragBoard();

  document.getElementById("loading-state").classList.add("hidden");
  switchTab(state.activeTab);
}

function renderAllViews() {
  renderOverview();
  renderWorkbookTables();
  renderReasoning();
  if (state.activeTab === "graph") {
    renderGraph();
  }
}

// -------------------- Navigation --------------------

function switchTab(tabName) {
  state.activeTab = tabName;
  document.querySelectorAll(".tab-panel").forEach((el) => el.classList.add("hidden"));
  const target = document.getElementById(`tab-${tabName}`);
  if (target) target.classList.remove("hidden");

  document.querySelectorAll(".ws-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });

  if (tabName === "graph") {
    setTimeout(() => {
      renderGraph();
      if (state.pendingFocusNodeId) {
        focusGraphNode(state.pendingFocusNodeId);
        state.pendingFocusNodeId = null;
      }
    }, 40);
  }
}

// -------------------- TAB 1: OVERVIEW --------------------

function renderOverview() {
  const { summary, projects, teams, unassignedStudents } = state.dashboard;

  // Compact metric strip
  const kpis = [
    { label: "Students", value: summary.totalStudents, sub: `${summary.assignedStudents} assigned · ${summary.unassignedStudents} pool`, accent: "border-l-slate-700" },
    { label: "Teams", value: summary.totalTeams, sub: `${summary.balancedTeams} balanced · ${summary.clashingTeams} clashing`, accent: "border-l-indigo-600" },
    { label: "Avg Score", value: `${summary.averageScore}`, sub: "0–100 scale", accent: "border-l-emerald-600" },
    { label: "Incompatible", value: summary.incompatibleAssignments, sub: "Rank ≥ 3 assigned", accent: "border-l-rose-600" },
    { label: "Safe Swaps", value: summary.safeSwaps, sub: "mutually beneficial", accent: "border-l-emerald-500" },
    { label: "Unassigned", value: summary.unassignedStudents, sub: "filling missing roles", accent: "border-l-amber-500" },
  ];

  document.getElementById("kpi-grid").innerHTML = kpis
    .map(
      (k) => `
      <div class="bg-white border border-slate-200 border-l-2 ${k.accent} rounded-md px-3.5 py-2.5">
        <div class="text-[11px] font-medium text-slate-500">${escapeHtml(k.label)}</div>
        <div class="text-xl font-bold font-mono-num text-slate-900 mt-0.5">${escapeHtml(k.value)}</div>
        <div class="text-[11px] text-slate-400 truncate">${escapeHtml(k.sub)}</div>
      </div>`
    )
    .join("");

  // Unassigned Pool
  const filteredUnassigned = unassignedStudents.filter((u) => {
    const matchesProj =
      state.projectFilter === "ALL" ||
      u.suggestions.some((sg) => sg.projectName === state.projectFilter);
    const matchesQ = matchesSearch(`${u.studentID} ${u.studentName} ${u.primaryRole} ${u.suggestions.map((x) => x.targetTeam).join(" ")}`);
    return matchesProj && matchesQ;
  });

  document.getElementById("unassigned-count-pill").textContent = `${filteredUnassigned.length} of ${unassignedStudents.length} candidates`;
  document.getElementById("unassigned-pool-grid").innerHTML = filteredUnassigned.length
    ? filteredUnassigned
        .map((u) => {
          const best =
            u.suggestions.find((sg) => state.projectFilter === "ALL" || sg.projectName === state.projectFilter) ||
            u.suggestions[0];
          const replaceId = best?.suggestedReplace?.studentID || "";
          const replaceName = best?.suggestedReplace?.studentName || "";
          return `
            <div class="p-3.5 flex flex-col justify-between gap-2.5">
              <div>
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="font-semibold text-xs text-slate-900 truncate">${escapeHtml(u.studentName)}</span>
                    <span class="font-mono-num text-[10px] text-slate-400">${escapeHtml(u.studentID)}</span>
                  </div>
                  <span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">
                    ${escapeHtml(shortRole(u.primaryRole))}
                  </span>
                </div>
                <div class="mt-1.5 flex flex-wrap gap-1">
                  ${u.skills
                    .map(
                      (sk) =>
                        `<span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-slate-50 text-slate-600 border border-slate-200">${escapeHtml(sk.name)}:${sk.proficiencyLevel}</span>`
                    )
                    .join("")}
                </div>
              </div>
              <div class="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
                ${
                  best
                    ? `<div class="text-[11px] text-slate-600 truncate" title="${escapeHtml(best.targetTeam)} (${escapeHtml(best.missingRole)})">
                        Fit: <strong class="text-slate-900">${escapeHtml(best.targetTeam)}</strong>
                      </div>
                      <button onclick="launchSimFromQuickAction('${escapeHtml(best.targetTeam)}', '${escapeHtml(u.studentID)}', '${escapeHtml(replaceId)}')"
                              class="shrink-0 px-2 py-1 rounded border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-[11px] font-medium">
                        Sim${replaceName ? ` (${escapeHtml(replaceName)})` : ""} &rarr;
                      </button>`
                    : `<span class="text-[11px] text-slate-400">No missing role match</span>`
                }
              </div>
            </div>`;
        })
        .join("")
    : `<div class="p-4 text-xs text-slate-400 col-span-full">No unassigned students match the active filter.</div>`;

  // Teams grouped by Project
  const visibleProjects = projects.filter(
    (p) => state.projectFilter === "ALL" || p.projectName === state.projectFilter
  );

  const container = document.getElementById("projects-container");
  container.innerHTML = visibleProjects
    .map((proj) => {
      const projTeams = teams.filter((t) => {
        if (t.projectName !== proj.projectName) return false;
        const text = `${t.teamName} ${t.classifications.join(" ")} ${t.members.map((m) => `${m.studentID} ${m.studentName} ${m.primaryRole} ${m.assignedRole}`).join(" ")}`;
        return matchesSearch(text);
      });
      if (!projTeams.length) return "";

      return `
        <div class="space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2 pb-1.5 border-b border-slate-200">
            <div class="flex items-center gap-2">
              <span class="font-mono-num text-[11px] px-2 py-0.5 rounded bg-slate-900 text-white">${escapeHtml(proj.code || "Project")}</span>
              <h2 class="text-sm font-semibold text-slate-900">${escapeHtml(proj.projectName)}</h2>
              <span class="text-xs text-slate-400 hidden md:inline">&mdash; ${escapeHtml(proj.description || "")}</span>
            </div>
            <div class="flex flex-wrap gap-1">
              ${proj.requiredRoles
                .map(
                  (r) =>
                    `<span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-white text-slate-600 border border-slate-200">${escapeHtml(shortRole(r.role))}:${r.requiredCapacity}</span>`
                )
                .join("")}
            </div>
          </div>

          <div class="grid grid-cols-1 xl:grid-cols-2 gap-4">
            ${projTeams.map((t) => renderTeamCard(t)).join("")}
          </div>
        </div>`;
    })
    .join("") || `<div class="bg-white border border-slate-200 rounded-lg p-8 text-center text-xs text-slate-500">No teams match the current filter.</div>`;
}

function renderTeamCard(team) {
  const isBalanced = team.classifications.includes("BalancedTeam");
  const topBorder = isBalanced ? "border-t-emerald-500" : "border-t-rose-500";

  return `
    <div class="bg-white border border-slate-200 border-t-2 ${topBorder} rounded-lg flex flex-col">
      <!-- Card Header -->
      <div class="px-4 py-3 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
        <div class="min-w-0">
          <div class="flex items-center gap-2 flex-wrap">
            <h3 class="text-sm font-semibold text-slate-900">${escapeHtml(team.teamName)}</h3>
            <span class="font-mono-num text-[11px] text-slate-400">${team.members.length} members</span>
          </div>
          <div class="flex flex-wrap gap-1 mt-1.5">
            ${team.classifications
              .map(
                (cls) =>
                  `<span class="text-[10px] font-medium px-2 py-0.5 rounded border ${badgeClass(cls)}">${escapeHtml(cls)}</span>`
              )
              .join("")}
          </div>
        </div>
        <div class="w-36">${renderScoreBar(team.compatibilityScore)}</div>
      </div>

      <!-- Role Coverage Matrix -->
      <div class="px-4 py-2 bg-slate-50/70 border-b border-slate-100 flex flex-wrap gap-1.5">
        ${team.roleDistribution
          .map((rd) => {
            let cls = "bg-white text-emerald-700 border-emerald-200";
            if (rd.count > rd.capacity) cls = "bg-rose-50 text-rose-700 border-rose-300 font-semibold";
            else if (rd.count === 0) cls = "bg-amber-50 text-amber-800 border-dashed border-amber-400 font-semibold";
            return `<span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded border ${cls}" title="Primary interest: ${escapeHtml(rd.members.join(", ") || "None")}">
              ${escapeHtml(shortRole(rd.role))} ${rd.count}/${rd.capacity}
            </span>`;
          })
          .join("")}
      </div>

      <!-- Compact Member Table -->
      <div class="divide-y divide-slate-100">
        ${team.members.map((m) => renderMemberRow(m, team)).join("")}
      </div>

      <!-- Trace & Actions Footer -->
      <div class="mt-auto px-4 py-2.5 bg-slate-50/50 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
        <p class="text-[11px] text-slate-500 flex-1 min-w-[200px] leading-snug">${escapeHtml(team.reasoningTrace)}</p>
        <div class="flex items-center gap-1.5 shrink-0">
          <button onclick="inspectNodeInGraph('team:${escapeHtml(team.teamName)}')"
                  class="px-2 py-1 rounded border border-slate-200 bg-white hover:bg-slate-50 text-[11px] font-medium text-slate-700">
            Graph
          </button>
          ${
            !isBalanced
              ? `<button onclick="openSimulatorForTeam('${escapeHtml(team.teamName)}')"
                        class="px-2 py-1 rounded border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-[11px] font-medium text-indigo-700">
                  Simulate Fix &rarr;
                </button>`
              : ""
          }
        </div>
      </div>
    </div>
  `;
}

function renderMemberRow(m, team) {
  const isClashing = team.clashingRoles.includes(m.primaryRole);
  const rowBg = m.isIncompatibleAssignment ? "bg-red-50/40" : "";
  return `
    <div class="px-4 py-2 flex flex-wrap items-center justify-between gap-2 text-xs ${rowBg}">
      <div class="flex items-center gap-2 min-w-[140px]">
        <span class="font-mono-num text-[10px] text-slate-400">${escapeHtml(m.studentID)}</span>
        <button onclick="inspectNodeInGraph('student:${escapeHtml(m.studentID)}')" class="font-medium text-slate-900 hover:text-indigo-700 text-left">
          ${escapeHtml(m.studentName)}
        </button>
        ${
          m.isIncompatibleAssignment
            ? `<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-red-100 text-red-800 border border-red-200" title="HighlyIncompatibleAssignment">Incompatible R${m.assignedRoleRank}</span>`
            : isClashing
            ? `<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">Clash</span>`
            : ""
        }
      </div>

      <div class="flex items-center gap-1.5 flex-wrap text-[10px] font-mono-num">
        ${m.preferences
          .map((p) => {
            const cls =
              p.rank === 1
                ? isClashing
                  ? "bg-rose-50 text-rose-700 border-rose-200 font-semibold"
                  : "bg-slate-100 text-slate-800 border-slate-200 font-semibold"
                : "bg-white text-slate-500 border-slate-200";
            return `<span class="px-1.5 py-0.5 rounded border ${cls}">R${p.rank}:${escapeHtml(shortRole(p.role))}</span>`;
          })
          .join("")}
        <span class="px-1.5 py-0.5 rounded border ${
          m.isIncompatibleAssignment
            ? "bg-red-600 text-white border-red-700 font-semibold"
            : "bg-slate-800 text-white border-slate-800"
        }" title="Assigned Role">
          &rarr; ${escapeHtml(shortRole(m.assignedRole))}
        </span>
      </div>
    </div>
  `;
}

// -------------------- TAB 2: GRAPH EXPLORER (NodeXL Centerpiece) --------------------

function renderGraph() {
  if (!state.graphData || typeof vis === "undefined") return;

  const layoutMode = document.getElementById("graph-layout-select").value;
  const roleFilter = document.getElementById("graph-role-filter").value;
  const showLabels = document.getElementById("toggle-graph-labels").checked;
  const showSkills = document.getElementById("toggle-graph-skills").checked;
  const showProjects = document.getElementById("toggle-graph-projects").checked;
  const clashOnly = document.getElementById("toggle-graph-clashes").checked;
  const projectFilter = state.projectFilter;

  let filteredNodes = state.graphData.nodes.filter((n) => {
    if (!showSkills && n.group === "Skill") return false;
    if (!showProjects && n.group === "Project") return false;
    if (projectFilter !== "ALL" && n.project !== "ALL" && n.project !== projectFilter) return false;
    if (clashOnly && !n.isIssue) return false;
    if (roleFilter !== "ALL") {
      if (n.group === "Role" && n.roleTag !== roleFilter) return false;
      if (n.group === "Skill" && n.roleTag !== roleFilter) return false;
      if ((n.group === "Student" || n.group === "StudentIncompatible" || n.group === "Unassigned") && n.roleTag !== roleFilter) {
        // Keep if their assigned role matches roleFilter
        if (n.details?.assignedRole !== roleFilter) return false;
      }
    }
    return true;
  });

  let visibleIds = new Set(filteredNodes.map((n) => n.id));
  let filteredEdges = state.graphData.edges.filter((e) => {
    if (!visibleIds.has(e.from) || !visibleIds.has(e.to)) return false;
    if (!showSkills && (e.edgeType === "HAS_SKILL" || e.edgeType === "SUPPORTS_ROLE")) return false;
    if (projectFilter !== "ALL" && e.project !== "ALL" && e.project !== projectFilter) return false;
    if (clashOnly && !e.isIssue) return false;
    return true;
  });

  // Drop orphan Role/Team nodes when clashOnly or roleFilter is active
  if (clashOnly || roleFilter !== "ALL") {
    const connected = new Set();
    filteredEdges.forEach((e) => {
      connected.add(e.from);
      connected.add(e.to);
    });
    filteredNodes = filteredNodes.filter((n) => connected.has(n.id));
    visibleIds = new Set(filteredNodes.map((n) => n.id));
    filteredEdges = filteredEdges.filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to));
  }

  document.getElementById("graph-metrics-bar").textContent =
    `Visible: ${filteredNodes.length} vertices · ${filteredEdges.length} edges`;

  const q = state.searchQuery.trim().toLowerCase();

  // Compute circular coordinates when layout === 'circular'
  const circularPos = new Map();
  if (layoutMode === "circular") {
    const rings = [
      { filter: (n) => n.group === "Role" || n.group === "Project", radius: 190 },
      { filter: (n) => n.group === "TeamBalanced" || n.group === "TeamIssue", radius: 370 },
      { filter: (n) => n.group === "Student" || n.group === "StudentIncompatible" || n.group === "Unassigned", radius: 600 },
      { filter: (n) => n.group === "Skill", radius: 760 },
    ];
    rings.forEach(({ filter, radius }) => {
      const groupNodes = filteredNodes.filter(filter);
      groupNodes.forEach((n, idx) => {
        const angle = (2 * Math.PI * idx) / Math.max(1, groupNodes.length) - Math.PI / 2;
        circularPos.set(n.id, { x: Math.round(radius * Math.cos(angle)), y: Math.round(radius * Math.sin(angle)) });
      });
    });
  }

  const styledNodes = filteredNodes.map((n) => {
    const isMatch = q && `${n.label} ${n.details?.name || ""} ${n.details?.studentID || ""}`.toLowerCase().includes(q);
    const groupStyles = {
      Project: { color: { background: "#0f172a", border: "#0f172a" }, font: { color: "#ffffff", size: 11, face: "Inter" }, shape: "box", margin: 8, level: 0 },
      TeamBalanced: { color: { background: "#059669", border: "#047857" }, font: { color: "#ffffff", size: 11, face: "Inter" }, shape: "box", margin: 7, level: 1 },
      TeamIssue: { color: { background: "#dc2626", border: "#991b1b" }, font: { color: "#ffffff", size: 11, face: "Inter" }, shape: "box", margin: 7, level: 1 },
      Student: { color: { background: "#475569", border: "#334155" }, font: { color: "#0f172a", size: 10, face: "Inter" }, shape: "dot", size: 11, level: 2 },
      StudentIncompatible: { color: { background: "#dc2626", border: "#7f1d1d" }, borderWidth: 2.5, font: { color: "#991b1b", size: 10, bold: true, face: "Inter" }, shape: "dot", size: 14, level: 2 },
      Unassigned: { color: { background: "#4338ca", border: "#312e81" }, font: { color: "#312e81", size: 10, bold: true, face: "Inter" }, shape: "diamond", size: 14, level: 2 },
      Role: { color: { background: "#d97706", border: "#92400e" }, font: { color: "#ffffff", size: 11, bold: true, face: "Inter" }, shape: "box", margin: 6, level: 3 },
      Skill: { color: { background: "#0284c7", border: "#0369a1" }, font: { color: "#0369a1", size: 9, face: "Inter" }, shape: "dot", size: 8, level: 4 },
    };

    const base = groupStyles[n.group] || {};
    const pos = circularPos.get(n.id);
    return {
      id: n.id,
      label: showLabels ? n.label : "",
      title: n.label,
      ...base,
      ...(pos ? { x: pos.x, y: pos.y, fixed: false } : {}),
      ...(isMatch ? { borderWidth: 4, color: { background: "#4338ca", border: "#f59e0b" } } : {}),
    };
  });

  const styledEdges = filteredEdges.map((e) => {
    const edgeStyles = {
      PRIMARY_CLASH: { color: { color: "#dc2626" }, width: 2.4, arrows: "to", font: { color: "#b91c1c", size: 9, strokeWidth: 2, strokeColor: "#ffffff" } },
      MISSING_ROLE: { color: { color: "#d97706" }, width: 2.2, dashes: [6, 4], arrows: "to", font: { color: "#b45309", size: 9, strokeWidth: 2, strokeColor: "#ffffff" } },
      INCOMPATIBLE_ASSIGNMENT: { color: { color: "#991b1b" }, width: 2.2, dashes: [3, 3], arrows: "to", font: { color: "#991b1b", size: 9, strokeWidth: 2, strokeColor: "#ffffff" } },
      PRIMARY_BALANCED: { color: { color: "#10b981" }, width: 1.5, arrows: "to", font: { color: "#047857", size: 8, strokeWidth: 2, strokeColor: "#ffffff" } },
      HAS_MEMBER_BALANCED: { color: { color: "#6ee7b7" }, width: 1.2, arrows: "to", font: { size: 0 } },
      HAS_MEMBER: { color: { color: "#cbd5e1" }, width: 1.1, arrows: "to", font: { size: 0 } },
      SUGGESTED_FOR_TEAM: { color: { color: "#4338ca" }, width: 2.2, dashes: [5, 4], arrows: "to", font: { color: "#3730a3", size: 9, strokeWidth: 2, strokeColor: "#ffffff" } },
      PRIMARY_UNASSIGNED: { color: { color: "#6366f1" }, width: 1.6, arrows: "to", font: { size: 8, color: "#4338ca" } },
      REQUIRES_ROLE: { color: { color: "#94a3b8" }, width: 1, dashes: [2, 3], arrows: "to", font: { size: 0 } },
      BELONGS_TO_PROJECT: { color: { color: "#cbd5e1" }, width: 1, arrows: "to", font: { size: 0 } },
      HAS_SKILL: { color: { color: "#7dd3fc" }, width: 0.9, arrows: "to", font: { size: 0 } },
      SUPPORTS_ROLE: { color: { color: "#bae6fd" }, width: 0.9, dashes: true, arrows: "to", font: { size: 0 } },
    };
    const st = edgeStyles[e.edgeType] || { color: { color: "#cbd5e1" }, arrows: "to" };
    return {
      id: e.id,
      from: e.from,
      to: e.to,
      label: showLabels && st.font?.size > 0 ? e.label : "",
      smooth: { type: layoutMode === "hierarchical" ? "cubicBezier" : "continuous" },
      ...st,
    };
  });

  const container = document.getElementById("graph-canvas");
  const options = {
    interaction: { hover: true, tooltipDelay: 100 },
    layout:
      layoutMode === "hierarchical"
        ? { hierarchical: { enabled: true, direction: "UD", sortMethod: "directed", levelSeparation: 120, nodeSpacing: 95 } }
        : { hierarchical: { enabled: false } },
    physics:
      layoutMode === "circular"
        ? { enabled: false }
        : {
            enabled: state.physicsEnabled,
            barnesHut: { gravitationalConstant: -6200, centralGravity: 0.25, springLength: 135, springConstant: 0.035, damping: 0.16 },
            stabilization: { iterations: 150 },
          },
  };

  if (state.network) state.network.destroy();
  state.network = new vis.Network(
    container,
    { nodes: new vis.DataSet(styledNodes), edges: new vis.DataSet(styledEdges) },
    options
  );

  const nodeLookup = new Map(filteredNodes.map((n) => [n.id, n]));
  const edgeLookup = new Map(filteredEdges.map((e) => [e.id, e]));

  state.network.on("click", (params) => {
    if (params.nodes.length > 0) {
      const node = nodeLookup.get(params.nodes[0]);
      if (node) renderGraphNodeInspector(node, filteredEdges);
    } else if (params.edges.length > 0) {
      const edge = edgeLookup.get(params.edges[0]);
      if (edge) renderGraphEdgeInspector(edge);
    }
  });
}

function focusGraphNode(nodeId) {
  if (!state.network) return;
  try {
    state.network.selectNodes([nodeId]);
    state.network.focus(nodeId, { scale: 1.2, animation: { duration: 400 } });
    const raw = state.graphData.nodes.find((n) => n.id === nodeId);
    if (raw) renderGraphNodeInspector(raw, state.graphData.edges);
  } catch {
    // Node might be filtered out by current filter
  }
}

function renderGraphNodeInspector(node, allEdges) {
  const d = node.details || {};
  const degree = allEdges.filter((e) => e.from === node.id || e.to === node.id).length;
  document.getElementById("inspector-kind").textContent = d.type || "Vertex";
  const panel = document.getElementById("graph-detail-content");

  let rowsHtml = "";
  if (d.type === "Team") {
    rowsHtml = `
      <div class="space-y-3">
        <div>
          <div class="text-sm font-semibold text-slate-900">${escapeHtml(d.name)}</div>
          <div class="text-[11px] text-slate-500">${escapeHtml(d.project)} &middot; Degree: <span class="font-mono-num">${degree}</span></div>
        </div>
        ${renderScoreBar(d.compatibilityScore)}
        <div class="flex flex-wrap gap-1">
          ${(d.classifications || []).map((c) => `<span class="text-[10px] font-medium px-1.5 py-0.5 rounded border ${badgeClass(c)}">${escapeHtml(c)}</span>`).join("")}
        </div>
        <div class="p-2.5 rounded-md bg-slate-50 border border-slate-200 text-[11px] text-slate-700 leading-relaxed">
          <div class="text-[10px] font-semibold uppercase text-slate-400 mb-1">Reasoning Trace</div>
          ${escapeHtml(d.reasoningTrace)}
        </div>
        <table class="w-full text-[11px] border border-slate-200 rounded">
          <thead class="bg-slate-50 text-slate-500"><tr><th class="px-2 py-1 text-left">Role</th><th class="px-2 py-1 text-right">Count</th></tr></thead>
          <tbody class="divide-y divide-slate-100">
            ${(d.roleDistribution || [])
              .map(
                (r) => `<tr>
                  <td class="px-2 py-1">${escapeHtml(shortRole(r.role))}</td>
                  <td class="px-2 py-1 text-right font-mono-num ${r.count > r.capacity ? "text-rose-600 font-semibold" : r.count === 0 ? "text-amber-700 font-semibold" : "text-emerald-700"}">${r.count}/${r.capacity}</td>
                </tr>`
              )
              .join("")}
          </tbody>
        </table>
        ${
          !d.classifications.includes("BalancedTeam")
            ? `<button onclick="openSimulatorForTeam('${escapeHtml(d.name)}')" class="w-full py-1.5 rounded-md bg-slate-900 hover:bg-indigo-700 text-white text-xs font-medium">Simulate Fix &rarr;</button>`
            : ""
        }
      </div>`;
  } else if (d.type === "Student" || d.type === "UnassignedStudent") {
    rowsHtml = `
      <div class="space-y-3">
        <div>
          <div class="flex items-center justify-between">
            <span class="text-sm font-semibold text-slate-900">${escapeHtml(d.name)}</span>
            <span class="font-mono-num text-[11px] text-slate-400">${escapeHtml(d.studentID)}</span>
          </div>
          <div class="text-[11px] text-slate-500">${d.team ? `${escapeHtml(d.team)} · ${escapeHtml(d.project)}` : "Unassigned Pool"} &middot; Degree: <span class="font-mono-num">${degree}</span></div>
        </div>
        ${
          d.isIncompatibleAssignment
            ? `<div class="p-2 rounded bg-red-50 border border-red-200 text-[11px] text-red-800 font-medium">
                HighlyIncompatibleAssignment: ${escapeHtml(shortRole(d.assignedRole))} (Rank ${d.assignedRoleRank})
              </div>`
            : ""
        }
        <div class="p-2.5 rounded-md bg-slate-50 border border-slate-200 text-[11px] text-slate-700 leading-relaxed">
          ${escapeHtml(d.reasoningTrace)}
        </div>
        <div>
          <div class="text-[10px] font-semibold uppercase text-slate-400 mb-1">Preferences</div>
          <div class="space-y-1">
            ${(d.preferences || [])
              .map(
                (p) => `<div class="flex justify-between text-[11px] px-2 py-1 rounded bg-slate-50 border border-slate-100">
                  <span class="font-mono-num font-semibold text-slate-600">Rank ${p.rank}</span>
                  <span>${escapeHtml(p.roleLabel)}</span>
                </div>`
              )
              .join("")}
          </div>
        </div>
        <div>
          <div class="text-[10px] font-semibold uppercase text-slate-400 mb-1">Skills (1–5 Proficiency)</div>
          <div class="space-y-1.5">
            ${(d.skills || [])
              .map(
                (sk) => `<div>
                  <div class="flex justify-between text-[11px] mb-0.5">
                    <span>${escapeHtml(sk.label)}</span>
                    <span class="font-mono-num text-slate-500">${sk.proficiencyLevel}/5</span>
                  </div>
                  <div class="h-1 bg-slate-100 rounded-full overflow-hidden">
                    <div class="h-full bg-indigo-600" style="width:${(sk.proficiencyLevel / 5) * 100}%"></div>
                  </div>
                </div>`
              )
              .join("") || '<span class="text-slate-400">None</span>'}
          </div>
        </div>
        ${
          (d.experiences || []).length
            ? `<div><div class="text-[10px] font-semibold uppercase text-slate-400 mb-1">Experiences</div>
               <div class="flex flex-wrap gap-1">${d.experiences.map((ex) => `<span class="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">${escapeHtml(ex)}</span>`).join("")}</div></div>`
            : ""
        }
      </div>`;
  } else {
    rowsHtml = `
      <div class="space-y-3">
        <div>
          <div class="text-sm font-semibold text-slate-900">${escapeHtml(d.label || d.name)}</div>
          <div class="font-mono-num text-[11px] text-slate-400">${escapeHtml(d.name || "")} &middot; Degree: ${degree}</div>
        </div>
        ${d.description ? `<p class="text-[11px] text-slate-600">${escapeHtml(d.description)}</p>` : ""}
        ${d.supportsRole ? `<div class="p-2 rounded bg-slate-50 border border-slate-200 text-[11px]">Supports Role: <strong>${escapeHtml(d.supportsRoleLabel)}</strong></div>` : ""}
        ${d.requiredRoles ? `<div class="flex flex-wrap gap-1">${d.requiredRoles.map((r) => `<span class="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-700">${escapeHtml(shortRole(r))}</span>`).join("")}</div>` : ""}
      </div>`;
  }

  panel.innerHTML = rowsHtml;
}

function renderGraphEdgeInspector(edge) {
  const d = edge.details || {};
  document.getElementById("inspector-kind").textContent = "Edge";
  document.getElementById("graph-detail-content").innerHTML = `
    <div class="space-y-3">
      <div>
        <div class="text-[10px] font-semibold uppercase text-slate-400">Relationship Type</div>
        <div class="font-mono-num text-xs font-semibold text-slate-900 mt-0.5">${escapeHtml(d.type || edge.edgeType)}</div>
      </div>
      <div class="p-2.5 rounded-md bg-slate-50 border border-slate-200 space-y-1.5 text-[11px]">
        <div class="flex justify-between"><span class="text-slate-400">Source</span><span class="font-medium text-slate-800">${escapeHtml(d.from || edge.from)}</span></div>
        <div class="flex justify-between"><span class="text-slate-400">Target</span><span class="font-medium text-slate-800">${escapeHtml(d.to || edge.to)}</span></div>
      </div>
      <p class="text-[11px] text-slate-700 leading-relaxed">${escapeHtml(d.summary || "")}</p>
    </div>
  `;
}

// -------------------- TAB 3: TEAMS & STUDENTS (NodeXL Workbook Tables) --------------------

function renderWorkbookTables() {
  const statusFilter = document.getElementById("table-status-filter").value;
  const roleFilter = document.getElementById("table-role-filter").value;

  // Students sheet
  let students = state.dashboard.students.filter((s) => {
    if (state.projectFilter !== "ALL") {
      if (s.teamName && s.projectName !== state.projectFilter) return false;
      if (!s.teamName) {
        const u = state.dashboard.unassignedStudents.find((x) => x.studentID === s.studentID);
        if (!u || !u.suggestions.some((sg) => sg.projectName === state.projectFilter)) return false;
      }
    }
    if (roleFilter !== "ALL" && s.primaryRole !== roleFilter) return false;
    if (statusFilter === "INCOMPATIBLE" && !s.isIncompatibleAssignment) return false;
    if (statusFilter === "CLASH" && !s.isClashingMember) return false;
    if (statusFilter === "UNASSIGNED" && s.teamName) return false;
    if (statusFilter === "ALIGNED" && (!s.teamName || s.isIncompatibleAssignment || s.isClashingMember)) return false;

    const hay = `${s.studentID} ${s.studentName} ${s.teamName || "Unassigned"} ${s.projectName || ""} ${s.primaryRole} ${s.assignedRole || ""} ${s.skills.map((x) => x.name).join(" ")}`;
    return matchesSearch(hay);
  });

  const { col, asc } = state.studentSort;
  students.sort((a, b) => {
    const va = String(a[col] || "ZZZ").toLowerCase();
    const vb = String(b[col] || "ZZZ").toLowerCase();
    return asc ? va.localeCompare(vb) : vb.localeCompare(va);
  });

  document.getElementById("sheet-students-count").textContent = students.length;
  document.getElementById("students-table-body").innerHTML = students
    .map((s) => {
      const r2 = s.preferences.find((p) => p.rank === 2);
      const r3 = s.preferences.find((p) => p.rank === 3);
      let statusBadge = `<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">Aligned</span>`;
      if (!s.teamName) {
        statusBadge = `<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200">Unassigned</span>`;
      } else if (s.isIncompatibleAssignment) {
        statusBadge = `<span class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-red-50 text-red-700 border border-red-200">Incompatible R${s.assignedRoleRank}</span>`;
      } else if (s.isClashingMember) {
        statusBadge = `<span class="text-[10px] font-medium px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">Clashing</span>`;
      }

      return `
        <tr class="hover:bg-slate-50/80">
          <td class="px-3.5 py-2 font-mono-num text-slate-500">${escapeHtml(s.studentID)}</td>
          <td class="px-3.5 py-2 font-medium text-slate-900">${escapeHtml(s.studentName)}</td>
          <td class="px-3.5 py-2 text-slate-700">${s.teamName ? escapeHtml(s.teamName) : '<span class="text-slate-400">—</span>'}</td>
          <td class="px-3.5 py-2 text-slate-500">${s.projectName ? escapeHtml(s.projectName) : '<span class="text-slate-400">—</span>'}</td>
          <td class="px-3.5 py-2 font-medium text-slate-800">${escapeHtml(shortRole(s.primaryRole))}</td>
          <td class="px-3.5 py-2 font-mono-num text-[11px] text-slate-500">${r2 ? escapeHtml(shortRole(r2.role)) : "—"} / ${r3 ? escapeHtml(shortRole(r3.role)) : "—"}</td>
          <td class="px-3.5 py-2 font-mono-num text-[11px] ${s.isIncompatibleAssignment ? "text-red-700 font-semibold" : "text-slate-700"}">${s.assignedRole ? escapeHtml(shortRole(s.assignedRole)) : "—"}</td>
          <td class="px-3.5 py-2">${statusBadge}</td>
          <td class="px-3.5 py-2 font-mono-num text-[10px] text-slate-500">${s.skills.map((sk) => `${escapeHtml(sk.name)}:${sk.proficiencyLevel}`).join(", ")}</td>
          <td class="px-3.5 py-2 text-right whitespace-nowrap">
            <button onclick="inspectNodeInGraph('student:${escapeHtml(s.studentID)}')" class="px-2 py-0.5 rounded border border-slate-200 hover:bg-slate-100 text-[11px] text-slate-700">Graph</button>
          </td>
        </tr>`;
    })
    .join("");

  // Teams sheet
  let teams = state.dashboard.teams.filter((t) => {
    if (state.projectFilter !== "ALL" && t.projectName !== state.projectFilter) return false;
    return matchesSearch(`${t.teamName} ${t.projectName} ${t.classifications.join(" ")} ${t.clashingRoles.join(" ")} ${t.missingRoles.join(" ")}`);
  });

  const ts = state.teamSort;
  teams.sort((a, b) => {
    const va = ts.col === "members" ? a.members.length : a[ts.col];
    const vb = ts.col === "members" ? b.members.length : b[ts.col];
    if (typeof va === "number") return ts.asc ? va - vb : vb - va;
    return ts.asc ? String(va).localeCompare(String(vb)) : String(vb).localeCompare(String(va));
  });

  document.getElementById("sheet-teams-count").textContent = teams.length;
  document.getElementById("teams-table-body").innerHTML = teams
    .map(
      (t) => `
      <tr class="hover:bg-slate-50/80">
        <td class="px-4 py-2.5 font-semibold text-slate-900">${escapeHtml(t.teamName)}</td>
        <td class="px-4 py-2.5 text-slate-600">${escapeHtml(t.projectName)}</td>
        <td class="px-4 py-2.5 font-mono-num text-slate-600">${t.members.length}</td>
        <td class="px-4 py-2.5">${renderScoreBar(t.compatibilityScore)}</td>
        <td class="px-4 py-2.5"><div class="flex flex-wrap gap-1">${t.classifications.map((c) => `<span class="text-[10px] px-1.5 py-0.5 rounded border ${badgeClass(c)}">${escapeHtml(c)}</span>`).join("")}</div></td>
        <td class="px-4 py-2.5 font-mono-num text-[11px] text-rose-700">${t.clashingRoles.map(shortRole).join(", ") || "—"}</td>
        <td class="px-4 py-2.5 font-mono-num text-[11px] text-amber-700">${t.missingRoles.map(shortRole).join(", ") || "—"}</td>
        <td class="px-4 py-2.5 text-[11px] text-red-700">${t.incompatibleAssignments.map((i) => escapeHtml(i.studentName)).join(", ") || "—"}</td>
        <td class="px-4 py-2.5 text-right whitespace-nowrap space-x-1">
          <button onclick="inspectNodeInGraph('team:${escapeHtml(t.teamName)}')" class="px-2 py-0.5 rounded border border-slate-200 hover:bg-slate-100 text-[11px] text-slate-700">Graph</button>
          <button onclick="openSimulatorForTeam('${escapeHtml(t.teamName)}')" class="px-2 py-0.5 rounded border border-indigo-200 bg-indigo-50 hover:bg-indigo-100 text-[11px] text-indigo-700">Simulate</button>
        </td>
      </tr>`
    )
    .join("");
}

// -------------------- TAB 4: EXPLAINABLE REASONING --------------------

function renderReasoning() {
  const teams = state.dashboard.teams.filter(
    (t) => state.projectFilter === "ALL" || t.projectName === state.projectFilter
  );
  const tieBreakers = state.dashboard.tieBreakers.filter(
    (r) => state.projectFilter === "ALL" || r.project === state.projectFilter
  );
  const incompatible = state.dashboard.incompatibleAssignments.filter(
    (i) => state.projectFilter === "ALL" || i.project === state.projectFilter
  );
  const swaps = state.dashboard.crossTeamSwaps.filter(
    (sw) => state.projectFilter === "ALL" || sw.project === state.projectFilter
  );

  // 1. Reasoning Traces
  document.getElementById("reasoning-traces-grid").innerHTML = teams
    .map(
      (t) => `
      <div class="bg-white border border-slate-200 rounded-lg p-3.5 space-y-2">
        <div class="flex items-center justify-between gap-2">
          <div>
            <span class="font-semibold text-xs text-slate-900">${escapeHtml(t.teamName)}</span>
            <span class="text-[11px] text-slate-400 ml-1.5">${escapeHtml(t.projectName)}</span>
          </div>
          <div class="w-28">${renderScoreBar(t.compatibilityScore)}</div>
        </div>
        <div class="flex flex-wrap gap-1">
          ${t.classifications.map((c) => `<span class="text-[10px] px-1.5 py-0.5 rounded border ${badgeClass(c)}">${escapeHtml(c)}</span>`).join("")}
        </div>
        <p class="text-[11px] text-slate-600 leading-relaxed">${escapeHtml(t.reasoningTrace)}</p>
      </div>`
    )
    .join("");

  // 2. Skill-Based Tie-Breaker
  const groups = new Map();
  for (const row of tieBreakers) {
    const key = `${row.team}|${row.clashingRole}|${row.candidateMissingRole}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }

  document.getElementById("tiebreaker-container").innerHTML = Array.from(groups.values())
    .map((rows) => {
      const head = rows[0];
      return `
        <div class="bg-white border border-slate-200 rounded-lg p-3.5 space-y-2.5">
          <div class="flex items-center justify-between border-b border-slate-100 pb-2 text-xs">
            <div class="font-semibold text-slate-900">
              ${escapeHtml(head.team)}:
              <span class="text-rose-700">${escapeHtml(shortRole(head.clashingRole))} Clash</span>
              &rarr; Fill <span class="text-indigo-700">${escapeHtml(shortRole(head.candidateMissingRole))}</span>
            </div>
            <span class="text-[11px] text-slate-400">${escapeHtml(head.project)}</span>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            ${rows
              .map((r) => {
                const isRec = r.tieBreakerRecommendation.startsWith("Recommended");
                return `
                  <div class="rounded-md border p-2.5 space-y-2 ${isRec ? "border-emerald-300 bg-emerald-50/30" : "border-slate-200 bg-slate-50/40"}">
                    <div class="flex items-center justify-between gap-1">
                      <span class="font-semibold text-xs text-slate-900">${escapeHtml(r.student)} <span class="font-mono-num text-[10px] text-slate-400">${escapeHtml(r.studentID)}</span></span>
                      <span class="text-[10px] font-medium px-1.5 py-0.5 rounded border ${isRec ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-white text-slate-600 border-slate-200"}">
                        ${isRec ? "Pivot" : "Keep"}
                      </span>
                    </div>
                    <div class="text-[11px] text-slate-600 space-y-1">
                      <div class="flex justify-between">
                        <span>${escapeHtml(shortRole(r.clashingRole))} Skill</span>
                        <span class="font-mono-num font-semibold">${r.clashRoleSkillAvg}/5</span>
                      </div>
                      <div class="flex justify-between">
                        <span>${escapeHtml(shortRole(r.candidateMissingRole))} Skill (R${r.prefRankForMissingRole ?? "—"})</span>
                        <span class="font-mono-num font-semibold ${r.missingRoleSkillAvg >= 3 ? "text-emerald-700" : "text-slate-600"}">${r.missingRoleSkillAvg}/5</span>
                      </div>
                    </div>
                    <div class="text-[10px] text-slate-500 truncate" title="${escapeHtml(r.tieBreakerRecommendation)}">${escapeHtml(r.tieBreakerRecommendation)}</div>
                  </div>`;
              })
              .join("")}
          </div>
        </div>`;
    })
    .join("");

  // 3. Incompatible Assignments
  document.getElementById("incompatible-list").innerHTML = incompatible.length
    ? incompatible
        .map(
          (inc) => `
          <div class="bg-white border border-slate-200 border-l-2 border-l-red-600 rounded-md px-3.5 py-2.5 flex items-center justify-between gap-3">
            <div class="text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-semibold text-slate-900">${escapeHtml(inc.student)}</span>
                <span class="font-mono-num text-[10px] text-slate-400">${escapeHtml(inc.studentID)}</span>
                <span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded bg-red-50 text-red-700 border border-red-200">Rank ${inc.preferenceRank}</span>
              </div>
              <p class="text-[11px] text-slate-500 mt-0.5">
                ${escapeHtml(inc.team)} (${escapeHtml(inc.project)}) &mdash; assigned <strong>${escapeHtml(shortRole(inc.assignedRole))}</strong>
              </p>
            </div>
            <button onclick="openSimulatorForTeam('${escapeHtml(inc.team)}')" class="shrink-0 px-2.5 py-1 rounded border border-slate-200 hover:bg-slate-50 text-[11px] font-medium text-slate-700">
              Fix &rarr;
            </button>
          </div>`
        )
        .join("")
    : `<div class="bg-white border border-slate-200 rounded-md p-4 text-xs text-slate-500">No incompatible assignments in this filter.</div>`;

  // 4. Cross-Team Swaps (Safe swaps shown first!)
  document.getElementById("swaps-list").innerHTML = swaps.length
    ? swaps
        .slice(0, 8)
        .map(
          (sw) => `
          <div class="bg-white border border-slate-200 border-l-2 ${sw.isSafe ? "border-l-emerald-600" : "border-l-rose-500"} rounded-md px-3.5 py-2.5 flex items-center justify-between gap-3">
            <div class="text-xs space-y-0.5">
              <div class="font-medium text-slate-900">
                ${escapeHtml(sw.moveOutStudent)} (${escapeHtml(sw.clashingTeam)}) &harr; ${escapeHtml(sw.moveInStudent)} (${escapeHtml(sw.partnerTeam)})
              </div>
              <div class="flex items-center gap-2 text-[11px]">
                <span class="font-mono-num text-slate-500">${escapeHtml(shortRole(sw.moveOutPrimaryRole))} &harr; ${escapeHtml(shortRole(sw.fillsMissingRole))}</span>
                <span class="text-[10px] font-semibold px-1.5 py-0.5 rounded border ${sw.isSafe ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-rose-50 text-rose-800 border-rose-200"}">
                  ${sw.isSafe ? "Safe Swap" : "Unsafe"}
                </span>
              </div>
            </div>
            <button onclick="launchSwapPreset('${escapeHtml(sw.clashingTeam)}', '${escapeHtml(sw.moveOutStudentID)}', '${escapeHtml(sw.partnerTeam)}', '${escapeHtml(sw.moveInStudentID)}')"
                    class="shrink-0 px-2.5 py-1 rounded border border-slate-200 hover:bg-slate-50 text-[11px] font-medium text-slate-700">
              Test
            </button>
          </div>`
        )
        .join("")
    : `<div class="bg-white border border-slate-200 rounded-md p-4 text-xs text-slate-500">No cross-team swap candidates in this filter.</div>`;

  document.querySelectorAll(".tech-rule-box").forEach((box) => {
    box.innerHTML = renderTechnicalRuleBlock(box.dataset.rule);
    box.classList.toggle("hidden", !state.showTechnicalRules);
  });
  document.getElementById("sim-tech-rule").innerHTML = renderTechnicalRuleBlock("what_if_simulation");
}

// -------------------- TAB 5: WHAT-IF STUDIO --------------------

function initSimulatorControls() {
  const teams = state.dashboard.teams;
  const opts = teams
    .map((t) => `<option value="${escapeHtml(t.teamName)}">${escapeHtml(t.teamName)} (${escapeHtml(t.projectName)} · ${t.compatibilityScore}/100)</option>`)
    .join("");
  const targetSel = document.getElementById("sim-target-team");
  const partnerSel = document.getElementById("sim-partner-team");
  targetSel.innerHTML = opts;
  partnerSel.innerHTML = opts;
  targetSel.value = "Team Red";
  partnerSel.value = "Team Silver";
  refreshSimulatorStudentDropdowns();
}

function refreshSimulatorStudentDropdowns() {
  const targetTeam = state.dashboard.teamsByName[document.getElementById("sim-target-team").value];
  const partnerTeam = state.dashboard.teamsByName[document.getElementById("sim-partner-team").value];

  document.getElementById("sim-remove-student").innerHTML = (targetTeam?.members || [])
    .map(
      (m) =>
        `<option value="${escapeHtml(m.studentID)}">${escapeHtml(m.studentName)} (${escapeHtml(m.studentID)}) · R1 ${escapeHtml(shortRole(m.primaryRole))}${m.isIncompatibleAssignment ? " [Incompatible]" : ""}</option>`
    )
    .join("");

  const incoming = [
    ...state.dashboard.unassignedStudents,
    ...state.dashboard.students.filter((s) => s.teamName && s.teamName !== targetTeam?.teamName),
  ];
  document.getElementById("sim-add-student").innerHTML = incoming
    .map(
      (s) =>
        `<option value="${escapeHtml(s.studentID)}">${escapeHtml(s.studentName)} (${escapeHtml(s.studentID)}) · R1 ${escapeHtml(shortRole(s.primaryRole))} [${s.teamName ? escapeHtml(s.teamName) : "Unassigned"}]</option>`
    )
    .join("");

  document.getElementById("sim-partner-student").innerHTML = (partnerTeam?.members || [])
    .map(
      (m) =>
        `<option value="${escapeHtml(m.studentID)}">${escapeHtml(m.studentName)} (${escapeHtml(m.studentID)}) · R1 ${escapeHtml(shortRole(m.primaryRole))}</option>`
    )
    .join("");
}

function setSimMode(mode) {
  state.simMode = mode;
  document.querySelectorAll(".sim-mode-btn").forEach((btn) => {
    const active = btn.dataset.mode === mode;
    btn.className = active
      ? "sim-mode-btn py-1.5 rounded text-xs font-semibold bg-white text-slate-900 border border-slate-200"
      : "sim-mode-btn py-1.5 rounded text-xs font-medium text-slate-600";
  });
  document.getElementById("sim-remove-wrap").classList.toggle("hidden", mode === "assign");
  document.getElementById("sim-add-wrap").classList.toggle("hidden", mode === "swap");
  document.getElementById("sim-partner-wrap").classList.toggle("hidden", mode !== "swap");
  document.getElementById("sim-remove-label").textContent =
    mode === "swap" ? "Target Team Member" : "Member to Replace";
}

function renderSimulatorDragBoard() {
  const dragSrc = document.getElementById("sim-drag-source");
  dragSrc.innerHTML = state.dashboard.unassignedStudents
    .map(
      (u) => `
      <div draggable="true" data-student-id="${escapeHtml(u.studentID)}"
           class="draggable-student inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-indigo-50 text-indigo-900 border border-indigo-200 text-[11px] font-medium">
        <span class="font-mono-num text-indigo-400">${escapeHtml(u.studentID)}</span>
        <span class="font-semibold">${escapeHtml(u.studentName)}</span>
        <span class="text-[10px] px-1 py-0.2 rounded bg-white text-indigo-700 border border-indigo-200">${escapeHtml(shortRole(u.primaryRole))}</span>
      </div>`
    )
    .join("");

  dragSrc.querySelectorAll(".draggable-student").forEach((el) => {
    el.addEventListener("dragstart", (e) => {
      state.draggedStudentID = el.dataset.studentId;
      el.classList.add("dragging");
      e.dataTransfer.setData("text/plain", el.dataset.studentId);
    });
    el.addEventListener("dragend", () => el.classList.remove("dragging"));
  });

  const dropContainer = document.getElementById("sim-drop-teams");
  dropContainer.innerHTML = state.dashboard.teams
    .map(
      (t) => `
      <div class="drop-target border border-dashed border-slate-300 rounded-md p-2 bg-slate-50/60 space-y-1.5"
           data-drop-team="${escapeHtml(t.teamName)}">
        <div class="flex items-center justify-between text-[11px]">
          <span class="font-semibold text-slate-800">${escapeHtml(t.teamName)}</span>
          <span class="font-mono-num font-semibold ${scoreTone(t.compatibilityScore).text}">${t.compatibilityScore}/100</span>
        </div>
        <div class="flex flex-wrap gap-1">
          ${t.members
            .map(
              (m) => `
              <span class="drop-target text-[10px] px-1.5 py-0.5 rounded border ${
                m.isIncompatibleAssignment ? "bg-red-50 border-red-300 text-red-800 font-semibold" : "bg-white border-slate-200 text-slate-700"
              }"
              data-drop-team="${escapeHtml(t.teamName)}"
              data-drop-member="${escapeHtml(m.studentID)}"
              title="Drop unassigned student here to replace ${escapeHtml(m.studentName)}">
                ${escapeHtml(m.studentName)}
              </span>`
            )
            .join("")}
        </div>
      </div>`
    )
    .join("");

  dropContainer.querySelectorAll(".drop-target").forEach((zone) => {
    zone.addEventListener("dragover", (e) => {
      e.preventDefault();
      e.stopPropagation();
      zone.classList.add("drag-over");
    });
    zone.addEventListener("dragleave", (e) => {
      e.stopPropagation();
      zone.classList.remove("drag-over");
    });
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      e.stopPropagation();
      zone.classList.remove("drag-over");
      const incomingId = e.dataTransfer.getData("text/plain") || state.draggedStudentID;
      const teamName = zone.dataset.dropTeam;
      const memberId = zone.dataset.dropMember;
      if (!incomingId || !teamName) return;

      if (memberId) {
        setSimMode("replace");
        document.getElementById("sim-target-team").value = teamName;
        refreshSimulatorStudentDropdowns();
        document.getElementById("sim-remove-student").value = memberId;
        document.getElementById("sim-add-student").value = incomingId;
        executeSimulation({ mode: "replace", targetTeam: teamName, removeStudentID: memberId, addStudentID: incomingId });
      } else {
        setSimMode("assign");
        document.getElementById("sim-target-team").value = teamName;
        refreshSimulatorStudentDropdowns();
        document.getElementById("sim-add-student").value = incomingId;
        executeSimulation({ mode: "assign", targetTeam: teamName, addStudentID: incomingId });
      }
    });
  });
}

async function executeSimulation(payload) {
  const panel = document.getElementById("sim-results-panel");
  panel.innerHTML = `<div class="py-16 text-center text-xs text-slate-400">Evaluating non-destructive What-If scenario...</div>`;
  try {
    const res = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Simulation failed");
    renderSimulationResult(data);
  } catch (err) {
    panel.innerHTML = `<div class="p-3.5 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800">${escapeHtml(err.message)}</div>`;
  }
}

function renderSimulationResult(res) {
  const deltaBadge =
    res.netScoreDelta > 0
      ? `<span class="font-mono-num text-xs font-semibold px-2.5 py-1 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">Net +${res.netScoreDelta} pts</span>`
      : res.netScoreDelta < 0
      ? `<span class="font-mono-num text-xs font-semibold px-2.5 py-1 rounded bg-rose-50 text-rose-800 border border-rose-200">Net ${res.netScoreDelta} pts</span>`
      : `<span class="font-mono-num text-xs font-semibold px-2.5 py-1 rounded bg-amber-50 text-amber-800 border border-amber-200">Net 0 pts</span>`;

  document.getElementById("sim-results-panel").innerHTML = `
    <div class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200">
        <div>
          <div class="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Read-Only Simulation (${escapeHtml(res.sourceLabel)})</div>
          <h3 class="text-sm font-semibold text-slate-900 mt-0.5">${escapeHtml(res.scenario)}</h3>
        </div>
        ${deltaBadge}
      </div>

      ${res.comparisons
        .map((c) => {
          const dClass = c.scoreDelta > 0 ? "text-emerald-700" : c.scoreDelta < 0 ? "text-rose-700" : "text-slate-500";
          const dText = c.scoreDelta > 0 ? `+${c.scoreDelta}` : `${c.scoreDelta}`;
          return `
            <div class="border border-slate-200 rounded-lg p-3.5 space-y-3 bg-slate-50/40">
              <div class="flex items-center justify-between">
                <div class="text-xs font-semibold text-slate-900">${escapeHtml(c.teamName)} <span class="font-normal text-slate-500">(${escapeHtml(c.projectName)})</span></div>
                <span class="font-mono-num text-xs font-semibold ${dClass}">Delta: ${dText} pts</span>
              </div>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                ${renderBeforeAfterBox("Before (Current)", c.before, false)}
                ${renderBeforeAfterBox("After (Simulated)", c.after, true)}
              </div>
            </div>`;
        })
        .join("")}
    </div>
  `;
}

function renderBeforeAfterBox(title, snap, isAfter) {
  return `
    <div class="border ${isAfter ? "border-indigo-200 bg-white" : "border-slate-200 bg-slate-50"} rounded-md p-3 space-y-2.5">
      <div class="flex items-center justify-between gap-2">
        <span class="text-[10px] font-semibold uppercase tracking-wider ${isAfter ? "text-indigo-700" : "text-slate-400"}">${title}</span>
        <div class="w-28">${renderScoreBar(snap.compatibilityScore)}</div>
      </div>
      <div class="flex flex-wrap gap-1">
        ${snap.classifications.map((cls) => `<span class="text-[10px] px-1.5 py-0.5 rounded border ${badgeClass(cls)}">${escapeHtml(cls)}</span>`).join("")}
      </div>
      <div class="flex flex-wrap gap-1">
        ${snap.roleDistribution
          .map((rd) => {
            const cls =
              rd.count > rd.capacity
                ? "bg-rose-50 text-rose-700 border-rose-200 font-semibold"
                : rd.count === 0
                ? "bg-amber-50 text-amber-800 border-dashed border-amber-300 font-semibold"
                : "bg-emerald-50 text-emerald-700 border-emerald-200";
            return `<span class="font-mono-num text-[10px] px-1.5 py-0.5 rounded border ${cls}">${escapeHtml(shortRole(rd.role))} ${rd.count}/${rd.capacity}</span>`;
          })
          .join("")}
      </div>
      <p class="text-[11px] text-slate-600 leading-relaxed">${escapeHtml(snap.reasoningTrace)}</p>
    </div>
  `;
}

// -------------------- Cross-View Quick Actions --------------------

window.switchTab = switchTab;

window.inspectNodeInGraph = function (nodeId) {
  state.pendingFocusNodeId = nodeId;
  switchTab("graph");
};

window.launchSimFromQuickAction = function (targetTeam, addStudentID, removeStudentID) {
  switchTab("simulator");
  if (removeStudentID) {
    setSimMode("replace");
    document.getElementById("sim-target-team").value = targetTeam;
    refreshSimulatorStudentDropdowns();
    document.getElementById("sim-remove-student").value = removeStudentID;
    document.getElementById("sim-add-student").value = addStudentID;
    executeSimulation({ mode: "replace", targetTeam, removeStudentID, addStudentID });
  } else {
    setSimMode("assign");
    document.getElementById("sim-target-team").value = targetTeam;
    refreshSimulatorStudentDropdowns();
    document.getElementById("sim-add-student").value = addStudentID;
    executeSimulation({ mode: "assign", targetTeam, addStudentID });
  }
};

window.openSimulatorForTeam = function (teamName) {
  switchTab("simulator");
  const t = state.dashboard.teamsByName[teamName];
  if (!t) return;
  const incId = t.incompatibleAssignments[0]?.studentID || t.members[0]?.studentID;
  const bestUnassigned = state.dashboard.unassignedStudents.find((u) =>
    u.suggestions.some((sg) => sg.targetTeam === teamName && sg.preferenceRank === 1)
  );
  setSimMode("replace");
  document.getElementById("sim-target-team").value = teamName;
  refreshSimulatorStudentDropdowns();
  if (incId) document.getElementById("sim-remove-student").value = incId;
  if (bestUnassigned) {
    document.getElementById("sim-add-student").value = bestUnassigned.studentID;
    executeSimulation({ mode: "replace", targetTeam: teamName, removeStudentID: incId, addStudentID: bestUnassigned.studentID });
  }
};

window.launchSwapPreset = function (targetTeam, removeStudentID, partnerTeam, partnerStudentID) {
  switchTab("simulator");
  setSimMode("swap");
  document.getElementById("sim-target-team").value = targetTeam;
  document.getElementById("sim-partner-team").value = partnerTeam;
  refreshSimulatorStudentDropdowns();
  document.getElementById("sim-remove-student").value = removeStudentID;
  document.getElementById("sim-partner-student").value = partnerStudentID;
  executeSimulation({ mode: "swap", targetTeam, removeStudentID, partnerTeam, partnerStudentID });
};

// -------------------- Event Wiring --------------------

document.addEventListener("DOMContentLoaded", () => {
  // Workspace tabs
  document.querySelectorAll(".ws-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  // Global Project Filter
  document.getElementById("global-project-filter").addEventListener("change", (e) => {
    state.projectFilter = e.target.value;
    renderAllViews();
  });

  // Global Search
  const searchInput = document.getElementById("global-search-input");
  const clearBtn = document.getElementById("btn-clear-search");
  searchInput.addEventListener("input", (e) => {
    state.searchQuery = e.target.value;
    clearBtn.classList.toggle("hidden", !state.searchQuery);
    renderAllViews();
  });
  clearBtn.addEventListener("click", () => {
    state.searchQuery = "";
    searchInput.value = "";
    clearBtn.classList.add("hidden");
    renderAllViews();
  });

  // Reconnect Neo4j
  document.getElementById("btn-reconnect").addEventListener("click", async () => {
    const btn = document.getElementById("btn-reconnect");
    btn.disabled = true;
    try {
      await fetch("/api/reconnect", { method: "POST" });
      await loadAllData();
    } finally {
      btn.disabled = false;
    }
  });

  // Graph Controls
  ["graph-layout-select", "graph-role-filter", "toggle-graph-labels", "toggle-graph-skills", "toggle-graph-projects", "toggle-graph-clashes"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => renderGraph());
  });
  document.getElementById("btn-graph-fit").addEventListener("click", () => {
    if (state.network) state.network.fit({ animation: { duration: 300 } });
  });
  document.getElementById("btn-graph-reset").addEventListener("click", () => {
    document.getElementById("graph-layout-select").value = "force";
    document.getElementById("graph-role-filter").value = "ALL";
    document.getElementById("toggle-graph-labels").checked = true;
    document.getElementById("toggle-graph-skills").checked = false;
    document.getElementById("toggle-graph-projects").checked = true;
    document.getElementById("toggle-graph-clashes").checked = false;
    state.physicsEnabled = true;
    document.getElementById("btn-graph-physics").textContent = "Pause Physics";
    renderGraph();
  });
  document.getElementById("btn-graph-physics").addEventListener("click", (e) => {
    state.physicsEnabled = !state.physicsEnabled;
    e.target.textContent = state.physicsEnabled ? "Pause Physics" : "Resume Physics";
    if (state.network) state.network.setOptions({ physics: { enabled: state.physicsEnabled } });
  });

  // Workbook Sheet Switcher & Sorting
  document.querySelectorAll(".sheet-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSheet = btn.dataset.sheet;
      document.querySelectorAll(".sheet-btn").forEach((b) => {
        const active = b.dataset.sheet === state.activeSheet;
        b.className = active
          ? "sheet-btn px-3 py-1 rounded font-semibold bg-white text-slate-900 border border-slate-200"
          : "sheet-btn px-3 py-1 rounded font-medium text-slate-600 hover:text-slate-900";
      });
      document.getElementById("sheet-students").classList.toggle("hidden", state.activeSheet !== "students");
      document.getElementById("sheet-teams").classList.toggle("hidden", state.activeSheet !== "teams");
      document.getElementById("table-student-filters").classList.toggle("hidden", state.activeSheet !== "students");
    });
  });

  ["table-status-filter", "table-role-filter"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => renderWorkbookTables());
  });

  document.querySelectorAll("[data-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.sort;
      state.studentSort = { col, asc: state.studentSort.col === col ? !state.studentSort.asc : true };
      renderWorkbookTables();
    });
  });

  document.querySelectorAll("[data-team-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const col = th.dataset.teamSort;
      state.teamSort = { col, asc: state.teamSort.col === col ? !state.teamSort.asc : true };
      renderWorkbookTables();
    });
  });

  // Technical Rules toggles
  document.getElementById("toggle-technical-rules").addEventListener("change", (e) => {
    state.showTechnicalRules = e.target.checked;
    document.querySelectorAll(".tech-rule-box").forEach((box) => {
      box.classList.toggle("hidden", !state.showTechnicalRules);
    });
  });
  document.getElementById("toggle-sim-rule").addEventListener("change", (e) => {
    document.getElementById("sim-tech-rule").classList.toggle("hidden", !e.target.checked);
  });

  // Simulator Controls & Presets
  document.querySelectorAll(".sim-mode-btn").forEach((btn) => {
    btn.addEventListener("click", () => setSimMode(btn.dataset.mode));
  });
  document.getElementById("sim-target-team").addEventListener("change", refreshSimulatorStudentDropdowns);
  document.getElementById("sim-partner-team").addEventListener("change", refreshSimulatorStudentDropdowns);

  document.getElementById("btn-run-sim").addEventListener("click", () => {
    const targetTeam = document.getElementById("sim-target-team").value;
    const payload = { mode: state.simMode, targetTeam };
    if (state.simMode === "replace") {
      payload.removeStudentID = document.getElementById("sim-remove-student").value;
      payload.addStudentID = document.getElementById("sim-add-student").value;
    } else if (state.simMode === "assign") {
      payload.addStudentID = document.getElementById("sim-add-student").value;
    } else if (state.simMode === "swap") {
      payload.removeStudentID = document.getElementById("sim-remove-student").value;
      payload.partnerTeam = document.getElementById("sim-partner-team").value;
      payload.partnerStudentID = document.getElementById("sim-partner-student").value;
    }
    executeSimulation(payload);
  });

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.dataset.preset;
      if (p === "fix-red") window.launchSimFromQuickAction("Team Red", "S007", "S002");
      else if (p === "safe-swap") window.launchSwapPreset("Team Red", "S002", "Team Silver", "S046");
      else if (p === "fix-amber") window.launchSimFromQuickAction("Team Amber", "S048", "S028");
      else if (p === "unsafe-swap") window.launchSwapPreset("Team Red", "S001", "Team Blue", "S005");
    });
  });

  loadAllData().catch((err) => {
    document.getElementById("loading-state").innerHTML = `
      <div class="max-w-md mx-auto bg-rose-50 border border-rose-200 rounded-md p-4 text-xs text-rose-800">
        <strong>Error loading workspace:</strong> ${escapeHtml(err.message)}
      </div>`;
  });
});
