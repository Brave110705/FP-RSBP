"""
Single source of truth for all knowledge-graph reasoning, classification,
derivation, and explanation queries in Neo4j Cypher.
No classification logic is duplicated in Python or JavaScript.
"""

RESET_DB = "MATCH (n) DETACH DELETE n"

EXTRA_SCHEMA_STATEMENTS = [
    """
    CREATE CONSTRAINT experience_name_unique IF NOT EXISTS
    FOR (e:Experience) REQUIRE e.name IS UNIQUE
    """,
    """
    CREATE CONSTRAINT project_req_unique IF NOT EXISTS
    FOR (p:Project) REQUIRE p.projectName IS UNIQUE
    """,
]

# Ensure all 6 domain roles exist regardless of which project requirements are active
ENSURE_BASE_ROLES = """
UNWIND [
  {name: 'FrontendField', label: 'Frontend Developer'},
  {name: 'BackendField', label: 'Backend Developer'},
  {name: 'UIUXField', label: 'UI/UX Designer'},
  {name: 'DatabaseField', label: 'Database Administrator'},
  {name: 'ProjectManagementField', label: 'Project Manager'},
  {name: 'QualityAssuranceField', label: 'Quality Assurance'}
] AS roleDef
MERGE (r:Role {name: roleDef.name})
SET r.label = roleDef.label
"""

# ---------------------------------------------------------------------------
# Derived Relationship Synchronization (runs in Cypher inside any transaction)
# ---------------------------------------------------------------------------

DERIVE_PREFERENCE_LINKS = [
    # Clear previously derived preference shortcut links
    "MATCH ()-[r:HAS_PRIMARY_INTEREST|IS_RECOMMENDED_FOR|HAS_ALTERNATIVE_ROLE]->() DELETE r",
    # Derive Rank 1 -> HAS_PRIMARY_INTEREST & IS_RECOMMENDED_FOR
    """
    MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
    WHERE pref.hasRank = 1
    MERGE (s)-[:HAS_PRIMARY_INTEREST]->(r)
    MERGE (s)-[:IS_RECOMMENDED_FOR {reason: 'Rank 1 primary preference'}]->(r)
    """,
    # Derive Rank 2 -> HAS_ALTERNATIVE_ROLE
    """
    MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
    WHERE pref.hasRank = 2
    MERGE (s)-[:HAS_ALTERNATIVE_ROLE]->(r)
    """,
]

DERIVE_NEEDS_AND_SUGGESTIONS = [
    # Clear previously derived NEEDS_ROLE and SUGGESTED_FOR_TEAM
    "MATCH ()-[r:NEEDS_ROLE|SUGGESTED_FOR_TEAM]->() DELETE r",
    # Derive NEEDS_ROLE (missing when N = 0; understaffed when 0 < N < C)
    """
    MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
    OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
    WITH t, r, req.requiredCapacity AS cap, count(DISTINCT s) AS cnt
    WHERE cnt < cap
    MERGE (t)-[nr:NEEDS_ROLE]->(r)
    SET nr.status = CASE WHEN cnt = 0 THEN 'missing' ELSE 'understaffed' END,
        nr.currentCount = cnt,
        nr.requiredCapacity = cap
    """,
    # Derive SUGGESTED_FOR_TEAM for unassigned students matching a team's NEEDS_ROLE
    """
    MATCH (s:Student)
    WHERE NOT (s)-[:ASSIGNED_TO]->(:Team)
    MATCH (t:Team)-[nr:NEEDS_ROLE]->(r:Role)
    MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r)
    WHERE pref.hasRank IN [1, 2]
    MERGE (s)-[sg:SUGGESTED_FOR_TEAM {role: r.name}]->(t)
    SET sg.preferenceRank = pref.hasRank,
        sg.matchType = CASE WHEN pref.hasRank = 1 THEN 'Primary Match' ELSE 'Alternative Match' END,
        sg.needStatus = nr.status
    """,
]

