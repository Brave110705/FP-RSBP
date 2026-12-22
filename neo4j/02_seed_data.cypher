// ============================================================================
// Neo4j Seed Data (50 Students S001-S050, 4 Projects, 9 Teams, 6 Roles, 10 Skills, 4 Experiences)
// Student Team Compatibility Assessment and Role Recommendation System
// Idempotent MERGE ... SET statements compatible with Neo4j 5 (Cypher 5)
// ============================================================================

// 1. Create Roles (Fields)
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

// 2. Create Projects & Required Role Capacities
MERGE (proj1:Project {projectName: 'KBSE Final Project'})
WITH proj1
UNWIND [
  {role: 'FrontendField', cap: 1},
  {role: 'BackendField', cap: 1},
  {role: 'UIUXField', cap: 1}
] AS req1
MATCH (r:Role {name: req1.role})
MERGE (proj1)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req1.cap;

MERGE (proj2:Project {projectName: 'Campus App Platform'})
WITH proj2
UNWIND [
  {role: 'FrontendField', cap: 1},
  {role: 'BackendField', cap: 1},
  {role: 'UIUXField', cap: 1},
  {role: 'DatabaseField', cap: 1},
  {role: 'ProjectManagementField', cap: 1},
  {role: 'QualityAssuranceField', cap: 1}
] AS req2
MATCH (r:Role {name: req2.role})
MERGE (proj2)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req2.cap;

MERGE (proj3:Project {projectName: 'Smart Campus Transit'})
WITH proj3
UNWIND [
  {role: 'FrontendField', cap: 1},
  {role: 'BackendField', cap: 1},
  {role: 'UIUXField', cap: 1},
  {role: 'DatabaseField', cap: 1},
  {role: 'ProjectManagementField', cap: 1},
  {role: 'QualityAssuranceField', cap: 1}
] AS req3
MATCH (r:Role {name: req3.role})
MERGE (proj3)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req3.cap;

MERGE (proj4:Project {projectName: 'Student Health Portal'})
WITH proj4
UNWIND [
  {role: 'FrontendField', cap: 1},
  {role: 'BackendField', cap: 1},
  {role: 'UIUXField', cap: 1},
  {role: 'DatabaseField', cap: 1},
  {role: 'ProjectManagementField', cap: 1},
  {role: 'QualityAssuranceField', cap: 1}
] AS req4
MATCH (r:Role {name: req4.role})
MERGE (proj4)-[rel:REQUIRES_ROLE]->(r)
SET rel.requiredCapacity = req4.cap;

// 3. Create Skills & Link Each Skill to Its Supported Role
UNWIND [
  {name: 'React', label: 'React', role: 'FrontendField'},
  {name: 'HTML_CSS', label: 'HTML & CSS', role: 'FrontendField'},
  {name: 'NodeJS', label: 'Node.js', role: 'BackendField'},
  {name: 'Python', label: 'Python', role: 'BackendField'},
  {name: 'Figma', label: 'Figma', role: 'UIUXField'},
  {name: 'SQL', label: 'SQL', role: 'DatabaseField'},
  {name: 'PostgreSQL', label: 'PostgreSQL', role: 'DatabaseField'},
  {name: 'Jira', label: 'Jira', role: 'ProjectManagementField'},
  {name: 'Selenium', label: 'Selenium', role: 'QualityAssuranceField'},
  {name: 'Cypress', label: 'Cypress', role: 'QualityAssuranceField'}
] AS skDef
MERGE (sk:Skill {name: skDef.name})
SET sk.label = skDef.label
WITH sk, skDef
MATCH (r:Role {name: skDef.role})
MERGE (sk)-[:SUPPORTS_ROLE]->(r);

// 4. Create Experience Nodes
UNWIND [
  {name: 'Web_Internship', label: 'Web Development Internship'},
  {name: 'Campus_Org_PM', label: 'Campus Organization Project Manager'},
  {name: 'QA_Bootcamp', label: 'Quality Assurance Bootcamp'},
  {name: 'Freelance_UIUX', label: 'Freelance UI/UX Designer'}
] AS expDef
MERGE (e:Experience {name: expDef.name})
SET e.label = expDef.label;

