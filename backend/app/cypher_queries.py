"""
Single source of truth for all knowledge-graph reasoning, classification,
derivation, compatibility scoring, tie-breaking, and explanation queries
in Neo4j Cypher (aligned with neo4j/01_schema.cypher and neo4j/03_queries.cypher).
No classification logic is duplicated in Python or JavaScript.
"""

RESET_DB = "MATCH (n) DETACH DELETE n"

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
    "MATCH ()-[r:HAS_PRIMARY_INTEREST|IS_RECOMMENDED_FOR|HAS_ALTERNATIVE_ROLE]->() DELETE r",
    """
    MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
    WHERE pref.hasRank = 1
    MERGE (s)-[:HAS_PRIMARY_INTEREST]->(r)
    MERGE (s)-[rec:IS_RECOMMENDED_FOR]->(r)
    SET rec.reason = 'Rank 1 primary preference'
    """,
    """
    MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
    WHERE pref.hasRank = 2
    MERGE (s)-[:HAS_ALTERNATIVE_ROLE]->(r)
    """,
]

DERIVE_NEEDS_AND_SUGGESTIONS = [
    "MATCH ()-[r:NEEDS_ROLE|SUGGESTED_FOR_TEAM]->() DELETE r",
    """
    MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
    OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
    WITH t, r, req.requiredCapacity AS cap, count(DISTINCT s) AS cnt
    WHERE cnt < cap
    MERGE (t)-[nr:NEEDS_ROLE]->(r)
    SET nr.status = CASE WHEN cnt = 0 THEN 'missing' ELSE 'underfilled' END,
        nr.currentCount = cnt,
        nr.requiredCapacity = cap
    """,
    """
    MATCH (s:Student)
    WHERE NOT EXISTS { (s)-[:ASSIGNED_TO]->(:Team) }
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
# Extended 14-Student Dataset (4 roles with capacity=2, numeric 1-5 skills,
# SUPPORTS_ROLE, Experience.name uniqueness, TeamWithUnderfilledRole)
# ---------------------------------------------------------------------------

SEED_EXTENDED_DATASET = """
// 1. Roles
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
UNWIND [
  {role: 'FrontendField', cap: 2},
  {role: 'BackendField',  cap: 1},
  {role: 'UIUXField',     cap: 1},
  {role: 'DatabaseField', cap: 1}
] AS req
MATCH (r:Role {name: req.role})
MERGE (proj)-[rr:REQUIRES_ROLE]->(r)
SET rr.requiredCapacity = req.cap;

// 3. Skills with SUPPORTS_ROLE
UNWIND [
  {name: 'React',      label: 'React',      role: 'FrontendField'},
  {name: 'TypeScript', label: 'TypeScript', role: 'FrontendField'},
  {name: 'HTML_CSS',   label: 'HTML & CSS', role: 'FrontendField'},
  {name: 'FastAPI',    label: 'FastAPI',    role: 'BackendField'},
  {name: 'Python',     label: 'Python',     role: 'BackendField'},
  {name: 'NodeJS',     label: 'Node.js',    role: 'BackendField'},
  {name: 'Figma',      label: 'Figma',      role: 'UIUXField'},
  {name: 'PostgreSQL', label: 'PostgreSQL', role: 'DatabaseField'},
  {name: 'SQL',        label: 'SQL',        role: 'DatabaseField'}
] AS skDef
MERGE (sk:Skill {name: skDef.name})
SET sk.label = skDef.label
WITH sk, skDef
MATCH (r:Role {name: skDef.role})
MERGE (sk)-[:SUPPORTS_ROLE]->(r);

// 4. 14 Students with Ranked Preferences (1..4), numeric 1-5 Skills, Experience
UNWIND [
  {
    id: 'S001', name: 'Alya',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'React', lvl: 5}, {n: 'TypeScript', lvl: 3}],
    exp: 'Web_Portal_Internship', expLabel: 'Web Portal Internship'
  },
  {
    id: 'S002', name: 'Bagas',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'HTML_CSS', lvl: 5}, {n: 'React', lvl: 4}],
    exp: 'Campus_Landing_Page', expLabel: 'Campus Landing Page'
  },
  {
    id: 'S003', name: 'Candra',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'FastAPI', lvl: 5}, {n: 'Python', lvl: 5}],
    exp: 'REST_API_Microservice', expLabel: 'REST API Microservice'
  },
  {
    id: 'S004', name: 'Dina',
    ranks: [{r: 1, f: 'UIUXField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'DatabaseField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'Figma', lvl: 5}, {n: 'HTML_CSS', lvl: 3}],
    exp: 'Mobile_App_Redesign', expLabel: 'Mobile App Redesign'
  },
  {
    id: 'S005', name: 'Erik',
    ranks: [{r: 1, f: 'DatabaseField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'PostgreSQL', lvl: 5}, {n: 'SQL', lvl: 4}],
    exp: 'Data_Warehouse_Course', expLabel: 'Data Warehouse Course'
  },
  {
    id: 'S006', name: 'Farhan',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'FrontendField'}],
    skills: [{n: 'NodeJS', lvl: 5}, {n: 'SQL', lvl: 3}],
    exp: 'ECommerce_Backend', expLabel: 'E-Commerce Backend'
  },
  {
    id: 'S007', name: 'Gina',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'Python', lvl: 3}, {n: 'SQL', lvl: 2}],
    exp: 'Coursework_API', expLabel: 'Coursework API'
  },
  {
    id: 'S008', name: 'Hana',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'HTML_CSS', lvl: 5}, {n: 'Figma', lvl: 3}],
    exp: 'Student_Org_Website', expLabel: 'Student Org Website'
  },
  {
    id: 'S009', name: 'Ivan',
    ranks: [{r: 1, f: 'DatabaseField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'SQL', lvl: 5}, {n: 'PostgreSQL', lvl: 5}],
    exp: 'Analytics_DB_Project', expLabel: 'Analytics DB Project'
  },
  {
    id: 'S010', name: 'Jihan',
    ranks: [{r: 1, f: 'UIUXField'}, {r: 2, f: 'FrontendField'}, {r: 3, f: 'BackendField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'Figma', lvl: 5}, {n: 'HTML_CSS', lvl: 4}],
    exp: 'Design_Competition', expLabel: 'Design Competition Winner'
  },
  {
    id: 'S011', name: 'Kevin',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'UIUXField'}, {r: 3, f: 'DatabaseField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'React', lvl: 5}, {n: 'HTML_CSS', lvl: 5}],
    exp: 'Dashboard_Freelance', expLabel: 'Dashboard Freelance'
  },
  {
    id: 'S012', name: 'Laras',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'BackendField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'DatabaseField'}],
    skills: [{n: 'TypeScript', lvl: 3}, {n: 'HTML_CSS', lvl: 5}],
    exp: 'Hackathon_Frontend', expLabel: 'Hackathon Frontend'
  },
  {
    id: 'S013', name: 'Mira',
    ranks: [{r: 1, f: 'BackendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'FrontendField'}, {r: 4, f: 'UIUXField'}],
    skills: [{n: 'Python', lvl: 4}, {n: 'PostgreSQL', lvl: 3}],
    exp: 'Backend_Bootcamp', expLabel: 'Backend Bootcamp'
  },
  {
    id: 'S014', name: 'Nando',
    ranks: [{r: 1, f: 'FrontendField'}, {r: 2, f: 'DatabaseField'}, {r: 3, f: 'UIUXField'}, {r: 4, f: 'BackendField'}],
    skills: [{n: 'HTML_CSS', lvl: 3}, {n: 'React', lvl: 1}],
    exp: 'Intro_Web_Project', expLabel: 'Intro Web Project'
  }
] AS st
MERGE (s:Student {studentID: st.id})
SET s.studentName = st.name
WITH s, st
MERGE (ex:Experience {name: st.exp})
SET ex.label = st.expLabel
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

// 5. Create Teams & Assign Members + HAS_ASSIGNED_ROLE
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
# Live Reasoning & Assessment Queries (matching neo4j/03_queries.cypher #4, #10, #11, #12)
# ---------------------------------------------------------------------------

QUERY_TEAM_ASSESSMENT = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
WHERE $projectName IS NULL OR p.projectName = $projectName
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
       isUnderfilled: cnt > 0 AND cnt < cap,
       isClash: cnt > cap,
       isMet: cnt = cap
     }) AS roleDistribution,
     collect(CASE WHEN cnt > cap THEN {role: r.name, label: r.label, count: cnt, capacity: cap, students: primaryStudents} END) AS clashesRaw,
     collect(CASE WHEN cnt = 0 THEN {role: r.name, label: r.label, capacity: cap} END) AS missingRaw,
     collect(CASE WHEN cnt > 0 AND cnt < cap THEN {role: r.name, label: r.label, count: cnt, capacity: cap, students: primaryStudents} END) AS underfilledRaw
WITH t, p, roleDistribution,
     [x IN clashesRaw WHERE x IS NOT NULL] AS clashList,
     [x IN missingRaw WHERE x IS NOT NULL] AS missingList,
     [x IN underfilledRaw WHERE x IS NOT NULL] AS underfilledList
// Query #10 / OWL Rule 3: Detect HighlyIncompatibleAssignment on team members
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)
OPTIONAL MATCH (m)-[:HAS_PRIMARY_INTEREST]->(pr:Role)
OPTIONAL MATCH (m)-[:HAS_ASSIGNED_ROLE]->(ar:Role)
OPTIONAL MATCH (m)-[:HAS_PREFERENCE]->(ap:InterestPreference)-[:PREFERS_FIELD]->(ar)
WITH t, p, roleDistribution, clashList, missingList, underfilledList,
     collect(DISTINCT CASE WHEN m IS NOT NULL THEN {
       studentID: m.studentID,
       studentName: m.studentName,
       primaryRole: pr.name,
       assignedRole: ar.name,
       assignedRank: ap.hasRank,
       highlyIncompatible: CASE WHEN ar IS NOT NULL AND ap IS NOT NULL AND ap.hasRank >= 3 THEN true ELSE false END
     } END) AS membersRaw
WITH t, p, roleDistribution, clashList, missingList, underfilledList,
     [m IN membersRaw WHERE m IS NOT NULL] AS members
WITH t, p, roleDistribution, clashList, missingList, underfilledList, members,
     [m IN members WHERE m.highlyIncompatible] AS incompatibleMembers,
     (size(clashList) > 0) AS hasClash,
     (size(missingList) > 0) AS hasMissing,
     (size(underfilledList) > 0) AS hasUnderfilled,
     (size(roleDistribution) > 0 AND all(rd IN roleDistribution WHERE rd.count >= 1)) AS isDiverse,
     (size(roleDistribution) > 0 AND all(rd IN roleDistribution WHERE rd.count = rd.capacity)) AS isBalanced
// Query #12 exact Compatibility Score (0-100) & Reasoning Trace
WITH t, p, roleDistribution, clashList, missingList, underfilledList, members, incompatibleMembers,
     hasClash, hasMissing, hasUnderfilled, isDiverse, isBalanced,
     size(clashList) * 20 AS clashPenalty,
     size(missingList) * 25 AS missingPenalty,
     size(underfilledList) * 15 AS underfilledPenalty,
     size(incompatibleMembers) * 15 AS incompatiblePenalty
WITH t, p, roleDistribution, clashList, missingList, underfilledList, members, incompatibleMembers,
     hasClash, hasMissing, hasUnderfilled, isDiverse, isBalanced,
     clashPenalty, missingPenalty, underfilledPenalty, incompatiblePenalty,
     100 - clashPenalty - missingPenalty - underfilledPenalty - incompatiblePenalty AS rawScore,
     [c IN [
       CASE WHEN isDiverse THEN 'DiverseTeam' ELSE NULL END,
       CASE WHEN isBalanced THEN 'BalancedTeam' ELSE NULL END,
       CASE WHEN hasClash THEN 'TeamWithInterestClash' ELSE NULL END,
       CASE WHEN hasMissing THEN 'TeamWithMissingRole' ELSE NULL END,
       CASE WHEN hasUnderfilled THEN 'TeamWithUnderfilledRole' ELSE NULL END
     ] WHERE c IS NOT NULL] AS classifications
WITH t, p, roleDistribution, clashList, missingList, underfilledList, members, incompatibleMembers,
     hasUnderfilled, classifications,
     clashPenalty, missingPenalty, underfilledPenalty, incompatiblePenalty,
     CASE WHEN rawScore < 0 THEN 0 ELSE rawScore END AS compatibilityScore,
     [part IN [
       CASE WHEN size(clashList) > 0
         THEN 'Interest clash on [' + reduce(acc = '', x IN [cl IN clashList | cl.role] | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(clashPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(missingList) > 0
         THEN 'Missing required role [' + reduce(acc = '', x IN [ms IN missingList | ms.role] | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(missingPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(underfilledList) > 0
         THEN 'Underfilled role [' + reduce(acc = '', x IN [us IN underfilledList | us.role] | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(underfilledPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(incompatibleMembers) > 0
         THEN 'Incompatible assignment [' + reduce(acc = '', x IN [inc IN incompatibleMembers | inc.studentName + '->' + inc.assignedRole + '(Rank ' + toString(inc.assignedRank) + ')'] | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(incompatiblePenalty) + ')'
         ELSE NULL END
     ] WHERE part IS NOT NULL] AS penaltyReasons,
     [
       CASE WHEN classifications = ['DiverseTeam', 'BalancedTeam'] OR ('BalancedTeam' IN classifications) THEN
         t.teamName + ' is classified as BalancedTeam because every required role matches its exact required capacity (' +
         reduce(acc = '', rd IN roleDistribution | acc + CASE WHEN acc = '' THEN '' ELSE ', ' END + rd.role + ': ' + toString(rd.count) + '/' + toString(rd.capacity)) + ').'
       ELSE NULL END,
       CASE WHEN 'DiverseTeam' IN classifications THEN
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
     [us IN underfilledList |
       t.teamName + ' is classified as TeamWithUnderfilledRole on ' + us.role + ' because it has ' + toString(us.count) +
       ' primary-interest member(s) (' +
       reduce(acc = '', idx IN range(0, size(us.students) - 1) | acc + CASE WHEN idx = 0 THEN '' ELSE ', ' END + us.students[idx]) +
       '), while the project requires ' + toString(us.capacity) + '.'
     ] +
     [inc IN incompatibleMembers |
       inc.studentName + ' (' + inc.studentID + ') has a HighlyIncompatibleAssignment on ' + inc.assignedRole +
       ' (ranked #' + toString(inc.assignedRank) + ').'
     ] AS explanationsRaw
RETURN t.teamName AS teamName,
       p.projectName AS projectName,
       size(members) AS memberCount,
       compatibilityScore,
       CASE
         WHEN size(penaltyReasons) = 0
           THEN t.teamName + ' scored 100/100 (DiverseTeam, BalancedTeam): all required roles for ' + p.projectName + ' are covered with 0 interest clashes and 0 incompatible assignments.'
         ELSE t.teamName + ' scored ' + toString(compatibilityScore) + '/100 (' +
              reduce(acc = '', c IN classifications | CASE WHEN acc = '' THEN c ELSE acc + ', ' + c END) +
              '): ' +
              reduce(acc = '', r IN penaltyReasons | CASE WHEN acc = '' THEN r ELSE acc + ' | ' + r END) + '.'
       END AS reasoningTrace,
       roleDistribution,
       [x IN missingList | x.role] AS needsRole,
       [x IN underfilledList | x.role] AS underfilledRoles,
       classifications,
       hasUnderfilled AS isUnderfilled,
       size(incompatibleMembers) > 0 AS hasIncompatibleAssignment,
       members,
       [e IN explanationsRaw WHERE e IS NOT NULL] AS explanations
ORDER BY compatibilityScore DESC, teamName ASC
"""

# Query #10 from neo4j/03_queries.cypher (parameterized by $projectName)
QUERY_INCOMPATIBLE_ASSIGNMENTS = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)
WHERE $projectName IS NULL OR p.projectName = $projectName
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_ASSIGNED_ROLE]->(r:Role)
MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r)
WHERE pref.hasRank >= 3
RETURN t.teamName AS team,
       p.projectName AS project,
       s.studentID AS studentID,
       s.studentName AS student,
       r.name AS assignedRole,
       pref.hasRank AS preferenceRank,
       'HighlyIncompatibleAssignment' AS classification
ORDER BY team, preferenceRank DESC, student
"""

# Query #11 from neo4j/03_queries.cypher (parameterized by $projectName)
QUERY_SKILL_TIE_BREAKERS = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(clashRole:Role)
WHERE $projectName IS NULL OR p.projectName = $projectName
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t, p, clashRole, req.requiredCapacity AS cap, collect(DISTINCT s) AS competing
WHERE size(competing) > cap
UNWIND competing AS student
OPTIONAL MATCH (student)-[hsClash:HAS_SKILL]->(skClash:Skill)-[:SUPPORTS_ROLE]->(clashRole)
WITH t, p, clashRole, student,
     collect(DISTINCT CASE WHEN skClash IS NOT NULL THEN skClash.name + ':' + toString(hsClash.proficiencyLevel) ELSE NULL END) AS clashSkillDetails,
     coalesce(avg(toFloat(hsClash.proficiencyLevel)), 0.0) AS clashRoleAvgProficiency
MATCH (p)-[:REQUIRES_ROLE]->(missingRole:Role)
WHERE NOT EXISTS { (t)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole) }
OPTIONAL MATCH (student)-[:HAS_PREFERENCE]->(prefMissing:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
OPTIONAL MATCH (student)-[hsMiss:HAS_SKILL]->(skMiss:Skill)-[:SUPPORTS_ROLE]->(missingRole)
WITH t, p, clashRole, student, clashSkillDetails, clashRoleAvgProficiency,
     missingRole, prefMissing.hasRank AS missingRolePrefRank,
     collect(DISTINCT CASE WHEN skMiss IS NOT NULL THEN skMiss.name + ':' + toString(hsMiss.proficiencyLevel) ELSE NULL END) AS missingRoleSkillDetails,
     coalesce(avg(toFloat(hsMiss.proficiencyLevel)), 0.0) AS missingRoleAvgProficiency
OPTIONAL MATCH (student)-[:HAS_EXPERIENCE]->(exp:Experience)
WITH t, p, clashRole, student, clashSkillDetails, clashRoleAvgProficiency,
     missingRole, missingRolePrefRank, missingRoleSkillDetails, missingRoleAvgProficiency,
     collect(DISTINCT coalesce(exp.label, exp.name)) AS experiences
RETURN t.teamName AS team,
       p.projectName AS project,
       clashRole.name AS clashingRole,
       student.studentID AS studentID,
       student.studentName AS student,
       round(clashRoleAvgProficiency, 2) AS clashRoleSkillAvg,
       [x IN clashSkillDetails WHERE x IS NOT NULL] AS clashRoleSkills,
       missingRole.name AS candidateMissingRole,
       missingRolePrefRank AS prefRankForMissingRole,
       round(missingRoleAvgProficiency, 2) AS missingRoleSkillAvg,
       [x IN missingRoleSkillDetails WHERE x IS NOT NULL] AS missingRoleSkills,
       experiences,
       CASE
         WHEN missingRolePrefRank = 2 AND missingRoleAvgProficiency >= 3.0
           THEN 'Recommended to Pivot (Rank 2 + Strong Skill)'
         WHEN missingRolePrefRank = 2
           THEN 'Viable Pivot (Rank 2 Preference)'
         WHEN missingRoleAvgProficiency >= 3.5
           THEN 'Skill-Capable Fallback (Low Preference)'
         ELSE 'Keep in Clashing Role'
       END AS tieBreakerRecommendation
ORDER BY team, clashingRole, candidateMissingRole,
         (CASE WHEN prefRankForMissingRole = 2 THEN 0 ELSE 1 END) ASC,
         missingRoleSkillAvg DESC,
         clashRoleSkillAvg ASC
"""

QUERY_STUDENT_RECOMMENDATIONS = """
MATCH (s:Student)
OPTIONAL MATCH (s)-[:ASSIGNED_TO]->(t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)
WHERE $projectName IS NULL OR p.projectName = $projectName OR t IS NULL
WITH s, t, p
WHERE $projectName IS NULL OR p IS NOT NULL OR NOT EXISTS { (s)-[:ASSIGNED_TO]->(:Team) }
OPTIONAL MATCH (s)-[:HAS_PRIMARY_INTEREST]->(pr:Role)
OPTIONAL MATCH (s)-[:HAS_ALTERNATIVE_ROLE]->(ar2:Role)
OPTIONAL MATCH (s)-[:HAS_ASSIGNED_ROLE]->(assignedRole:Role)
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(ap:InterestPreference)-[:PREFERS_FIELD]->(assignedRole)
WITH s, t, p, pr, collect(DISTINCT ar2.name) AS altRoles, assignedRole, ap.hasRank AS assignedRank
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(prefRole:Role)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, pref, prefRole
ORDER BY pref.hasRank ASC
WITH s, t, p, pr, altRoles, assignedRole, assignedRank,
     collect(CASE WHEN pref IS NOT NULL THEN {rank: pref.hasRank, role: prefRole.name, label: prefRole.label} END) AS ranksRaw
OPTIONAL MATCH (s)-[hs:HAS_SKILL]->(sk:Skill)
OPTIONAL MATCH (sk)-[:SUPPORTS_ROLE]->(supRole:Role)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranksRaw,
     collect(DISTINCT CASE WHEN sk IS NOT NULL THEN {
       name: sk.name,
       label: coalesce(sk.label, sk.name),
       proficiencyLevel: toInteger(hs.proficiencyLevel),
       supportsRole: supRole.name
     } END) AS skillsRaw
OPTIONAL MATCH (s)-[:HAS_EXPERIENCE]->(ex:Experience)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranksRaw, skillsRaw,
     collect(DISTINCT coalesce(ex.label, ex.name)) AS experiences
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
OPTIONAL MATCH (s)-[:HAS_PREFERENCE]->(altPref:InterestPreference)-[:PREFERS_FIELD]->(altRole:Role)
WHERE altPref.hasRank >= 2
OPTIONAL MATCH (t)-[:BELONGS_TO_PROJECT]->(p)-[altReq:REQUIRES_ROLE]->(altRole)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(altPeer:Student)-[:HAS_PRIMARY_INTEREST]->(altRole)
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     altPref, altRole, altReq.requiredCapacity AS altCap, count(DISTINCT altPeer) AS altTeamCount
ORDER BY altPref.hasRank ASC
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     collect(CASE WHEN altPref IS NOT NULL THEN {
       rank: altPref.hasRank,
       role: altRole.name,
       label: altRole.label,
       teamCurrentCount: altTeamCount,
       requiredCapacity: altCap,
       resolvesDeficit: (inClash AND altCap IS NOT NULL AND altTeamCount < altCap),
       avoidsNewClash: (inClash AND altCap IS NOT NULL AND altTeamCount < altCap)
     } END) AS clashAlternativesRaw
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     [ca IN clashAlternativesRaw WHERE ca IS NOT NULL] AS allAlternatives,
     // Aligned with Query #10 & OWL Rule 3: requires team membership + assigned role ranked >= 3
     (t IS NOT NULL AND assignedRole IS NOT NULL AND assignedRank IS NOT NULL AND assignedRank >= 3) AS highlyIncompatible
WITH s, t, p, pr, altRoles, assignedRole, assignedRank, ranks, skills, experiences, inClash,
     allAlternatives, highlyIncompatible,
     [ca IN allAlternatives WHERE ca.resolvesDeficit] AS resolvingAlts
RETURN s.studentID AS studentID,
       s.studentName AS studentName,
       t.teamName AS teamName,
       p.projectName AS projectName,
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
WHERE NOT EXISTS { (u)-[:ASSIGNED_TO]->(:Team) }
WITH totalStudents, count(DISTINCT u) AS unassignedStudents
OPTIONAL MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)
WHERE $projectName IS NULL OR p.projectName = $projectName
WITH totalStudents, unassignedStudents, collect(DISTINCT t) AS scopedTeams
RETURN totalStudents,
       unassignedStudents,
       size(scopedTeams) AS totalTeams
"""

# Query #6 (Mixed-state completion, parameterized by $projectName)
QUERY_MIXED_STATE_SUGGESTIONS = """
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(missingRole:Role)
WHERE $projectName IS NULL OR p.projectName = $projectName
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t, p, missingRole, req.requiredCapacity AS cap, count(DISTINCT m) AS currentCount
WHERE currentCount < cap
MATCH (unassigned:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
WHERE NOT EXISTS { (unassigned)-[:ASSIGNED_TO]->(:Team) }
  AND pref.hasRank <= 2
WITH t, p, missingRole, cap, currentCount, unassigned, pref,
     CASE WHEN currentCount = 0 THEN 'missing' ELSE 'underfilled' END AS needStatus,
     CASE WHEN pref.hasRank = 1 THEN 'Primary Match' ELSE 'Alternative Match' END AS matchType
RETURN t.teamName AS targetTeam,
       p.projectName AS projectName,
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
ORDER BY projectName, targetTeam, needStatus, preferenceRank, studentID
"""

# Query #7 from neo4j/03_queries.cypher (Cross-team swap with partner-team balance safety check)
QUERY_CROSS_TEAM_SWAPS = """
MATCH (t1:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req1:REQUIRES_ROLE]->(clashRole:Role)
WHERE $projectName IS NULL OR p.projectName = $projectName
MATCH (t1)-[:HAS_MEMBER]->(s1:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, p, clashRole, req1.requiredCapacity AS clashCap, collect(DISTINCT s1) AS clashingMembers
WHERE size(clashingMembers) > clashCap
MATCH (p)-[reqMiss:REQUIRES_ROLE]->(missingRole:Role)
WHERE NOT EXISTS { (t1)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole) }
MATCH (t2:Team)-[:BELONGS_TO_PROJECT]->(p)
WHERE t2 <> t1
MATCH (t2)-[:HAS_MEMBER]->(s2:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
OPTIONAL MATCH (t2)-[:HAS_MEMBER]->(t2m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t1, t2, p, clashRole, clashCap, missingRole, reqMiss.requiredCapacity AS missingCap,
     clashingMembers, s2, count(DISTINCT t2m) AS t2MissingRoleCount
OPTIONAL MATCH (t2)-[:HAS_MEMBER]->(t2c:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, t2, p, clashRole, clashCap, missingRole, missingCap,
     clashingMembers, s2, t2MissingRoleCount, count(DISTINCT t2c) AS t2ClashRoleCount
UNWIND clashingMembers AS s1
WITH t1, t2, p, clashRole, clashCap, missingRole, missingCap,
     s1, s2, t2MissingRoleCount, t2ClashRoleCount,
     CASE
       WHEN t2MissingRoleCount > missingCap AND t2ClashRoleCount < clashCap
         THEN 'Safe / Mutually Beneficial'
       ELSE 'Unsafe (Breaks Partner Team Balance)'
     END AS swapSafety
RETURN t1.teamName AS clashingTeam,
       p.projectName AS projectName,
       s1.studentID AS moveOutStudentID,
       s1.studentName AS moveOutStudentName,
       clashRole.name AS moveOutPrimaryRole,
       t2.teamName AS partnerTeam,
       s2.studentID AS moveInStudentID,
       s2.studentName AS moveInStudentName,
       missingRole.name AS fillsRole,
       t2MissingRoleCount,
       t2ClashRoleCount,
       swapSafety,
       'Swap ' + s1.studentName + ' (' + t1.teamName + ', clashing on ' + clashRole.name + ') with ' +
       s2.studentName + ' (' + t2.teamName + ', primary ' + missingRole.name + ') — ' + swapSafety + '.' AS explanation
ORDER BY swapSafety ASC, projectName, clashingTeam, moveOutStudentID, partnerTeam, moveInStudentID
"""

QUERY_GRAPH_DATA = """
MATCH (n)
WHERE ($projectName IS NULL AND $teamName IS NULL AND $studentID IS NULL)
   OR (
     $projectName IS NOT NULL AND (
       (n:Project AND n.projectName = $projectName)
       OR (n:Team AND EXISTS { MATCH (n)-[:BELONGS_TO_PROJECT]->(:Project {projectName: $projectName}) })
       OR (n:Student AND EXISTS { MATCH (n)-[:ASSIGNED_TO]->(:Team)-[:BELONGS_TO_PROJECT]->(:Project {projectName: $projectName}) })
       OR (n:InterestPreference AND EXISTS { MATCH (st:Student)-[:HAS_PREFERENCE]->(n) WHERE EXISTS { MATCH (st)-[:ASSIGNED_TO]->(:Team)-[:BELONGS_TO_PROJECT]->(:Project {projectName: $projectName}) } })
       OR (n:Role AND EXISTS { MATCH (:Project {projectName: $projectName})-[:REQUIRES_ROLE]->(n) })
       OR (n:Skill AND EXISTS { MATCH (st:Student)-[:HAS_SKILL]->(n) WHERE EXISTS { MATCH (st)-[:ASSIGNED_TO]->(:Team)-[:BELONGS_TO_PROJECT]->(:Project {projectName: $projectName}) } })
       OR (n:Experience AND EXISTS { MATCH (st:Student)-[:HAS_EXPERIENCE]->(n) WHERE EXISTS { MATCH (st)-[:ASSIGNED_TO]->(:Team)-[:BELONGS_TO_PROJECT]->(:Project {projectName: $projectName}) } })
     )
   )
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
    displayLabel: coalesce(node.studentName, node.teamName, node.label, node.name, node.projectName, 'Rank ' + toString(node.hasRank)),
    properties: properties(node)
  }] AS nodes,
  [e IN edgesRaw WHERE e IS NOT NULL] AS edgesRaw
"""