# ---------------------------------------------------------------------------
# Extended Dataset Seed (~14 students, 4 roles with capacity=2, Skill/Experience,
# HAS_ASSIGNED_ROLE, covering Diverse, Balanced, Clash, Missing, Understaffed,
# and HighlyIncompatibleAssignment)
# ---------------------------------------------------------------------------

SEED_EXTENDED_DATASET = """
// 1. Ensure Roles
UNWIND [
  {name: 'FrontendField', label: 'Frontend Developer'},
  {name: 'BackendField', label: 'Backend Developer'},
  {name: 'UIUXField', label: 'UI/UX Designer'},
  {name: 'DatabaseField', label: 'Database Administrator'},
  {name: 'ProjectManagementField', label: 'Project Manager'},
  {name: 'QualityAssuranceField', label: 'Quality Assurance'}
] AS roleDef
MERGE (r:Role {name: roleDef.name})
SET r.label = roleDef.label;

// 2. Project & 4 Required Roles (FrontendField capacity = 2)
MERGE (proj:Project {projectName: 'KBSE Extended Capstone'})
WITH proj
MATCH (fe:Role {name: 'FrontendField'}),
      (be:Role {name: 'BackendField'}),
      (ux:Role {name: 'UIUXField'}),
      (db:Role {name: 'DatabaseField'})
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 2}]->(fe)
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(be)
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(ux)
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(db);

// 3. 14 Students with Ranked Preferences (1..4), Skills, and Experience
UNWIND [
  // Team Alpha (5 members -> DiverseTeam + BalancedTeam)
  {
    id: 'S001', name: 'Alya',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'React', lvl: 'Advanced'}, {n: 'TypeScript', lvl: 'Intermediate'}],
    exp: 'Web Portal Internship'
  },
  {
    id: 'S002', name: 'Bagas',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'HTML', lvl: 'Advanced'}, {n: 'CSS', lvl: 'Advanced'}],
    exp: 'Campus Landing Page'
  },
  {
    id: 'S003', name: 'Candra',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'FastAPI', lvl: 'Advanced'}, {n: 'Python', lvl: 'Advanced'}],
    exp: 'REST API Microservice'
  },
  {
    id: 'S004', name: 'Dina',
    ranks: [{r: 1, f: 'UIUXField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'DatabaseField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'Figma', lvl: 'Advanced'}, {n: 'CSS', lvl: 'Intermediate'}],
    exp: 'Mobile App Redesign'
  },
  {
    id: 'S005', name: 'Erik',
    ranks: [{r: 1, f: 'DatabaseField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'PostgreSQL', lvl: 'Advanced'}, {n: 'Neo4j', lvl: 'Intermediate'}],
    exp: 'Data Warehouse Course'
  },
  // Team Beta (3 members -> TeamWithInterestClash + TeamWithMissingRole + Understaffed + HighlyIncompatibleAssignment)
  {
    id: 'S006', name: 'Farhan',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'FrontendField'}],
    skills: [{n: 'NodeJS', lvl: 'Advanced'}, {n: 'Docker', lvl: 'Intermediate'}],
    exp: 'E-Commerce Backend'
  },
  {
    id: 'S007', name: 'Gina',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'Python', lvl: 'Intermediate'}, {n: 'Java', lvl: 'Intermediate'}],
    exp: 'Coursework API'
  },
  {
    id: 'S008', name: 'Hana',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'Vue', lvl: 'Intermediate'}, {n: 'HTML', lvl: 'Advanced'}],
    exp: 'Student Org Website'
  },
  // Unassigned Pool (6 students -> 1 full team of 5 + 1 leftover in Auto-Generate, plus Mixed-State matches for Beta)
  {
    id: 'S009', name: 'Ivan',
    ranks: [{r: 1, f: 'DatabaseField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'SQL', lvl: 'Advanced'}, {n: 'Neo4j', lvl: 'Advanced'}],
    exp: 'Analytics DB Project'
  },
  {
    id: 'S010', name: 'Jihan',
    ranks: [{r: 1, f: 'UIUXField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'Figma', lvl: 'Advanced'}, {n: 'Prototyping', lvl: 'Advanced'}],
    exp: 'Design Competition Winner'
  },
  {
    id: 'S011', name: 'Kevin',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'DatabaseField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'React', lvl: 'Advanced'}, {n: 'CSS', lvl: 'Advanced'}],
    exp: 'Dashboard Freelance'
  },
  {
    id: 'S012', name: 'Laras',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'TypeScript', lvl: 'Intermediate'}, {n: 'HTML', lvl: 'Advanced'}],
    exp: 'Hackathon Frontend'
  },
  {
    id: 'S013', name: 'Mira',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'Go', lvl: 'Intermediate'}, {n: 'PostgreSQL', lvl: 'Intermediate'}],
    exp: 'Backend Bootcamp'
  },
  {
    id: 'S014', name: 'Nando',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'HTML', lvl: 'Intermediate'}, {n: 'CSS', lvl: 'Beginner'}],
    exp: 'Intro Web Project'
  }
] AS st
MERGE (s:Student {studentID: st.id})
SET s.studentName = st.name
WITH s, st
MERGE (ex:Experience {name: st.exp})
MERGE (s)-[:HAS_EXPERIENCE]->(ex)
WITH s, st
FOREACH (sk IN st.skills |
  MERGE (skill:Skill {name: sk.n})
  MERGE (s)-[hs:HAS_SKILL]->(skill)
  SET hs.proficiencyLevel = sk.lvl
)
WITH s, st
UNWIND st.ranks AS rk
MATCH (role:Role {name: rk.f})
MERGE (pref:InterestPreference {prefID: st.id + '_P' + toString(rk.r)})
SET pref.hasRank = rk.r
MERGE (s)-[:HAS_PREFERENCE]->(pref)
MERGE (pref)-[:PREFERS_FIELD]->(role);

// 4. Create Teams & Assign Members + HAS_ASSIGNED_ROLE
MERGE (ta:Team {teamName: 'Team Alpha'})
MERGE (tb:Team {teamName: 'Team Beta'})
WITH ta, tb
MATCH (proj:Project {projectName: 'KBSE Extended Capstone'})
MERGE (ta)-[:BELONGS_TO_PROJECT]->(proj)
MERGE (tb)-[:BELONGS_TO_PROJECT]->(proj);

UNWIND [
  {team: 'Team Alpha', sid: 'S001', role: 'FrontendField'},
  {team: 'Team Alpha', sid: 'S002', role: 'FrontendField'},
  {team: 'Team Alpha', sid: 'S003', role: 'BackendField'},
  {team: 'Team Alpha', sid: 'S004', role: 'UIUXField'},
  {team: 'Team Alpha', sid: 'S005', role: 'DatabaseField'},
  {team: 'Team Beta',  sid: 'S006', role: 'BackendField'},
  // Gina (S007) ranked DatabaseField #4 -> HighlyIncompatibleAssignment
  {team: 'Team Beta',  sid: 'S007', role: 'DatabaseField'},
  {team: 'Team Beta',  sid: 'S008', role: 'FrontendField'}
] AS m
MATCH (t:Team {teamName: m.team})
MATCH (s:Student {studentID: m.sid})
MATCH (r:Role {name: m.role})
MERGE (t)-[:HAS_MEMBER]->(s)
MERGE (s)-[:ASSIGNED_TO]->(t)
MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r);
"""

