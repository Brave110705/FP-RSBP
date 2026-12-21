// ============================================================================
// Neo4j Schema & Constraints
// Student Team Compatibility Assessment and Role Recommendation System
// ============================================================================

CREATE CONSTRAINT student_id_unique IF NOT EXISTS
FOR (s:Student) REQUIRE s.studentID IS UNIQUE;

CREATE CONSTRAINT role_name_unique IF NOT EXISTS
FOR (r:Role) REQUIRE r.name IS UNIQUE;

CREATE CONSTRAINT team_name_unique IF NOT EXISTS
FOR (t:Team) REQUIRE t.teamName IS UNIQUE;

CREATE CONSTRAINT project_name_unique IF NOT EXISTS
FOR (p:Project) REQUIRE p.projectName IS UNIQUE;

CREATE CONSTRAINT skill_name_unique IF NOT EXISTS
FOR (sk:Skill) REQUIRE sk.name IS UNIQUE;

CREATE CONSTRAINT experience_name_unique IF NOT EXISTS
FOR (exp:Experience) REQUIRE exp.name IS UNIQUE;

CREATE CONSTRAINT preference_id_unique IF NOT EXISTS
FOR (pref:InterestPreference) REQUIRE pref.prefID IS UNIQUE;

CREATE INDEX preference_rank_idx IF NOT EXISTS
FOR (pref:InterestPreference) ON (pref.hasRank);

CREATE INDEX student_name_idx IF NOT EXISTS
FOR (s:Student) ON (s.studentName);