// 5. Create Students (S001-S050)
UNWIND [
  {sid: 'S001', name: 'Andi'},
  {sid: 'S002', name: 'Budi'},
  {sid: 'S003', name: 'Citra'},
  {sid: 'S004', name: 'Deni'},
  {sid: 'S005', name: 'Eka'},
  {sid: 'S006', name: 'Fajar'},
  {sid: 'S007', name: 'Gita'},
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
  {sid: 'S020', name: 'Rafi'},
  {sid: 'S021', name: 'Alya'},
  {sid: 'S022', name: 'Bintang'},
  {sid: 'S023', name: 'Cahya'},
  {sid: 'S024', name: 'Danang'},
  {sid: 'S025', name: 'Elvira'},
  {sid: 'S026', name: 'Fadhil'},
  {sid: 'S027', name: 'Galih'},
  {sid: 'S028', name: 'Hana'},
  {sid: 'S029', name: 'Irfan'},
  {sid: 'S030', name: 'Jihan'},
  {sid: 'S031', name: 'Kevin'},
  {sid: 'S032', name: 'Laras'},
  {sid: 'S033', name: 'Mahesa'},
  {sid: 'S034', name: 'Naufal'},
  {sid: 'S035', name: 'Olivia'},
  {sid: 'S036', name: 'Prama'},
  {sid: 'S037', name: 'Qonita'},
  {sid: 'S038', name: 'Reza'},
  {sid: 'S039', name: 'Syifa'},
  {sid: 'S040', name: 'Tegar'},
  {sid: 'S041', name: 'Utami'},
  {sid: 'S042', name: 'Vino'},
  {sid: 'S043', name: 'Wulan'},
  {sid: 'S044', name: 'Yudha'},
  {sid: 'S045', name: 'Zahra'},
  {sid: 'S046', name: 'Arya'},
  {sid: 'S047', name: 'Bella'},
  {sid: 'S048', name: 'Candra'},
  {sid: 'S049', name: 'Dinda'},
  {sid: 'S050', name: 'Endra'}
] AS st
MERGE (s:Student {studentID: st.sid})
SET s.studentName = st.name;

