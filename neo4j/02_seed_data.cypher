// ============================================================================
// Neo4j Seed Data (20 Students S001-S020, 2 Projects, 4 Teams, 6 Roles, Skills & Experiences)
// Student Team Compatibility Assessment and Role Recommendation System
// ============================================================================

// 1. Create Roles (Fields) — Idempotent MERGE on unique key `name`
UNWIND [
  {name: 'FrontendField',          label: 'Frontend Developer'},
  {name: 'BackendField',           label: 'Backend Developer'},
  {name: 'UIUXField',              label: 'UI/UX Designer'},
  {name: 'DatabaseField',          label: 'Database Administrator'},
  {name: 'ProjectManagementField', label: 'Project Manager'},
  {name: 'QualityAssuranceField',  label: 'Quality Assurance'}
] AS roleDef
MERGE (r:Role {name: roleDef.name})
SET r.label = roleDef.label;

// 2. Create Projects & Required Role Capacities — Idempotent MERGE + SET
// Project 1: KBSE Final Project (original 3-role scenario, intact)
MERGE (proj1:Project {projectName: 'KBSE Final Project'})
WITH proj1
UNWIND [
  {role: 'FrontendField', cap: 1},
  {role: 'BackendField',  cap: 1},
  {role: 'UIUXField',     cap: 1}
] AS req1
MATCH (r:Role {name: req1.role})
MERGE (proj1)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req1.cap;

// Project 2: Campus App Platform (full 6-role scenario)
MERGE (proj2:Project {projectName: 'Campus App Platform'})
WITH proj2
UNWIND [
  {role: 'FrontendField',          cap: 1},
  {role: 'BackendField',           cap: 1},
  {role: 'UIUXField',              cap: 1},
  {role: 'DatabaseField',          cap: 1},
  {role: 'ProjectManagementField', cap: 1},
  {role: 'QualityAssuranceField',  cap: 1}
] AS req2
MATCH (r:Role {name: req2.role})
MERGE (proj2)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req2.cap;

// 3. Create Skills & Link Each Skill to Its Supported Role
UNWIND [
  {name: 'React',      label: 'React',      role: 'FrontendField'},
  {name: 'HTML_CSS',   label: 'HTML & CSS', role: 'FrontendField'},
  {name: 'NodeJS',     label: 'Node.js',    role: 'BackendField'},
  {name: 'Python',     label: 'Python',     role: 'BackendField'},
  {name: 'Figma',      label: 'Figma',      role: 'UIUXField'},
  {name: 'SQL',        label: 'SQL',        role: 'DatabaseField'},
  {name: 'PostgreSQL', label: 'PostgreSQL', role: 'DatabaseField'},
  {name: 'Jira',       label: 'Jira',       role: 'ProjectManagementField'},
  {name: 'Selenium',   label: 'Selenium',   role: 'QualityAssuranceField'},
  {name: 'Cypress',    label: 'Cypress',    role: 'QualityAssuranceField'}
] AS skDef
MERGE (sk:Skill {name: skDef.name})
SET sk.label = skDef.label
WITH sk, skDef
MATCH (r:Role {name: skDef.role})
MERGE (sk)-[:SUPPORTS_ROLE]->(r);

// 4. Create Experience Nodes
UNWIND [
  {name: 'Web_Internship', label: 'Web Development Internship'},
  {name: 'Campus_Org_PM',  label: 'Campus Organization Project Manager'},
  {name: 'QA_Bootcamp',    label: 'Quality Assurance Bootcamp'},
  {name: 'Freelance_UIUX', label: 'Freelance UI/UX Designer'}
] AS expDef
MERGE (e:Experience {name: expDef.name})
SET e.label = expDef.label;