# ---------------------------------------------------------------------------
# Live Reasoning & Assessment Queries
# ---------------------------------------------------------------------------

QUERY_TEAM_ASSESSMENT = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, p, r, req.requiredCapacity AS cap,
     collect(DISTINCT s.studentName) AS primaryStudents,
     count(DISTINCT s) AS cnt
ORDER BY r.name
WITH t, p,
     collect({
       role: r.name,
       label: r.label,
       count: cnt,
       capacity: cap,
       students: primaryStudents,
       isMissing: cnt = 0,
       isUnderstaffed: cnt > 0 AND cnt < cap,
       isClash: cnt > cap,
       isMet: cnt = cap
     }) AS roleDistribution,
     collect(CASE WHEN cnt > cap THEN {role: r.name, label: r.label, count: cnt, capacity: cap, students: primaryStudents} END) AS clashesRaw,
     collect(CASE WHEN cnt = 0 THEN {role: r.name, label: r.label, capacity: cap} END) AS missingRaw,
     collect(CASE WHEN cnt > 0 AND cnt < cap THEN {role: r.name, label: r.label, count: cnt, capacity: cap, students: primaryStudents} END) AS understaffedRaw
WITH t, p, roleDistribution,
     [x IN clashesRaw WHERE x IS NOT NULL] AS clashList,
     [x IN missingRaw WHERE x IS NOT NULL] AS missingList,
     [x IN understaffedRaw WHERE x IS NOT NULL] AS understaffedList