// 6. Create Ranked Interest Preferences (150 total)
UNWIND [
  {sid: 'S001', pid: 'S001_P1', role: 'FrontendField', rank: 1},
  {sid: 'S001', pid: 'S001_P2', role: 'BackendField', rank: 2},
  {sid: 'S001', pid: 'S001_P3', role: 'UIUXField', rank: 3},
  {sid: 'S002', pid: 'S002_P1', role: 'FrontendField', rank: 1},
  {sid: 'S002', pid: 'S002_P2', role: 'UIUXField', rank: 2},
  {sid: 'S002', pid: 'S002_P3', role: 'BackendField', rank: 3},
  {sid: 'S003', pid: 'S003_P1', role: 'UIUXField', rank: 1},
  {sid: 'S003', pid: 'S003_P2', role: 'FrontendField', rank: 2},
  {sid: 'S003', pid: 'S003_P3', role: 'BackendField', rank: 3},
  {sid: 'S004', pid: 'S004_P1', role: 'FrontendField', rank: 1},
  {sid: 'S004', pid: 'S004_P2', role: 'BackendField', rank: 2},
  {sid: 'S004', pid: 'S004_P3', role: 'UIUXField', rank: 3},
  {sid: 'S005', pid: 'S005_P1', role: 'BackendField', rank: 1},
  {sid: 'S005', pid: 'S005_P2', role: 'UIUXField', rank: 2},
  {sid: 'S005', pid: 'S005_P3', role: 'FrontendField', rank: 3},
  {sid: 'S006', pid: 'S006_P1', role: 'UIUXField', rank: 1},
  {sid: 'S006', pid: 'S006_P2', role: 'FrontendField', rank: 2},
  {sid: 'S006', pid: 'S006_P3', role: 'BackendField', rank: 3},
  {sid: 'S007', pid: 'S007_P1', role: 'BackendField', rank: 1},
  {sid: 'S007', pid: 'S007_P2', role: 'UIUXField', rank: 2},
  {sid: 'S007', pid: 'S007_P3', role: 'FrontendField', rank: 3},
  {sid: 'S008', pid: 'S008_P1', role: 'FrontendField', rank: 1},
  {sid: 'S008', pid: 'S008_P2', role: 'UIUXField', rank: 2},
  {sid: 'S008', pid: 'S008_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S009', pid: 'S009_P1', role: 'BackendField', rank: 1},
  {sid: 'S009', pid: 'S009_P2', role: 'DatabaseField', rank: 2},
  {sid: 'S009', pid: 'S009_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S010', pid: 'S010_P1', role: 'UIUXField', rank: 1},
  {sid: 'S010', pid: 'S010_P2', role: 'FrontendField', rank: 2},
  {sid: 'S010', pid: 'S010_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S011', pid: 'S011_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S011', pid: 'S011_P2', role: 'BackendField', rank: 2},
  {sid: 'S011', pid: 'S011_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S012', pid: 'S012_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S012', pid: 'S012_P2', role: 'QualityAssuranceField', rank: 2},
  {sid: 'S012', pid: 'S012_P3', role: 'BackendField', rank: 3},
  {sid: 'S013', pid: 'S013_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S013', pid: 'S013_P2', role: 'ProjectManagementField', rank: 2},
  {sid: 'S013', pid: 'S013_P3', role: 'FrontendField', rank: 3},
  {sid: 'S014', pid: 'S014_P1', role: 'FrontendField', rank: 1},
  {sid: 'S014', pid: 'S014_P2', role: 'BackendField', rank: 2},
  {sid: 'S014', pid: 'S014_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S015', pid: 'S015_P1', role: 'BackendField', rank: 1},
  {sid: 'S015', pid: 'S015_P2', role: 'UIUXField', rank: 2},
  {sid: 'S015', pid: 'S015_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S016', pid: 'S016_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S016', pid: 'S016_P2', role: 'BackendField', rank: 2},
  {sid: 'S016', pid: 'S016_P3', role: 'UIUXField', rank: 3},
  {sid: 'S017', pid: 'S017_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S017', pid: 'S017_P2', role: 'UIUXField', rank: 2},
  {sid: 'S017', pid: 'S017_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S018', pid: 'S018_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S018', pid: 'S018_P2', role: 'FrontendField', rank: 2},
  {sid: 'S018', pid: 'S018_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S019', pid: 'S019_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S019', pid: 'S019_P2', role: 'UIUXField', rank: 2},
  {sid: 'S019', pid: 'S019_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S020', pid: 'S020_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S020', pid: 'S020_P2', role: 'QualityAssuranceField', rank: 2},
  {sid: 'S020', pid: 'S020_P3', role: 'BackendField', rank: 3},
  {sid: 'S021', pid: 'S021_P1', role: 'FrontendField', rank: 1},
  {sid: 'S021', pid: 'S021_P2', role: 'UIUXField', rank: 2},
  {sid: 'S021', pid: 'S021_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S022', pid: 'S022_P1', role: 'BackendField', rank: 1},
  {sid: 'S022', pid: 'S022_P2', role: 'DatabaseField', rank: 2},
  {sid: 'S022', pid: 'S022_P3', role: 'UIUXField', rank: 3},
  {sid: 'S023', pid: 'S023_P1', role: 'UIUXField', rank: 1},
  {sid: 'S023', pid: 'S023_P2', role: 'ProjectManagementField', rank: 2},
  {sid: 'S023', pid: 'S023_P3', role: 'BackendField', rank: 3},
  {sid: 'S024', pid: 'S024_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S024', pid: 'S024_P2', role: 'BackendField', rank: 2},
  {sid: 'S024', pid: 'S024_P3', role: 'FrontendField', rank: 3},
  {sid: 'S025', pid: 'S025_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S025', pid: 'S025_P2', role: 'UIUXField', rank: 2},
  {sid: 'S025', pid: 'S025_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S026', pid: 'S026_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S026', pid: 'S026_P2', role: 'BackendField', rank: 2},
  {sid: 'S026', pid: 'S026_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S027', pid: 'S027_P1', role: 'FrontendField', rank: 1},
  {sid: 'S027', pid: 'S027_P2', role: 'DatabaseField', rank: 2},
  {sid: 'S027', pid: 'S027_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S028', pid: 'S028_P1', role: 'FrontendField', rank: 1},
  {sid: 'S028', pid: 'S028_P2', role: 'UIUXField', rank: 2},
  {sid: 'S028', pid: 'S028_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S029', pid: 'S029_P1', role: 'BackendField', rank: 1},
  {sid: 'S029', pid: 'S029_P2', role: 'DatabaseField', rank: 2},
  {sid: 'S029', pid: 'S029_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S030', pid: 'S030_P1', role: 'UIUXField', rank: 1},
  {sid: 'S030', pid: 'S030_P2', role: 'FrontendField', rank: 2},
  {sid: 'S030', pid: 'S030_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S031', pid: 'S031_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S031', pid: 'S031_P2', role: 'BackendField', rank: 2},
  {sid: 'S031', pid: 'S031_P3', role: 'UIUXField', rank: 3},
  {sid: 'S032', pid: 'S032_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S032', pid: 'S032_P2', role: 'ProjectManagementField', rank: 2},
  {sid: 'S032', pid: 'S032_P3', role: 'BackendField', rank: 3},
  {sid: 'S033', pid: 'S033_P1', role: 'FrontendField', rank: 1},
  {sid: 'S033', pid: 'S033_P2', role: 'UIUXField', rank: 2},
  {sid: 'S033', pid: 'S033_P3', role: 'BackendField', rank: 3},
  {sid: 'S034', pid: 'S034_P1', role: 'BackendField', rank: 1},
  {sid: 'S034', pid: 'S034_P2', role: 'DatabaseField', rank: 2},
  {sid: 'S034', pid: 'S034_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S035', pid: 'S035_P1', role: 'UIUXField', rank: 1},
  {sid: 'S035', pid: 'S035_P2', role: 'ProjectManagementField', rank: 2},
  {sid: 'S035', pid: 'S035_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S036', pid: 'S036_P1', role: 'BackendField', rank: 1},
  {sid: 'S036', pid: 'S036_P2', role: 'QualityAssuranceField', rank: 2},
  {sid: 'S036', pid: 'S036_P3', role: 'FrontendField', rank: 3},
  {sid: 'S037', pid: 'S037_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S037', pid: 'S037_P2', role: 'BackendField', rank: 2},
  {sid: 'S037', pid: 'S037_P3', role: 'UIUXField', rank: 3},
  {sid: 'S038', pid: 'S038_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S038', pid: 'S038_P2', role: 'QualityAssuranceField', rank: 2},
  {sid: 'S038', pid: 'S038_P3', role: 'BackendField', rank: 3},
  {sid: 'S039', pid: 'S039_P1', role: 'FrontendField', rank: 1},
  {sid: 'S039', pid: 'S039_P2', role: 'UIUXField', rank: 2},
  {sid: 'S039', pid: 'S039_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S040', pid: 'S040_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S040', pid: 'S040_P2', role: 'BackendField', rank: 2},
  {sid: 'S040', pid: 'S040_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S041', pid: 'S041_P1', role: 'UIUXField', rank: 1},
  {sid: 'S041', pid: 'S041_P2', role: 'FrontendField', rank: 2},
  {sid: 'S041', pid: 'S041_P3', role: 'QualityAssuranceField', rank: 3},
  {sid: 'S042', pid: 'S042_P1', role: 'ProjectManagementField', rank: 1},
  {sid: 'S042', pid: 'S042_P2', role: 'QualityAssuranceField', rank: 2},
  {sid: 'S042', pid: 'S042_P3', role: 'BackendField', rank: 3},
  {sid: 'S043', pid: 'S043_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S043', pid: 'S043_P2', role: 'BackendField', rank: 2},
  {sid: 'S043', pid: 'S043_P3', role: 'UIUXField', rank: 3},
  {sid: 'S044', pid: 'S044_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S044', pid: 'S044_P2', role: 'FrontendField', rank: 2},
  {sid: 'S044', pid: 'S044_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S045', pid: 'S045_P1', role: 'BackendField', rank: 1},
  {sid: 'S045', pid: 'S045_P2', role: 'FrontendField', rank: 2},
  {sid: 'S045', pid: 'S045_P3', role: 'UIUXField', rank: 3},
  {sid: 'S046', pid: 'S046_P1', role: 'BackendField', rank: 1},
  {sid: 'S046', pid: 'S046_P2', role: 'UIUXField', rank: 2},
  {sid: 'S046', pid: 'S046_P3', role: 'FrontendField', rank: 3},
  {sid: 'S047', pid: 'S047_P1', role: 'UIUXField', rank: 1},
  {sid: 'S047', pid: 'S047_P2', role: 'FrontendField', rank: 2},
  {sid: 'S047', pid: 'S047_P3', role: 'BackendField', rank: 3},
  {sid: 'S048', pid: 'S048_P1', role: 'DatabaseField', rank: 1},
  {sid: 'S048', pid: 'S048_P2', role: 'BackendField', rank: 2},
  {sid: 'S048', pid: 'S048_P3', role: 'ProjectManagementField', rank: 3},
  {sid: 'S049', pid: 'S049_P1', role: 'QualityAssuranceField', rank: 1},
  {sid: 'S049', pid: 'S049_P2', role: 'UIUXField', rank: 2},
  {sid: 'S049', pid: 'S049_P3', role: 'DatabaseField', rank: 3},
  {sid: 'S050', pid: 'S050_P1', role: 'FrontendField', rank: 1},
  {sid: 'S050', pid: 'S050_P2', role: 'UIUXField', rank: 2},
  {sid: 'S050', pid: 'S050_P3', role: 'QualityAssuranceField', rank: 3}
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

// 7. Create Pre-Formed Teams (9 Teams across 4 Projects)
UNWIND [
  {team: 'Team Red', project: 'KBSE Final Project'},
  {team: 'Team Blue', project: 'KBSE Final Project'},
  {team: 'Team Silver', project: 'KBSE Final Project'},
  {team: 'Team Green', project: 'Campus App Platform'},
  {team: 'Team Yellow', project: 'Campus App Platform'},
  {team: 'Team Cobalt', project: 'Smart Campus Transit'},
  {team: 'Team Amber', project: 'Smart Campus Transit'},
  {team: 'Team Teal', project: 'Student Health Portal'},
  {team: 'Team Coral', project: 'Student Health Portal'}
] AS tp
MERGE (t:Team {teamName: tp.team})
WITH t, tp
MATCH (proj:Project {projectName: tp.project})
MERGE (t)-[:BELONGS_TO_PROJECT]->(proj);

// Team Memberships (Gita S007, Rafi S020, Candra S048, Dinda S049, Endra S050 remain Unassigned)
UNWIND [
  {team: 'Team Red', sid: 'S001'},
  {team: 'Team Red', sid: 'S002'},
  {team: 'Team Red', sid: 'S003'},
  {team: 'Team Blue', sid: 'S004'},
  {team: 'Team Blue', sid: 'S005'},
  {team: 'Team Blue', sid: 'S006'},
  {team: 'Team Green', sid: 'S008'},
  {team: 'Team Green', sid: 'S009'},
  {team: 'Team Green', sid: 'S010'},
  {team: 'Team Green', sid: 'S011'},
  {team: 'Team Green', sid: 'S012'},
  {team: 'Team Green', sid: 'S013'},
  {team: 'Team Yellow', sid: 'S014'},
  {team: 'Team Yellow', sid: 'S015'},
  {team: 'Team Yellow', sid: 'S016'},
  {team: 'Team Yellow', sid: 'S017'},
  {team: 'Team Yellow', sid: 'S018'},
  {team: 'Team Yellow', sid: 'S019'},
  {team: 'Team Cobalt', sid: 'S021'},
  {team: 'Team Cobalt', sid: 'S022'},
  {team: 'Team Cobalt', sid: 'S023'},
  {team: 'Team Cobalt', sid: 'S024'},
  {team: 'Team Cobalt', sid: 'S025'},
  {team: 'Team Cobalt', sid: 'S026'},
  {team: 'Team Amber', sid: 'S027'},
  {team: 'Team Amber', sid: 'S028'},
  {team: 'Team Amber', sid: 'S029'},
  {team: 'Team Amber', sid: 'S030'},
  {team: 'Team Amber', sid: 'S031'},
  {team: 'Team Amber', sid: 'S032'},
  {team: 'Team Teal', sid: 'S033'},
  {team: 'Team Teal', sid: 'S034'},
  {team: 'Team Teal', sid: 'S035'},
  {team: 'Team Teal', sid: 'S036'},
  {team: 'Team Teal', sid: 'S037'},
  {team: 'Team Teal', sid: 'S038'},
  {team: 'Team Coral', sid: 'S039'},
  {team: 'Team Coral', sid: 'S040'},
  {team: 'Team Coral', sid: 'S041'},
  {team: 'Team Coral', sid: 'S042'},
  {team: 'Team Coral', sid: 'S043'},
  {team: 'Team Coral', sid: 'S044'},
  {team: 'Team Silver', sid: 'S045'},
  {team: 'Team Silver', sid: 'S046'},
  {team: 'Team Silver', sid: 'S047'}
] AS m
MATCH (t:Team {teamName: m.team})
MATCH (s:Student {studentID: m.sid})
MERGE (t)-[:HAS_MEMBER]->(s)
MERGE (s)-[:ASSIGNED_TO]->(t);

// 8. Assign Roles for Team Members (OWL Rule 3 Parity)
// Rank 3 incompatible assignments: Budi (S002), Yogi (S018), Hana (S028), Vino (S042), Arya (S046)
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
  {sid: 'S019', role: 'QualityAssuranceField'},
  {sid: 'S021', role: 'FrontendField'},
  {sid: 'S022', role: 'BackendField'},
  {sid: 'S023', role: 'UIUXField'},
  {sid: 'S024', role: 'DatabaseField'},
  {sid: 'S025', role: 'ProjectManagementField'},
  {sid: 'S026', role: 'QualityAssuranceField'},
  {sid: 'S027', role: 'FrontendField'},
  {sid: 'S028', role: 'DatabaseField'},
  {sid: 'S029', role: 'BackendField'},
  {sid: 'S030', role: 'UIUXField'},
  {sid: 'S031', role: 'ProjectManagementField'},
  {sid: 'S032', role: 'QualityAssuranceField'},
  {sid: 'S033', role: 'FrontendField'},
  {sid: 'S034', role: 'BackendField'},
  {sid: 'S035', role: 'UIUXField'},
  {sid: 'S036', role: 'QualityAssuranceField'},
  {sid: 'S037', role: 'DatabaseField'},
  {sid: 'S038', role: 'ProjectManagementField'},
  {sid: 'S039', role: 'FrontendField'},
  {sid: 'S040', role: 'ProjectManagementField'},
  {sid: 'S041', role: 'UIUXField'},
  {sid: 'S042', role: 'BackendField'},
  {sid: 'S043', role: 'DatabaseField'},
  {sid: 'S044', role: 'QualityAssuranceField'},
  {sid: 'S045', role: 'BackendField'},
  {sid: 'S046', role: 'FrontendField'},
  {sid: 'S047', role: 'UIUXField'}
] AS a
MATCH (s:Student {studentID: a.sid})
MATCH (r:Role {name: a.role})
MERGE (s)-[:HAS_ASSIGNED_ROLE]->(r);

