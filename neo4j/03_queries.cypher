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