// 5. Create Students (S001-S020) — Idempotent MERGE on unique key `studentID`
UNWIND [
  // Original S001-S007 (KBSE Final Project + Unassigned Gita)
  {sid: 'S001', name: 'Andi'},
  {sid: 'S002', name: 'Budi'},
  {sid: 'S003', name: 'Citra'},
  {sid: 'S004', name: 'Deni'},
  {sid: 'S005', name: 'Eka'},
  {sid: 'S006', name: 'Fajar'},
  {sid: 'S007', name: 'Gita'},
  // Expanded S008-S020 (Campus App Platform + Unassigned Rafi)
  {sid: 'S008', name: 'Raka'},
  {sid: 'S009', name: 'Nabila'},
  {sid: 'S010', name: 'Bagas'},
  {sid: 'S011', name: 'Tiara'},
  {sid: 'S012', name: 'Dimas'},
  {sid: 'S013', name: 'Salsabila'},
  {sid: 'S014', name: 'Iqbal'},
  {sid: 'S015', name: 'Nadia'},
  {sid: 'S016', name: 'Farhan'},
  {sid: 'S017', name: 'Kezia'},
  {sid: 'S018', name: 'Yogi'},
  {sid: 'S019', name: 'Melati'},
  {sid: 'S020', name: 'Rafi'}
] AS st
MERGE (s:Student {studentID: st.sid})
SET s.studentName = st.name;