// 9. Link Student Skills with Integer Proficiency Level (1-5 Scale)
UNWIND [
  {sid: 'S001', skill: 'React', level: 4},
  {sid: 'S001', skill: 'HTML_CSS', level: 4},
  {sid: 'S001', skill: 'NodeJS', level: 4},
  {sid: 'S001', skill: 'Python', level: 3},
  {sid: 'S002', skill: 'React', level: 4},
  {sid: 'S002', skill: 'HTML_CSS', level: 5},
  {sid: 'S002', skill: 'Figma', level: 3},
  {sid: 'S002', skill: 'NodeJS', level: 1},
  {sid: 'S003', skill: 'Figma', level: 5},
  {sid: 'S003', skill: 'HTML_CSS', level: 4},
  {sid: 'S004', skill: 'React', level: 4},
  {sid: 'S004', skill: 'HTML_CSS', level: 4},
  {sid: 'S004', skill: 'NodeJS', level: 3},
  {sid: 'S005', skill: 'NodeJS', level: 5},
  {sid: 'S005', skill: 'Python', level: 4},
  {sid: 'S005', skill: 'PostgreSQL', level: 3},
  {sid: 'S006', skill: 'Figma', level: 4},
  {sid: 'S006', skill: 'HTML_CSS', level: 3},
  {sid: 'S007', skill: 'NodeJS', level: 5},
  {sid: 'S007', skill: 'Python', level: 4},
  {sid: 'S007', skill: 'SQL', level: 3},
  {sid: 'S008', skill: 'React', level: 5},
  {sid: 'S008', skill: 'HTML_CSS', level: 4},
  {sid: 'S008', skill: 'Figma', level: 3},
  {sid: 'S009', skill: 'NodeJS', level: 4},
  {sid: 'S009', skill: 'Python', level: 5},
  {sid: 'S009', skill: 'PostgreSQL', level: 4},
  {sid: 'S010', skill: 'Figma', level: 5},
  {sid: 'S010', skill: 'HTML_CSS', level: 4},
  {sid: 'S011', skill: 'SQL', level: 5},
  {sid: 'S011', skill: 'PostgreSQL', level: 5},
  {sid: 'S011', skill: 'Python', level: 3},
  {sid: 'S012', skill: 'Jira', level: 5},
  {sid: 'S012', skill: 'Cypress', level: 3},
  {sid: 'S013', skill: 'Selenium', level: 4},
  {sid: 'S013', skill: 'Cypress', level: 5},
  {sid: 'S013', skill: 'Jira', level: 3},
  {sid: 'S014', skill: 'React', level: 4},
  {sid: 'S014', skill: 'HTML_CSS', level: 4},
  {sid: 'S014', skill: 'NodeJS', level: 3},
  {sid: 'S015', skill: 'NodeJS', level: 4},
  {sid: 'S015', skill: 'Python', level: 4},
  {sid: 'S015', skill: 'Figma', level: 3},
  {sid: 'S016', skill: 'SQL', level: 5},
  {sid: 'S016', skill: 'PostgreSQL', level: 4},
  {sid: 'S016', skill: 'Python', level: 3},
  {sid: 'S017', skill: 'SQL', level: 3},
  {sid: 'S017', skill: 'PostgreSQL', level: 3},
  {sid: 'S017', skill: 'Figma', level: 4},
  {sid: 'S018', skill: 'Selenium', level: 3},
  {sid: 'S018', skill: 'React', level: 3},
  {sid: 'S018', skill: 'Jira', level: 2},
  {sid: 'S019', skill: 'Selenium', level: 4},
  {sid: 'S019', skill: 'Cypress', level: 4},
  {sid: 'S019', skill: 'Figma', level: 4},
  {sid: 'S020', skill: 'Jira', level: 5},
  {sid: 'S020', skill: 'Selenium', level: 3},
  {sid: 'S020', skill: 'Cypress', level: 3},
  {sid: 'S021', skill: 'React', level: 5},
  {sid: 'S021', skill: 'HTML_CSS', level: 4},
  {sid: 'S021', skill: 'Figma', level: 3},
  {sid: 'S022', skill: 'NodeJS', level: 5},
  {sid: 'S022', skill: 'Python', level: 4},
  {sid: 'S022', skill: 'SQL', level: 4},
  {sid: 'S023', skill: 'Figma', level: 5},
  {sid: 'S023', skill: 'HTML_CSS', level: 3},
  {sid: 'S023', skill: 'Jira', level: 3},
  {sid: 'S024', skill: 'SQL', level: 5},
  {sid: 'S024', skill: 'PostgreSQL', level: 5},
  {sid: 'S024', skill: 'NodeJS', level: 3},
  {sid: 'S025', skill: 'Jira', level: 5},
  {sid: 'S025', skill: 'Figma', level: 3},
  {sid: 'S026', skill: 'Selenium', level: 5},
  {sid: 'S026', skill: 'Cypress', level: 4},
  {sid: 'S026', skill: 'Python', level: 3},
  {sid: 'S027', skill: 'React', level: 4},
  {sid: 'S027', skill: 'HTML_CSS', level: 4},
  {sid: 'S027', skill: 'SQL', level: 4},
  {sid: 'S027', skill: 'PostgreSQL', level: 3},
  {sid: 'S028', skill: 'React', level: 5},
  {sid: 'S028', skill: 'HTML_CSS', level: 5},
  {sid: 'S028', skill: 'Figma', level: 4},
  {sid: 'S028', skill: 'SQL', level: 1},
  {sid: 'S029', skill: 'NodeJS', level: 4},
  {sid: 'S029', skill: 'Python', level: 5},
  {sid: 'S029', skill: 'SQL', level: 3},
  {sid: 'S030', skill: 'Figma', level: 4},
  {sid: 'S030', skill: 'HTML_CSS', level: 4},
  {sid: 'S031', skill: 'Jira', level: 4},
  {sid: 'S031', skill: 'NodeJS', level: 3},
  {sid: 'S032', skill: 'Selenium', level: 4},
  {sid: 'S032', skill: 'Cypress', level: 4},
  {sid: 'S032', skill: 'Jira', level: 3},
  {sid: 'S033', skill: 'React', level: 4},
  {sid: 'S033', skill: 'HTML_CSS', level: 5},
  {sid: 'S033', skill: 'Figma', level: 3},
  {sid: 'S034', skill: 'NodeJS', level: 5},
  {sid: 'S034', skill: 'Python', level: 5},
  {sid: 'S034', skill: 'PostgreSQL', level: 4},
  {sid: 'S034', skill: 'Selenium', level: 1},
  {sid: 'S035', skill: 'Figma', level: 5},
  {sid: 'S035', skill: 'HTML_CSS', level: 3},
  {sid: 'S036', skill: 'Python', level: 4},
  {sid: 'S036', skill: 'Selenium', level: 4},
  {sid: 'S036', skill: 'Cypress', level: 3},
  {sid: 'S037', skill: 'SQL', level: 5},
  {sid: 'S037', skill: 'PostgreSQL', level: 4},
  {sid: 'S037', skill: 'Python', level: 3},
  {sid: 'S038', skill: 'Jira', level: 4},
  {sid: 'S038', skill: 'Cypress', level: 2},
  {sid: 'S039', skill: 'React', level: 4},
  {sid: 'S039', skill: 'HTML_CSS', level: 4},
  {sid: 'S039', skill: 'Figma', level: 3},
  {sid: 'S040', skill: 'Jira', level: 4},
  {sid: 'S040', skill: 'NodeJS', level: 4},
  {sid: 'S040', skill: 'Python', level: 3},
  {sid: 'S041', skill: 'Figma', level: 5},
  {sid: 'S041', skill: 'HTML_CSS', level: 4},
  {sid: 'S042', skill: 'Jira', level: 5},
  {sid: 'S042', skill: 'Cypress', level: 3},
  {sid: 'S042', skill: 'NodeJS', level: 1},
  {sid: 'S043', skill: 'SQL', level: 4},
  {sid: 'S043', skill: 'PostgreSQL', level: 5},
  {sid: 'S043', skill: 'Python', level: 3},
  {sid: 'S044', skill: 'Selenium', level: 4},
  {sid: 'S044', skill: 'Cypress', level: 5},
  {sid: 'S044', skill: 'React', level: 3},
  {sid: 'S045', skill: 'NodeJS', level: 4},
  {sid: 'S045', skill: 'Python', level: 4},
  {sid: 'S045', skill: 'React', level: 4},
  {sid: 'S046', skill: 'NodeJS', level: 5},
  {sid: 'S046', skill: 'Python', level: 5},
  {sid: 'S046', skill: 'React', level: 1},
  {sid: 'S047', skill: 'Figma', level: 5},
  {sid: 'S047', skill: 'HTML_CSS', level: 4},
  {sid: 'S048', skill: 'SQL', level: 5},
  {sid: 'S048', skill: 'PostgreSQL', level: 5},
  {sid: 'S048', skill: 'Python', level: 3},
  {sid: 'S049', skill: 'Selenium', level: 5},
  {sid: 'S049', skill: 'Cypress', level: 4},
  {sid: 'S049', skill: 'Figma', level: 3},
  {sid: 'S050', skill: 'React', level: 5},
  {sid: 'S050', skill: 'HTML_CSS', level: 5},
  {sid: 'S050', skill: 'Figma', level: 3}
] AS skRow
MATCH (s:Student {studentID: skRow.sid})
MATCH (sk:Skill {name: skRow.skill})
MERGE (s)-[hs:HAS_SKILL]->(sk)
SET hs.proficiencyLevel = skRow.level;