WITH t, p, roleDistribution, clashList, missingList, understaffedList,
     (size(clashList) > 0) AS hasClash,
     (size(missingList) > 0) AS hasMissing,
     (size(understaffedList) > 0) AS hasUnderstaffed,
     (size(roleDistribution) > 0 AND all(rd IN roleDistribution WHERE rd.count >= 1)) AS isDiverse,
     (size(roleDistribution) > 0 AND all(rd IN roleDistribution WHERE rd.count = rd.capacity)) AS isBalanced
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)
OPTIONAL MATCH (m)-[:HAS_PRIMARY_INTEREST]->(pr:Role)
OPTIONAL MATCH (m)-[:HAS_ASSIGNED_ROLE]->(ar:Role)
OPTIONAL MATCH (m)-[:HAS_PREFERENCE]->(ap:InterestPreference)-[:PREFERS_FIELD]->(ar)
WITH t, p, roleDistribution, clashList, missingList, understaffedList,
     hasClash, hasMissing, hasUnderstaffed, isDiverse, isBalanced,
     collect(DISTINCT CASE WHEN m IS NOT NULL THEN {
       studentID: m.studentID,
       studentName: m.studentName,
       primaryRole: pr.name,
       assignedRole: ar.name,
       assignedRank: ap.hasRank,
       highlyIncompatible: CASE WHEN ar IS NOT NULL AND ap IS NOT NULL AND ap.hasRank >= 3 THEN true ELSE false END
     } END) AS membersRaw
WITH t, p, roleDistribution, clashList, missingList, understaffedList,
     hasClash, hasMissing, hasUnderstaffed, isDiverse, isBalanced,
     [m IN membersRaw WHERE m IS NOT NULL] AS members
