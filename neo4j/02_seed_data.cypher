// ============================================================================
// Neo4j Seed Data (Section 6 Test Scenario)
// Student Team Compatibility Assessment and Role Recommendation System
// ============================================================================

// 1. Create Roles (Fields)
MERGE (:Role {name: 'FrontendField', label: 'Frontend Developer'});
MERGE (:Role {name: 'BackendField', label: 'Backend Developer'});
MERGE (:Role {name: 'UIUXField', label: 'UI/UX Designer'});
MERGE (:Role {name: 'DatabaseField', label: 'Database Administrator'});
MERGE (:Role {name: 'ProjectManagementField', label: 'Project Manager'});
MERGE (:Role {name: 'QualityAssuranceField', label: 'Quality Assurance'});

// 2. Create Project & Required Role Capacities
MERGE (proj:Project {projectName: 'KBSE Final Project'})

WITH proj
MATCH (fe:Role {name: 'FrontendField'}),
      (be:Role {name: 'BackendField'}),
      (ux:Role {name: 'UIUXField'})
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(fe)
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(be)
MERGE (proj)-[:REQUIRES_ROLE {requiredCapacity: 1}]->(ux);

// 3. Create Students
MERGE (:Student {studentID: 'S001', studentName: 'Andi'});
MERGE (:Student {studentID: 'S002', studentName: 'Budi'});
MERGE (:Student {studentID: 'S003', studentName: 'Citra'});
MERGE (:Student {studentID: 'S004', studentName: 'Deni'});
MERGE (:Student {studentID: 'S005', studentName: 'Eka'});
MERGE (:Student {studentID: 'S006', studentName: 'Fajar'});
MERGE (:Student {studentID: 'S007', studentName: 'Gita'});

// 4. Create Ranked Interest Preferences
UNWIND [
  {sid: 'S001', pid: 'S001_P1', role: 'FrontendField', rank: 1},
  {sid: 'S001', pid: 'S001_P2', role: 'BackendField',  rank: 2},
  {sid: 'S001', pid: 'S001_P3', role: 'UIUXField',     rank: 3},

  {sid: 'S002', pid: 'S002_P1', role: 'FrontendField', rank: 1},
  {sid: 'S002', pid: 'S002_P2', role: 'UIUXField',     rank: 2},
  {sid: 'S002', pid: 'S002_P3', role: 'BackendField',  rank: 3},

  {sid: 'S003', pid: 'S003_P1', role: 'UIUXField',     rank: 1},
  {sid: 'S003', pid: 'S003_P2', role: 'FrontendField', rank: 2},
  {sid: 'S003', pid: 'S003_P3', role: 'BackendField',  rank: 3},

  {sid: 'S004', pid: 'S004_P1', role: 'FrontendField', rank: 1},
  {sid: 'S004', pid: 'S004_P2', role: 'BackendField',  rank: 2},
  {sid: 'S004', pid: 'S004_P3', role: 'UIUXField',     rank: 3},

  {sid: 'S005', pid: 'S005_P1', role: 'BackendField',  rank: 1},
  {sid: 'S005', pid: 'S005_P2', role: 'UIUXField',     rank: 2},
  {sid: 'S005', pid: 'S005_P3', role: 'FrontendField', rank: 3},

  {sid: 'S006', pid: 'S006_P1', role: 'UIUXField',     rank: 1},
  {sid: 'S006', pid: 'S006_P2', role: 'FrontendField', rank: 2},
  {sid: 'S006', pid: 'S006_P3', role: 'BackendField',  rank: 3},

  // Gita (Unassigned student for mixed-state team completion)
  {sid: 'S007', pid: 'S007_P1', role: 'BackendField',  rank: 1},
  {sid: 'S007', pid: 'S007_P2', role: 'UIUXField',     rank: 2},
  {sid: 'S007', pid: 'S007_P3', role: 'FrontendField', rank: 3}
] AS row
MATCH (s:Student {studentID: row.sid})
MATCH (r:Role {name: row.role})
MERGE (pref:InterestPreference {prefID: row.pid})
SET pref.hasRank = row.rank
MERGE (s)-[:HAS_PREFERENCE]->(pref)
MERGE (pref)-[:PREFERS_FIELD]->(r)
WITH s, r, row
WHERE row.rank = 1
MERGE (s)-[:HAS_PRIMARY_INTEREST]->(r)
MERGE (s)-[:IS_RECOMMENDED_FOR {reason: 'Rank 1 primary preference'}]->(r);

// Link Rank 2 as Alternative Role
MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
WHERE pref.hasRank = 2
MERGE (s)-[:HAS_ALTERNATIVE_ROLE]->(r);

// 5. Create Pre-Formed Teams (Team Red & Team Blue)
MERGE (tr:Team {teamName: 'Team Red'})
MERGE (tb:Team {teamName: 'Team Blue'})
WITH tr, tb
MATCH (proj:Project {projectName: 'KBSE Final Project'})
MERGE (tr)-[:BELONGS_TO_PROJECT]->(proj)
MERGE (tb)-[:BELONGS_TO_PROJECT]->(proj);

UNWIND [
  {team: 'Team Red',  sid: 'S001'},
  {team: 'Team Red',  sid: 'S002'},
  {team: 'Team Red',  sid: 'S003'},
  {team: 'Team Blue', sid: 'S004'},
  {team: 'Team Blue', sid: 'S005'},
  {team: 'Team Blue', sid: 'S006'}
] AS m
MATCH (t:Team {teamName: m.team})
MATCH (s:Student {studentID: m.sid})
MERGE (t)-[:HAS_MEMBER]->(s)
MERGE (s)-[:ASSIGNED_TO]->(t);