// 10. Link Student Experiences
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
  {sid: 'S020', exp: 'Campus_Org_PM'},
  {sid: 'S021', exp: 'Web_Internship'},
  {sid: 'S022', exp: 'Web_Internship'},
  {sid: 'S023', exp: 'Freelance_UIUX'},
  {sid: 'S024', exp: 'Web_Internship'},
  {sid: 'S025', exp: 'Campus_Org_PM'},
  {sid: 'S026', exp: 'QA_Bootcamp'},
  {sid: 'S027', exp: 'Web_Internship'},
  {sid: 'S028', exp: 'Freelance_UIUX'},
  {sid: 'S029', exp: 'Web_Internship'},
  {sid: 'S030', exp: 'Freelance_UIUX'},
  {sid: 'S031', exp: 'Campus_Org_PM'},
  {sid: 'S032', exp: 'QA_Bootcamp'},
  {sid: 'S033', exp: 'Web_Internship'},
  {sid: 'S034', exp: 'Web_Internship'},
  {sid: 'S035', exp: 'Freelance_UIUX'},
  {sid: 'S036', exp: 'QA_Bootcamp'},
  {sid: 'S037', exp: 'Web_Internship'},
  {sid: 'S038', exp: 'Campus_Org_PM'},
  {sid: 'S039', exp: 'Web_Internship'},
  {sid: 'S040', exp: 'Campus_Org_PM'},
  {sid: 'S041', exp: 'Freelance_UIUX'},
  {sid: 'S042', exp: 'Campus_Org_PM'},
  {sid: 'S043', exp: 'Web_Internship'},
  {sid: 'S044', exp: 'QA_Bootcamp'},
  {sid: 'S045', exp: 'Web_Internship'},
  {sid: 'S046', exp: 'Web_Internship'},
  {sid: 'S047', exp: 'Freelance_UIUX'},
  {sid: 'S048', exp: 'Web_Internship'},
  {sid: 'S049', exp: 'QA_Bootcamp'},
  {sid: 'S050', exp: 'Web_Internship'}
] AS expRow
MATCH (s:Student {studentID: expRow.sid})
MATCH (e:Experience {name: expRow.exp})
MERGE (s)-[:HAS_EXPERIENCE]->(e);
