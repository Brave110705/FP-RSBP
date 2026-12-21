// ============================================================================
// Neo4j Graph Queries: Diagnostics, Compatibility & Recommendations
// ============================================================================

// 1. Visualize the full knowledge graph (Teams, Students, Preferences, Roles, Project)
MATCH (n)-[r]->(m)
RETURN n, r, m;

// 2. Detect Teams with Interest Clash (TeamWithInterestClash)
// Finds teams where multiple members share the same Rank 1 role beyond requiredCapacity
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS capacity, collect(s.studentName) AS competingStudents
WHERE size(competingStudents) > capacity
RETURN t.teamName AS team,
       r.name AS clashingRole,
       capacity AS requiredCapacity,
       size(competingStudents) AS interestedCount,
       competingStudents,
       'TeamWithInterestClash' AS classification;

// 3. Detect Teams with Missing Roles (TeamWithMissingRole)
// Finds required project roles with 0 members having it as their primary interest
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, count(s) AS primaryCount
WHERE primaryCount = 0
RETURN t.teamName AS team,
       r.name AS missingRole,
       'TeamWithMissingRole' AS classification;

// 4. Full Team Compatibility Summary (DiverseTeam / BalancedTeam vs Clash / Missing)
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS cap, count(s) AS cnt
WITH t,
     collect({role: r.name, count: cnt, capacity: cap}) AS roleDistribution,
     any(x IN collect(cnt > cap) WHERE x = true) AS hasClash,
     any(x IN collect(cnt = 0) WHERE x = true) AS hasMissing
RETURN t.teamName AS team,
       roleDistribution,
       CASE
         WHEN NOT hasClash AND NOT hasMissing THEN ['DiverseTeam', 'BalancedTeam']
         ELSE
           [cls IN [
             CASE WHEN hasClash THEN 'TeamWithInterestClash' ELSE NULL END,
             CASE WHEN hasMissing THEN 'TeamWithMissingRole' ELSE NULL END
           ] WHERE cls IS NOT NULL]
       END AS classifications;

// 5. Recommend Alternative Roles for Students in Clashing Teams
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS cap, collect(s) AS competing
WHERE size(competing) > cap
UNWIND competing AS student
MATCH (student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(alt:Role)
WHERE pref.hasRank >= 2
RETURN t.teamName AS team,
       student.studentName AS student,
       r.name AS primaryRole,
       alt.name AS alternativeRole,
       pref.hasRank AS preferenceRank
ORDER BY student.studentName, pref.hasRank;

// 6. Mixed-State Team Completion: Match Unassigned Students to Teams Missing Roles
// Finds teams missing a required role and suggests unassigned students who prefer that role
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(missingRole:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t, missingRole, req.requiredCapacity AS cap, count(m) AS currentCount
WHERE currentCount < cap
MATCH (unassigned:Student)-[hp:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
WHERE NOT (unassigned)-[:ASSIGNED_TO]->(:Team)
  AND pref.hasRank <= 2
RETURN t.teamName AS targetTeam,
       missingRole.name AS missingRole,
       unassigned.studentName AS suggestedStudent,
       pref.hasRank AS preferenceRank,
       CASE WHEN pref.hasRank = 1 THEN 'Primary Match' ELSE 'Alternative Match' END AS matchType
ORDER BY t.teamName, pref.hasRank, unassigned.studentName;

// 7. Pre-Formed Teams: Suggest Cross-Team Swaps to Resolve Interest Clashes
// Finds clashing members in Team A who can swap with a member in Team B holding A's missing role
MATCH (t1:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req1:REQUIRES_ROLE]->(clashRole:Role)
MATCH (t1)-[:HAS_MEMBER]->(s1:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, p, clashRole, req1.requiredCapacity AS cap1, collect(s1) AS clashingMembers
WHERE size(clashingMembers) > cap1
MATCH (t1)-[:BELONGS_TO_PROJECT]->(p)-[:REQUIRES_ROLE]->(missingRole:Role)
WHERE NOT (t1)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
MATCH (t2:Team)-[:BELONGS_TO_PROJECT]->(p)
WHERE t2 <> t1
MATCH (t2)-[:HAS_MEMBER]->(s2:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
UNWIND clashingMembers AS s1
RETURN t1.teamName AS clashingTeam,
       s1.studentName AS moveOutStudent,
       clashRole.name AS moveOutPrimaryRole,
       t2.teamName AS partnerTeam,
       s2.studentName AS moveInStudent,
       missingRole.name AS fillsMissingRole;

// 8. Unformed Teams: Group Unassigned Students by Primary Interest vs Project Capacity
// Helps plan/form new balanced teams from unassigned students
MATCH (p:Project {projectName: 'KBSE Final Project'})-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WHERE NOT (s)-[:ASSIGNED_TO]->(:Team)
RETURN r.name AS role,
       req.requiredCapacity AS requiredPerTeam,
       count(s) AS unassignedCandidates,
       collect(s.studentName) AS candidateStudents
ORDER BY r.name;