WITH t, p, roleDistribution, clashList, missingList, understaffedList,
     hasClash, hasMissing, hasUnderstaffed, isDiverse, isBalanced, members,
     [
       CASE WHEN isBalanced THEN
         t.teamName + ' is classified as BalancedTeam because every required role matches its exact required capacity (' +
         reduce(acc = '', rd IN roleDistribution | acc + CASE WHEN acc = '' THEN '' ELSE ', ' END + rd.role + ': ' + toString(rd.count) + '/' + toString(rd.capacity)) + ').'
       ELSE NULL END,
       CASE WHEN isDiverse THEN
         t.teamName + ' is classified as DiverseTeam because every required role has at least 1 member with matching primary interest.'
       ELSE NULL END
     ] +
     [cl IN clashList |
       t.teamName + ' is classified as TeamWithInterestClash because ' +
       reduce(acc = '', idx IN range(0, size(cl.students) - 1) |
         acc + CASE WHEN idx = 0 THEN '' WHEN idx = size(cl.students) - 1 THEN ' and ' ELSE ', ' END + cl.students[idx]
       ) +
       CASE WHEN size(cl.students) = 2 THEN ' both rank ' ELSE ' all rank ' END +
       cl.role + ' first, while the project requires only ' + toString(cl.capacity) + ' ' + cl.role +
       CASE WHEN cl.capacity = 1 THEN ' member.' ELSE ' members.' END
     ] +
     [ms IN missingList |
       t.teamName + ' is classified as TeamWithMissingRole because no member ranks ' + ms.role +
       ' first (project requires ' + toString(ms.capacity) + ').'
     ] +
     [us IN understaffedList |
       t.teamName + ' is flagged as Understaffed on ' + us.role + ' because it has ' + toString(us.count) +
       ' primary-interest member(s) (' +
       reduce(acc = '', idx IN range(0, size(us.students) - 1) | acc + CASE WHEN idx = 0 THEN '' ELSE ', ' END + us.students[idx]) +
       '), while the project requires ' + toString(us.capacity) + '.'
     ] +
     [inc IN [m IN members WHERE m.highlyIncompatible] |
       inc.studentName + ' (' + inc.studentID + ') has a HighlyIncompatibleAssignment on ' + inc.assignedRole +
       ' (ranked #' + toString(inc.assignedRank) + ').'
     ] AS explanationsRaw
RETURN t.teamName AS teamName,
       p.projectName AS projectName,
       size(members) AS memberCount,
       roleDistribution,
       [x IN missingList | x.role] AS needsRole,
       [x IN understaffedList | x.role] AS understaffedRoles,
       [c IN [
         CASE WHEN isDiverse THEN 'DiverseTeam' ELSE NULL END,
         CASE WHEN isBalanced THEN 'BalancedTeam' ELSE NULL END,
         CASE WHEN hasClash THEN 'TeamWithInterestClash' ELSE NULL END,
         CASE WHEN hasMissing THEN 'TeamWithMissingRole' ELSE NULL END
       ] WHERE c IS NOT NULL] AS classifications,
       hasUnderstaffed AS isUnderstaffed,
       any(m IN members WHERE m.highlyIncompatible) AS hasIncompatibleAssignment,
       members,
       [e IN explanationsRaw WHERE e IS NOT NULL] AS explanations
ORDER BY t.teamName
"""

QUERY_STUDENT_RECOMMENDATIONS = """
MATCH (s:Student)
OPTIONAL MATCH (s)-[:ASSIGNED_TO]->(t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)
OPTIONAL MATCH (s)-[:HAS_PRIMARY_INTEREST]->(pr:Role)
OPTIONAL MATCH (s)-[:HAS_ALTERNATIVE_ROLE]->(ar2:Role)
OPTIONAL MATCH (s)-[:HAS_ASSIGNED_ROLE]->(assignedRole:Role)
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(ap:InterestPreference)-[:PREFERS_FIELD]->(assignedRole)
WITH s, t, p, pr, collect(DISTINCT ar2.name) AS altRoles, assignedRole, ap.hasRank AS assignedRank
// Ordered ranked preferences
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(prefRole:Role)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, pref, prefRole
ORDER BY pref.hasRank ASC
WITH s, t, p, pr, altRoles, assignedRole, assignedRank,
     collect(CASE WHEN pref IS NOT NULL THEN {rank: pref.hasRank, role: prefRole.name, label: prefRole.label} END) AS ranksRaw
// Skills
OPTIONAL MATCH (s)-[hs:HAS_SKILL]->(sk:Skill)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranksRaw,
     collect(DISTINCT CASE WHEN sk IS NOT NULL THEN {name: sk.name, proficiencyLevel: hs.proficiencyLevel} END) AS skillsRaw
// Experiences
OPTIONAL MATCH (s)-[:HAS_EXPERIENCE]->(ex:Experience)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranksRaw, skillsRaw,
     collect(DISTINCT ex.name) AS experiences