// 6. Create Ranked Interest Preferences (S001-S020)
UNWIND [
  // --- Team Red (S001-S003, intact) ---
  {sid: 'S001', pid: 'S001_P1', role: 'FrontendField',          rank: 1},
  {sid: 'S001', pid: 'S001_P2', role: 'BackendField',           rank: 2},
  {sid: 'S001', pid: 'S001_P3', role: 'UIUXField',              rank: 3},

  {sid: 'S002', pid: 'S002_P1', role: 'FrontendField',          rank: 1},
  {sid: 'S002', pid: 'S002_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S002', pid: 'S002_P3', role: 'BackendField',           rank: 3},

  {sid: 'S003', pid: 'S003_P1', role: 'UIUXField',              rank: 1},
  {sid: 'S003', pid: 'S003_P2', role: 'FrontendField',          rank: 2},
  {sid: 'S003', pid: 'S003_P3', role: 'BackendField',           rank: 3},

  // --- Team Blue (S004-S006, intact) ---
  {sid: 'S004', pid: 'S004_P1', role: 'FrontendField',          rank: 1},
  {sid: 'S004', pid: 'S004_P2', role: 'BackendField',           rank: 2},
  {sid: 'S004', pid: 'S004_P3', role: 'UIUXField',              rank: 3},

  {sid: 'S005', pid: 'S005_P1', role: 'BackendField',           rank: 1},
  {sid: 'S005', pid: 'S005_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S005', pid: 'S005_P3', role: 'FrontendField',          rank: 3},

  {sid: 'S006', pid: 'S006_P1', role: 'UIUXField',              rank: 1},
  {sid: 'S006', pid: 'S006_P2', role: 'FrontendField',          rank: 2},
  {sid: 'S006', pid: 'S006_P3', role: 'BackendField',           rank: 3},

  // --- Unassigned Gita (S007, intact) ---
  {sid: 'S007', pid: 'S007_P1', role: 'BackendField',           rank: 1},
  {sid: 'S007', pid: 'S007_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S007', pid: 'S007_P3', role: 'FrontendField',          rank: 3},

  // --- Team Green (S008-S013, balanced 6-role team) ---
  {sid: 'S008', pid: 'S008_P1', role: 'FrontendField',          rank: 1},
  {sid: 'S008', pid: 'S008_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S008', pid: 'S008_P3', role: 'QualityAssuranceField',  rank: 3},

  {sid: 'S009', pid: 'S009_P1', role: 'BackendField',           rank: 1},
  {sid: 'S009', pid: 'S009_P2', role: 'DatabaseField',          rank: 2},
  {sid: 'S009', pid: 'S009_P3', role: 'ProjectManagementField', rank: 3},

  {sid: 'S010', pid: 'S010_P1', role: 'UIUXField',              rank: 1},
  {sid: 'S010', pid: 'S010_P2', role: 'FrontendField',          rank: 2},
  {sid: 'S010', pid: 'S010_P3', role: 'DatabaseField',          rank: 3},

  {sid: 'S011', pid: 'S011_P1', role: 'DatabaseField',          rank: 1},
  {sid: 'S011', pid: 'S011_P2', role: 'BackendField',           rank: 2},
  {sid: 'S011', pid: 'S011_P3', role: 'QualityAssuranceField',  rank: 3},

  {sid: 'S012', pid: 'S012_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S012', pid: 'S012_P2', role: 'QualityAssuranceField',  rank: 2},
  {sid: 'S012', pid: 'S012_P3', role: 'BackendField',           rank: 3},

  {sid: 'S013', pid: 'S013_P1', role: 'QualityAssuranceField',  rank: 1},
  {sid: 'S013', pid: 'S013_P2', role: 'ProjectManagementField', rank: 2},
  {sid: 'S013', pid: 'S013_P3', role: 'FrontendField',          rank: 3},

  // --- Team Yellow (S014-S019, Database & QA clashes, missing UIUX & PM) ---
  {sid: 'S014', pid: 'S014_P1', role: 'FrontendField',          rank: 1},
  {sid: 'S014', pid: 'S014_P2', role: 'BackendField',           rank: 2},
  {sid: 'S014', pid: 'S014_P3', role: 'ProjectManagementField', rank: 3},

  {sid: 'S015', pid: 'S015_P1', role: 'BackendField',           rank: 1},
  {sid: 'S015', pid: 'S015_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S015', pid: 'S015_P3', role: 'DatabaseField',          rank: 3},

  {sid: 'S016', pid: 'S016_P1', role: 'DatabaseField',          rank: 1},
  {sid: 'S016', pid: 'S016_P2', role: 'BackendField',           rank: 2},
  {sid: 'S016', pid: 'S016_P3', role: 'UIUXField',              rank: 3},

  {sid: 'S017', pid: 'S017_P1', role: 'DatabaseField',          rank: 1},
  {sid: 'S017', pid: 'S017_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S017', pid: 'S017_P3', role: 'ProjectManagementField', rank: 3},

  {sid: 'S018', pid: 'S018_P1', role: 'QualityAssuranceField',  rank: 1},
  {sid: 'S018', pid: 'S018_P2', role: 'FrontendField',          rank: 2},
  {sid: 'S018', pid: 'S018_P3', role: 'ProjectManagementField', rank: 3},

  {sid: 'S019', pid: 'S019_P1', role: 'QualityAssuranceField',  rank: 1},
  {sid: 'S019', pid: 'S019_P2', role: 'UIUXField',              rank: 2},
  {sid: 'S019', pid: 'S019_P3', role: 'DatabaseField',          rank: 3},

  // --- Unassigned Rafi (S020, fills Team Yellow's missing ProjectManagementField) ---
  {sid: 'S020', pid: 'S020_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S020', pid: 'S020_P2', role: 'QualityAssuranceField',  rank: 2},
  {sid: 'S020', pid: 'S020_P3', role: 'BackendField',           rank: 3}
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
MERGE (s)-[rec:IS_RECOMMENDED_FOR]->(r)
SET rec.reason = 'Rank 1 primary preference';

// Link Rank 2 as Alternative Role
MATCH (s:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r:Role)
WHERE pref.hasRank = 2
MERGE (s)-[:HAS_ALTERNATIVE_ROLE]->(r);

// 7. Create Pre-Formed Teams & Link to Projects
UNWIND [
  {team: 'Team Red',    project: 'KBSE Final Project'},
  {team: 'Team Blue',   project: 'KBSE Final Project'},
  {team: 'Team Green',  project: 'Campus App Platform'},
  {team: 'Team Yellow', project: 'Campus App Platform'}
] AS tp
MERGE (t:Team {teamName: tp.team})
WITH t, tp
MATCH (proj:Project {projectName: tp.project})
MERGE (t)-[:BELONGS_TO_PROJECT]->(proj);

// Team Membership (Gita S007 and Rafi S020 remain Unassigned)
UNWIND [
  {team: 'Team Red',    sid: 'S001'},
  {team: 'Team Red',    sid: 'S002'},
  {team: 'Team Red',    sid: 'S003'},
  {team: 'Team Blue',   sid: 'S004'},
  {team: 'Team Blue',   sid: 'S005'},
  {team: 'Team Blue',   sid: 'S006'},
  {team: 'Team Green',  sid: 'S008'},
  {team: 'Team Green',  sid: 'S009'},
  {team: 'Team Green',  sid: 'S010'},
  {team: 'Team Green',  sid: 'S011'},
  {team: 'Team Green',  sid: 'S012'},
  {team: 'Team Green',  sid: 'S013'},
  {team: 'Team Yellow', sid: 'S014'},
  {team: 'Team Yellow', sid: 'S015'},
  {team: 'Team Yellow', sid: 'S016'},
  {team: 'Team Yellow', sid: 'S017'},
  {team: 'Team Yellow', sid: 'S018'},
  {team: 'Team Yellow', sid: 'S019'}
] AS m
MATCH (t:Team {teamName: m.team})
MATCH (s:Student {studentID: m.sid})
MERGE (t)-[:HAS_MEMBER]->(s)
MERGE (s)-[:ASSIGNED_TO]->(t);

// 8. Assign Roles for Pre-Formed Team Members (OWL Rule 3 Parity)
// Budi (S002 -> BackendField Rank 3) and Yogi (S018 -> ProjectManagementField Rank 3) trigger HighlyIncompatibleAssignment
UNWIND [
  {sid: 'S001', role: 'FrontendField'},
  {sid: 'S002', role: 'BackendField'},
  {sid: 'S003', role: 'UIUXField'},
  {sid: 'S004', role: 'FrontendField'},
  {sid: 'S005', role: 'BackendField'},
  {sid: 'S006', role: 'UIUXField'},
  {sid: 'S008', role: 'FrontendField'},
  {sid: 'S009', role: 'BackendField'},
  {sid: 'S010', role: 'UIUXField'},
  {sid: 'S011', role: 'DatabaseField'},
  {sid: 'S012', role: 'ProjectManagementField'},
  {sid: 'S013', role: 'QualityAssuranceField'},
  {sid: 'S014', role: 'FrontendField'},
  {sid: 'S015', role: 'BackendField'},
  {sid: 'S016', role: 'DatabaseField'},
  {sid: 'S017', role: 'UIUXField'},
  {sid: 'S018', role: 'ProjectManagementField'},
  {sid: 'S019', role: 'QualityAssuranceField'}
] AS a
MATCH (s:Student {studentID: a.sid})
MATCH (r:Role {name: a.role})
MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r);