// Check if student is part of a primary-interest clash on their team
OPTIONAL MATCH (t)-[:BELONGS_TO_PROJECT]->(p)-[reqP:REQUIRES_ROLE]->(pr)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(peer:Student)-[:HAS_PRIMARY_INTEREST]->(pr)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranksRaw, skillsRaw, experiences,
     reqP.requiredCapacity AS primaryCap,
     count(DISTINCT peer) AS primaryTeamCount
WITH s, t, p, pr, altRoles, assignedRole, assignedRank,
     [r IN ranksRaw WHERE r IS NOT NULL] AS ranks,
     [sk IN skillsRaw WHERE sk IS NOT NULL] AS skills,
     experiences,
     (t IS NOT NULL AND primaryCap IS NOT NULL AND primaryTeamCount > primaryCap) AS inClash
// For clashing team members, check alternative roles (rank >= 2) against team role capacities
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(altPref:InterestPreference)-[:PREFERS_FIELD]->(altRole:Role)
WHERE altPref.hasRank >= 2
OPTIONAL MATCH (t)-[:BELONGS_TO_PROJECT]->(p)-[altReq:REQUIRES_ROLE]->(altRole)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(altPeer:Student)-[:HAS_PRIMARY_INTEREST]->(altRole)
WITH s, t, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     altPref, altRole, altReq.requiredCapacity AS altCap, count(DISTINCT altPeer) AS altTeamCount
ORDER BY altPref.hasRank ASC
WITH s, t, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     collect(CASE WHEN altPref IS NOT NULL THEN {
       rank: altPref.hasRank,
       role: altRole.name,
       label: altRole.label,
       teamCurrentCount: altTeamCount,
       requiredCapacity: altCap,
       resolvesDeficit: (inClash AND altCap IS NOT NULL AND altTeamCount < altCap),
       avoidsNewClash: (inClash AND altCap IS NOT NULL AND altTeamCount < altCap)
     } END) AS clashAlternativesRaw
WITH s, t, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     [ca IN clashAlternativesRaw WHERE ca IS NOT NULL] AS allAlternatives,
     (assignedRole IS NOT NULL AND assignedRank IS NOT NULL AND assignedRank >= 3) AS highlyIncompatible
WITH s, t, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     allAlternatives, highlyIncompatible,
     [ca IN allAlternatives WHERE ca.resolvesDeficit] AS resolvingAlts
RETURN s.studentID AS studentID,
       s.studentName AS studentName,
       t.teamName AS teamName,
       (t IS NULL) AS isUnassigned,
       pr.name AS primaryRole,
       altRoles AS alternativeRoles,
       assignedRole.name AS assignedRole,
       assignedRank AS assignedRank,
       highlyIncompatible,
       inClash,
       ranks,
       skills,
       experiences,
       CASE WHEN inClash THEN allAlternatives ELSE [] END AS clashAlternatives,
       CASE WHEN pr IS NULL THEN
         s.studentName + ' has no Rank 1 preference yet.'
       ELSE
         s.studentName + ' is recommended for ' + pr.name + ' because it is their Rank 1 primary preference.' +
         CASE WHEN size(altRoles) > 0 THEN
           ' Rank 2 alternative: ' + reduce(acc = '', idx IN range(0, size(altRoles) - 1) | acc + CASE WHEN idx = 0 THEN '' ELSE ', ' END + altRoles[idx]) + '.'
         ELSE '' END +
         CASE WHEN inClash AND size(resolvingAlts) > 0 THEN
           ' In clashing team ' + t.teamName + ', switching to ' + resolvingAlts[0].role + ' (Rank #' + toString(resolvingAlts[0].rank) + ') directly fills an open team slot (' + toString(resolvingAlts[0].teamCurrentCount) + '/' + toString(resolvingAlts[0].requiredCapacity) + ').'
         WHEN inClash THEN
           ' In clashing team ' + t.teamName + ', their Rank 2+ options can be used as fallback roles or in a cross-team swap.'
         ELSE '' END +
         CASE WHEN highlyIncompatible THEN
           ' WARNING: Currently assigned to ' + assignedRole.name + ' (ranked #' + toString(assignedRank) + ' -> HighlyIncompatibleAssignment).'
         ELSE '' END
       END AS explanation
ORDER BY s.studentID
"""

QUERY_DASHBOARD_SUMMARY = """
OPTIONAL MATCH (s:Student)
WITH count(DISTINCT s) AS totalStudents
OPTIONAL MATCH (u:Student)
WHERE NOT (u)-[:ASSIGNED_TO]->(:Team)
WITH totalStudents, count(DISTINCT u) AS unassignedStudents
OPTIONAL MATCH (inc:Student)-[:HAS_ASSIGNED_ROLE]->(ar:Role)
OPTIONAL MATCH (inc)-[:HAS_PREFERENCE]->(ap:InterestPreference)-[:PREFERS_FIELD]->(ar)
WITH totalStudents, unassignedStudents,
     count(DISTINCT CASE WHEN ap IS NOT NULL AND ap.hasRank >= 3 THEN inc END) AS incompatibleAssignments
OPTIONAL MATCH (p:Project)
WITH totalStudents, unassignedStudents, incompatibleAssignments,
     collect(DISTINCT p.projectName)[0] AS projectName
OPTIONAL MATCH (t:Team)
RETURN totalStudents,
       unassignedStudents,
       incompatibleAssignments,
       count(DISTINCT t) AS totalTeams,
       projectName
"""

QUERY_MIXED_STATE_SUGGESTIONS = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(missingRole:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t, missingRole, req.requiredCapacity AS cap, count(DISTINCT m) AS currentCount
WHERE currentCount < cap
MATCH (unassigned:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
WHERE NOT (unassigned)-[:ASSIGNED_TO]->(:Team)
  AND pref.hasRank <= 2
WITH t, missingRole, cap, currentCount, unassigned, pref,
     CASE WHEN currentCount = 0 THEN 'missing' ELSE 'understaffed' END AS needStatus,
     CASE WHEN pref.hasRank = 1 THEN 'Primary Match' ELSE 'Alternative Match' END AS matchType
RETURN t.teamName AS targetTeam,
       missingRole.name AS neededRole,
       missingRole.label AS neededRoleLabel,
       currentCount,
       cap AS requiredCapacity,
       needStatus,
       unassigned.studentID AS studentID,
       unassigned.studentName AS studentName,
       pref.hasRank AS preferenceRank,
       matchType,
       unassigned.studentName + ' (' + unassigned.studentID + ') is unassigned and ranks ' + missingRole.name +
       ' at #' + toString(pref.hasRank) + ' (' + matchType + '), filling ' + t.teamName +
       "'s " + needStatus + ' ' + missingRole.name + ' slot (' + toString(currentCount) + '/' + toString(cap) + ').' AS explanation
ORDER BY t.teamName, needStatus, pref.hasRank, unassigned.studentID
"""