// 9. Link Student Skills with Integer Proficiency Level (1-5 Scale) — Idempotent MERGE + SET
UNWIND [
  // Team Red (Andi has strong Backend skills as tie-breaker vs Budi)
  {sid: 'S001', skill: 'React',      level: 4},
  {sid: 'S001', skill: 'HTML_CSS',   level: 4},
  {sid: 'S001', skill: 'NodeJS',     level: 4},
  {sid: 'S001', skill: 'Python',     level: 3},

  {sid: 'S002', skill: 'React',      level: 4},
  {sid: 'S002', skill: 'HTML_CSS',   level: 5},
  {sid: 'S002', skill: 'Figma',      level: 3},
  {sid: 'S002', skill: 'NodeJS',     level: 1},

  {sid: 'S003', skill: 'Figma',      level: 5},
  {sid: 'S003', skill: 'HTML_CSS',   level: 4},

  // Team Blue
  {sid: 'S004', skill: 'React',      level: 4},
  {sid: 'S004', skill: 'HTML_CSS',   level: 4},
  {sid: 'S004', skill: 'NodeJS',     level: 3},

  {sid: 'S005', skill: 'NodeJS',     level: 5},
  {sid: 'S005', skill: 'Python',     level: 4},
  {sid: 'S005', skill: 'PostgreSQL', level: 3},

  {sid: 'S006', skill: 'Figma',      level: 4},
  {sid: 'S006', skill: 'HTML_CSS',   level: 3},

  // Unassigned Gita
  {sid: 'S007', skill: 'NodeJS',     level: 5},
  {sid: 'S007', skill: 'Python',     level: 4},
  {sid: 'S007', skill: 'SQL',        level: 3},

  // Team Green (Balanced 6-role)
  {sid: 'S008', skill: 'React',      level: 5},
  {sid: 'S008', skill: 'HTML_CSS',   level: 4},
  {sid: 'S008', skill: 'Figma',      level: 3},

  {sid: 'S009', skill: 'NodeJS',     level: 4},
  {sid: 'S009', skill: 'Python',     level: 5},
  {sid: 'S009', skill: 'PostgreSQL', level: 4},

  {sid: 'S010', skill: 'Figma',      level: 5},
  {sid: 'S010', skill: 'HTML_CSS',   level: 4},

  {sid: 'S011', skill: 'SQL',        level: 5},
  {sid: 'S011', skill: 'PostgreSQL', level: 5},
  {sid: 'S011', skill: 'Python',     level: 3},

  {sid: 'S012', skill: 'Jira',       level: 5},
  {sid: 'S012', skill: 'Cypress',    level: 3},

  {sid: 'S013', skill: 'Selenium',   level: 4},
  {sid: 'S013', skill: 'Cypress',    level: 5},
  {sid: 'S013', skill: 'Jira',       level: 3},

  // Team Yellow (Database & QA clash tie-breakers)
  {sid: 'S014', skill: 'React',      level: 4},
  {sid: 'S014', skill: 'HTML_CSS',   level: 4},
  {sid: 'S014', skill: 'NodeJS',     level: 3},

  {sid: 'S015', skill: 'NodeJS',     level: 4},
  {sid: 'S015', skill: 'Python',     level: 4},
  {sid: 'S015', skill: 'Figma',      level: 3},

  {sid: 'S016', skill: 'SQL',        level: 5},
  {sid: 'S016', skill: 'PostgreSQL', level: 4},
  {sid: 'S016', skill: 'Python',     level: 3},

  {sid: 'S017', skill: 'SQL',        level: 3},
  {sid: 'S017', skill: 'PostgreSQL', level: 3},
  {sid: 'S017', skill: 'Figma',      level: 4},

  {sid: 'S018', skill: 'Selenium',   level: 3},
  {sid: 'S018', skill: 'React',      level: 3},
  {sid: 'S018', skill: 'Jira',       level: 2},

  {sid: 'S019', skill: 'Selenium',   level: 4},
  {sid: 'S019', skill: 'Cypress',    level: 4},
  {sid: 'S019', skill: 'Figma',      level: 4},

  // Unassigned Rafi
  {sid: 'S020', skill: 'Jira',       level: 5},
  {sid: 'S020', skill: 'Selenium',   level: 3},
  {sid: 'S020', skill: 'Cypress',    level: 3}
] AS skRow
MATCH (s:Student {studentID: skRow.sid})
MATCH (sk:Skill {name: skRow.skill})
MERGE (s)-[hs:HAS_SKILL]->(sk)
SET hs.proficiencyLevel = skRow.level;