QUERY_CROSS_TEAM_SWAPS = """
MATCH (t1:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req1:REQUIRES_ROLE]->(clashRole:Role)
MATCH (t1)-[:HAS_MEMBER]->(s1:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, p, clashRole, req1.requiredCapacity AS cap1, collect(DISTINCT s1) AS clashingMembers
WHERE size(clashingMembers) > cap1
MATCH (t1)-[:BELONGS_TO_PROJECT]->(p)-[reqM:REQUIRES_ROLE]->(missingRole:Role)
OPTIONAL MATCH (t1)-[:HAS_MEMBER]->(m1:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t1, p, clashRole, cap1, clashingMembers, missingRole, reqM.requiredCapacity AS missCap, count(DISTINCT m1) AS missCount
WHERE missCount < missCap
MATCH (t2:Team)-[:BELONGS_TO_PROJECT]->(p)
WHERE t2 <> t1
MATCH (t2)-[:HAS_MEMBER]->(s2:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
UNWIND clashingMembers AS s1
// Check s2 leaving t2 vs s1 joining t2
RETURN t1.teamName AS clashingTeam,
       s1.studentID AS moveOutStudentID,
       s1.studentName AS moveOutStudentName,
       clashRole.name AS moveOutPrimaryRole,
       t2.teamName AS partnerTeam,
       s2.studentID AS moveInStudentID,
       s2.studentName AS moveInStudentName,
       missingRole.name AS fillsRole,
       CASE WHEN missCount = 0 THEN 'missing' ELSE 'understaffed' END AS needStatus,
       'Swap ' + s1.studentName + ' (' + t1.teamName + ', clashing on ' + clashRole.name + ') with ' +
       s2.studentName + ' (' + t2.teamName + ', primary ' + missingRole.name + ') so ' +
       t1.teamName + ' covers ' + missingRole.name + '.' AS explanation
ORDER BY clashingTeam, moveOutStudentID, partnerTeam, moveInStudentID
"""

QUERY_GRAPH_DATA = """
MATCH (n)
WHERE ($teamName IS NULL AND $studentID IS NULL)
   OR (
     $teamName IS NOT NULL AND (
       (n:Team AND n.teamName = $teamName)
       OR (n:Project AND EXISTS { MATCH (:Team {teamName: $teamName})-[:BELONGS_TO_PROJECT]->(n) })
       OR (n:Student AND EXISTS { MATCH (:Team {teamName: $teamName})-[:HAS_MEMBER]->(n) })
       OR (n:InterestPreference AND EXISTS { MATCH (:Team {teamName: $teamName})-[:HAS_MEMBER]->(:Student)-[:HAS_PREFERENCE]->(n) })
       OR (n:Role)
       OR (n:Skill AND EXISTS { MATCH (:Team {teamName: $teamName})-[:HAS_MEMBER]->(:Student)-[:HAS_SKILL]->(n) })
       OR (n:Experience AND EXISTS { MATCH (:Team {teamName: $teamName})-[:HAS_MEMBER]->(:Student)-[:HAS_EXPERIENCE]->(n) })
     )
   )
   OR (
     $studentID IS NOT NULL AND (
       (n:Student AND n.studentID = $studentID)
       OR (n:Team AND EXISTS { MATCH (:Student {studentID: $studentID})-[:ASSIGNED_TO]->(n) })
       OR (n:Project)
       OR (n:InterestPreference AND EXISTS { MATCH (:Student {studentID: $studentID})-[:HAS_PREFERENCE]->(n) })
       OR (n:Role)
       OR (n:Skill AND EXISTS { MATCH (:Student {studentID: $studentID})-[:HAS_SKILL]->(n) })
       OR (n:Experience AND EXISTS { MATCH (:Student {studentID: $studentID})-[:HAS_EXPERIENCE]->(n) })
     )
   )
WITH collect(DISTINCT n) AS nodes
UNWIND (CASE WHEN size(nodes) = 0 THEN [NULL] ELSE nodes END) AS a
OPTIONAL MATCH (a)-[r]->(b)
WHERE a IS NOT NULL AND b IN nodes
WITH nodes, collect(DISTINCT CASE WHEN r IS NOT NULL THEN {
  id: elementId(r),
  source: elementId(a),
  target: elementId(b),
  type: type(r),
  properties: properties(r)
} END) AS edgesRaw
RETURN
  [node IN nodes | {
    id: elementId(node),
    labels: labels(node),
    type: labels(node)[0],
    displayLabel: coalesce(node.studentName, node.teamName, node.name, node.projectName, 'Rank ' + toString(node.hasRank)),
    properties: properties(node)
  }] AS nodes,
  [e IN edgesRaw WHERE e IS NOT NULL] AS edgesRaw
"""