// 10. Link Student Experiences — Idempotent MERGE
UNWIND [
  {sid: 'S001', exp: 'Web_Internship'},
  {sid: 'S003', exp: 'Freelance_UIUX'},
  {sid: 'S004', exp: 'Web_Internship'},
  {sid: 'S005', exp: 'Web_Internship'},
  {sid: 'S006', exp: 'Freelance_UIUX'},
  {sid: 'S007', exp: 'Web_Internship'},
  {sid: 'S008', exp: 'Web_Internship'},
  {sid: 'S009', exp: 'Web_Internship'},
  {sid: 'S010', exp: 'Freelance_UIUX'},
  {sid: 'S011', exp: 'Web_Internship'},
  {sid: 'S012', exp: 'Campus_Org_PM'},
  {sid: 'S013', exp: 'QA_Bootcamp'},
  {sid: 'S014', exp: 'Web_Internship'},
  {sid: 'S015', exp: 'Web_Internship'},
  {sid: 'S016', exp: 'Web_Internship'},
  {sid: 'S017', exp: 'Freelance_UIUX'},
  {sid: 'S018', exp: 'QA_Bootcamp'},
  {sid: 'S019', exp: 'QA_Bootcamp'},
  {sid: 'S019', exp: 'Freelance_UIUX'},
  {sid: 'S020', exp: 'Campus_Org_PM'}
] AS expRow
MATCH (s:Student {studentID: expRow.sid})
MATCH (e:Experience {name: expRow.exp})
MERGE (s)-[:HAS_EXPERIENCE]->(e);
