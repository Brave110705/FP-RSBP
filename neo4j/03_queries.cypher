// ============================================================================
// Neo4j Graph Queries: Diagnostics, Compatibility, Tie-Breaker & Scoring
// Compatible with Neo4j 5 (Cypher 5)
// ============================================================================

// 1. Visualize the full knowledge graph (including any isolated nodes)
MATCH (n)
OPTIONAL MATCH (n)-[r]->(m)
RETURN n, r, m;

// 2. Detect Teams with Interest Clash (TeamWithInterestClash)
// Finds teams where multiple members share the same Rank 1 role beyond requiredCapacity
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS capacity, collect(DISTINCT s.studentName) AS competingStudents
WHERE size(competingStudents) > capacity
RETURN t.teamName AS team,
       r.name AS clashingRole,
       capacity AS requiredCapacity,
       size(competingStudents) AS interestedCount,
       competingStudents,
       'TeamWithInterestClash' AS classification
ORDER BY team, clashingRole;

// 3. Detect Teams with Missing Roles (TeamWithMissingRole)
// Finds required project roles with 0 members having it as their primary interest
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, count(DISTINCT s) AS primaryCount
WHERE primaryCount = 0
RETURN t.teamName AS team,
       r.name AS missingRole,
       'TeamWithMissingRole' AS classification
ORDER BY team, missingRole;

// 4. Full Team Compatibility Summary (DiverseTeam / BalancedTeam vs Clash / Missing / Underfilled)
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS cap, count(DISTINCT s) AS cnt
WITH t,
     collect({role: r.name, count: cnt, capacity: cap}) AS roleDistribution,
     any(x IN collect(cnt > cap) WHERE x = true) AS hasClash,
     any(x IN collect(cnt = 0) WHERE x = true) AS hasMissing,
     any(x IN collect(cnt < cap) WHERE x = true) AS hasUnderfilled
RETURN t.teamName AS team,
       roleDistribution,
       [cls IN [
         CASE WHEN NOT hasMissing THEN 'DiverseTeam' ELSE NULL END,
         CASE WHEN NOT hasClash AND NOT hasUnderfilled THEN 'BalancedTeam' ELSE NULL END,
         CASE WHEN hasClash THEN 'TeamWithInterestClash' ELSE NULL END,
         CASE WHEN hasMissing THEN 'TeamWithMissingRole' ELSE NULL END,
         CASE WHEN NOT hasMissing AND hasUnderfilled THEN 'TeamWithUnderfilledRole' ELSE NULL END
       ] WHERE cls IS NOT NULL] AS classifications
ORDER BY team;

// 5. Recommend Alternative Roles for Students in Clashing Teams
// Distinguishes Rank 2 (AlternativeRole) vs Rank >= 3 (HighlyIncompatibleAssignment)
// and highlights whether the alternative fills a missing role in the team
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS cap, collect(DISTINCT s) AS competing
WHERE size(competing) > cap
UNWIND competing AS student
MATCH (student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(alt:Role)
WHERE pref.hasRank >= 2
WITH t, student, r, alt, pref,
     NOT EXISTS { (t)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(alt) } AS fillsMissingRole
RETURN t.teamName AS team,
       student.studentName AS student,
       r.name AS primaryRole,
       alt.name AS alternativeRole,
       pref.hasRank AS preferenceRank,
       CASE
         WHEN pref.hasRank = 2 THEN 'AlternativeRole'
         ELSE 'HighlyIncompatibleAssignment'
       END AS compatibilityStatus,
       fillsMissingRole
ORDER BY team, fillsMissingRole DESC, preferenceRank ASC, student ASC;

// 6. Mixed-State Team Completion: Match Unassigned Students to Teams Missing Roles
// Finds teams under capacity for a required role and suggests unassigned students (Rank 1 or Rank 2)
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(missingRole:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t, missingRole, req.requiredCapacity AS cap, count(DISTINCT m) AS currentCount
WHERE currentCount < cap
MATCH (unassigned:Student)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
WHERE NOT EXISTS { (unassigned)-[:ASSIGNED_TO]->(:Team) }
  AND pref.hasRank <= 2
RETURN t.teamName AS targetTeam,
       missingRole.name AS missingRole,
       unassigned.studentID AS studentID,
       unassigned.studentName AS suggestedStudent,
       pref.hasRank AS preferenceRank,
       CASE WHEN pref.hasRank = 1 THEN 'Primary Match' ELSE 'Alternative Match' END AS matchType
ORDER BY targetTeam, preferenceRank, suggestedStudent;

// 7. Pre-Formed Teams: Suggest Cross-Team Swaps with Partner-Team Balance Check
// Evaluates partner team t2's role capacities to distinguish safe vs destructive swaps
MATCH (t1:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req1:REQUIRES_ROLE]->(clashRole:Role)
MATCH (t1)-[:HAS_MEMBER]->(s1:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, p, clashRole, req1.requiredCapacity AS clashCap, collect(DISTINCT s1) AS clashingMembers
WHERE size(clashingMembers) > clashCap
MATCH (p)-[reqMiss:REQUIRES_ROLE]->(missingRole:Role)
WHERE NOT EXISTS { (t1)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole) }
MATCH (t2:Team)-[:BELONGS_TO_PROJECT]->(p)
WHERE t2 <> t1
MATCH (t2)-[:HAS_MEMBER]->(s2:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
OPTIONAL MATCH (t2)-[:HAS_MEMBER]->(t2m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)
WITH t1, t2, clashRole, clashCap, missingRole, reqMiss.requiredCapacity AS missingCap,
     clashingMembers, s2, count(DISTINCT t2m) AS t2MissingRoleCount
OPTIONAL MATCH (t2)-[:HAS_MEMBER]->(t2c:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t1, t2, clashRole, clashCap, missingRole, missingCap,
     clashingMembers, s2, t2MissingRoleCount, count(DISTINCT t2c) AS t2ClashRoleCount
UNWIND clashingMembers AS s1
RETURN t1.teamName AS clashingTeam,
       s1.studentName AS moveOutStudent,
       clashRole.name AS moveOutPrimaryRole,
       t2.teamName AS partnerTeam,
       s2.studentName AS moveInStudent,
       missingRole.name AS fillsMissingRole,
       t2MissingRoleCount,
       t2ClashRoleCount,
       CASE
         WHEN t2MissingRoleCount > missingCap AND t2ClashRoleCount < clashCap
           THEN 'Safe / Mutually Beneficial'
         ELSE 'Unsafe (Breaks Partner Team Balance)'
       END AS swapSafety
ORDER BY swapSafety ASC, clashingTeam, moveOutStudent;

// 8. Unformed Teams: Group Unassigned Students by Primary Interest vs Project Capacity
// Helps plan/form new balanced teams from unassigned students across all projects
MATCH (p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WHERE NOT EXISTS { (s)-[:ASSIGNED_TO]->(:Team) }
RETURN p.projectName AS project,
       r.name AS role,
       req.requiredCapacity AS requiredPerTeam,
       count(DISTINCT s) AS unassignedCandidates,
       collect(DISTINCT s.studentName) AS candidateStudents
ORDER BY project, role;

// 9. Non-Destructive What-If Simulation: Replace Clashing Member with Unassigned Candidate
// Pure read-only query (no database writes): simulates replacing Budi (S002) with Gita (S007) in Team Red
WITH 'Team Red' AS targetTeamName,
     'S002' AS removeStudentID,
     'S007' AS addStudentID
MATCH (t:Team {teamName: targetTeamName})-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(cur:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, req.requiredCapacity AS cap,
     collect(DISTINCT cur.studentID) AS beforeMembers,
     removeStudentID, addStudentID
OPTIONAL MATCH (incoming:Student {studentID: addStudentID})-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, r, cap, beforeMembers,
     [m IN beforeMembers WHERE m <> removeStudentID] +
       CASE
         WHEN incoming IS NOT NULL AND NOT incoming.studentID IN beforeMembers
           THEN [incoming.studentID]
         ELSE []
       END AS afterMembers
WITH t,
     collect({role: r.name, count: size(beforeMembers), capacity: cap}) AS beforeRoleDistribution,
     any(x IN collect(size(beforeMembers) > cap) WHERE x = true) AS beforeClash,
     any(x IN collect(size(beforeMembers) = 0) WHERE x = true) AS beforeMissing,
     any(x IN collect(size(beforeMembers) < cap) WHERE x = true) AS beforeUnderfilled,
     collect({role: r.name, count: size(afterMembers), capacity: cap}) AS afterRoleDistribution,
     any(x IN collect(size(afterMembers) > cap) WHERE x = true) AS afterClash,
     any(x IN collect(size(afterMembers) = 0) WHERE x = true) AS afterMissing,
     any(x IN collect(size(afterMembers) < cap) WHERE x = true) AS afterUnderfilled
RETURN t.teamName AS simulatedTeam,
       'Replace S002 (Budi) with S007 (Gita)' AS scenario,
       beforeRoleDistribution,
       [cls IN [
         CASE WHEN NOT beforeMissing THEN 'DiverseTeam' ELSE NULL END,
         CASE WHEN NOT beforeClash AND NOT beforeUnderfilled THEN 'BalancedTeam' ELSE NULL END,
         CASE WHEN beforeClash THEN 'TeamWithInterestClash' ELSE NULL END,
         CASE WHEN beforeMissing THEN 'TeamWithMissingRole' ELSE NULL END,
         CASE WHEN NOT beforeMissing AND beforeUnderfilled THEN 'TeamWithUnderfilledRole' ELSE NULL END
       ] WHERE cls IS NOT NULL] AS beforeClassifications,
       afterRoleDistribution,
       [cls IN [
         CASE WHEN NOT afterMissing THEN 'DiverseTeam' ELSE NULL END,
         CASE WHEN NOT afterClash AND NOT afterUnderfilled THEN 'BalancedTeam' ELSE NULL END,
         CASE WHEN afterClash THEN 'TeamWithInterestClash' ELSE NULL END,
         CASE WHEN afterMissing THEN 'TeamWithMissingRole' ELSE NULL END,
         CASE WHEN NOT afterMissing AND afterUnderfilled THEN 'TeamWithUnderfilledRole' ELSE NULL END
       ] WHERE cls IS NOT NULL] AS afterClassifications;

// 10. Detect Highly Incompatible Role Assignments (HighlyIncompatibleAssignment - OWL Rule 3 Parity)
// Finds team members assigned to a role they ranked >= 3
MATCH (t:Team)-[:HAS_MEMBER]->(s:Student)-[:HAS_ASSIGNED_ROLE]->(r:Role)
MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r)
WHERE pref.hasRank >= 3
RETURN t.teamName AS team,
       s.studentID AS studentID,
       s.studentName AS student,
       r.name AS assignedRole,
       pref.hasRank AS preferenceRank,
       'HighlyIncompatibleAssignment' AS classification
ORDER BY team, preferenceRank DESC, student;

// 11. Skill-Based Clash Tie-Breaker
// Compares competing members in a clashing role by proficiency in the clashing role
// versus their preference rank & skill proficiency for the team's missing roles
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(clashRole:Role)
MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)
WITH t, p, clashRole, req.requiredCapacity AS cap, collect(DISTINCT s) AS competing
WHERE size(competing) > cap
UNWIND competing AS student
OPTIONAL MATCH (student)-[hsClash:HAS_SKILL]->(skClash:Skill)-[:SUPPORTS_ROLE]->(clashRole)
WITH t, p, clashRole, student,
     collect(DISTINCT CASE WHEN skClash IS NOT NULL THEN skClash.name + ':' + toString(hsClash.proficiencyLevel) ELSE NULL END) AS clashSkillDetails,
     coalesce(avg(hsClash.proficiencyLevel), 0.0) AS clashRoleAvgProficiency
MATCH (p)-[:REQUIRES_ROLE]->(missingRole:Role)
WHERE NOT EXISTS { (t)-[:HAS_MEMBER]->(:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole) }
OPTIONAL MATCH (student)-[:HAS_PREFERENCE]->(prefMissing:InterestPreference)-[:PREFERS_FIELD]->(missingRole)
OPTIONAL MATCH (student)-[hsMiss:HAS_SKILL]->(skMiss:Skill)-[:SUPPORTS_ROLE]->(missingRole)
WITH t, clashRole, student, clashSkillDetails, clashRoleAvgProficiency,
     missingRole, prefMissing.hasRank AS missingRolePrefRank,
     collect(DISTINCT CASE WHEN skMiss IS NOT NULL THEN skMiss.name + ':' + toString(hsMiss.proficiencyLevel) ELSE NULL END) AS missingRoleSkillDetails,
     coalesce(avg(hsMiss.proficiencyLevel), 0.0) AS missingRoleAvgProficiency
OPTIONAL MATCH (student)-[:HAS_EXPERIENCE]->(exp:Experience)
WITH t, clashRole, student, clashSkillDetails, clashRoleAvgProficiency,
     missingRole, missingRolePrefRank, missingRoleSkillDetails, missingRoleAvgProficiency,
     collect(DISTINCT exp.label) AS experiences
RETURN t.teamName AS team,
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
         clashRoleSkillAvg ASC;

// 12. Team Compatibility Score (0-100) & Explainable Reasoning Trace
// Formula (start = 100, clamped at minimum 0):
//   -20 per clashing role (count > capacity)
//   -25 per missing required role (count = 0)
//   -15 per underfilled role (0 < count < capacity)
//   -15 per student with Rank >= 3 incompatible assignment
MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)
WITH t, p, r, req.requiredCapacity AS cap, count(DISTINCT s) AS cnt
WITH t, p,
     collect({role: r.name, count: cnt, capacity: cap}) AS roleDistribution,
     [x IN collect(CASE WHEN cnt > cap THEN r.name ELSE NULL END) WHERE x IS NOT NULL] AS clashingRoles,
     [x IN collect(CASE WHEN cnt = 0 THEN r.name ELSE NULL END) WHERE x IS NOT NULL] AS missingRoles,
     [x IN collect(CASE WHEN cnt > 0 AND cnt < cap THEN r.name ELSE NULL END) WHERE x IS NOT NULL] AS underfilledRoles
OPTIONAL MATCH (t)-[:HAS_MEMBER]->(inc:Student)-[:HAS_ASSIGNED_ROLE]->(ar:Role)
OPTIONAL MATCH (inc)-[:HAS_PREFERENCE]->(incPref:InterestPreference)-[:PREFERS_FIELD]->(ar)
WITH t, p, roleDistribution, clashingRoles, missingRoles, underfilledRoles,
     [x IN collect(DISTINCT CASE WHEN inc IS NOT NULL AND incPref.hasRank >= 3 THEN inc.studentName + '->' + ar.name + '(Rank ' + toString(incPref.hasRank) + ')' ELSE NULL END) WHERE x IS NOT NULL] AS incompatibleAssignments
WITH t, p, roleDistribution, clashingRoles, missingRoles, underfilledRoles, incompatibleAssignments,
     size(clashingRoles) * 20 AS clashPenalty,
     size(missingRoles) * 25 AS missingPenalty,
     size(underfilledRoles) * 15 AS underfilledPenalty,
     size(incompatibleAssignments) * 15 AS incompatiblePenalty
WITH t, p, roleDistribution, clashingRoles, missingRoles, underfilledRoles, incompatibleAssignments,
     clashPenalty, missingPenalty, underfilledPenalty, incompatiblePenalty,
     100 - clashPenalty - missingPenalty - underfilledPenalty - incompatiblePenalty AS rawScore
WITH t, p, roleDistribution, clashingRoles, missingRoles, underfilledRoles, incompatibleAssignments,
     clashPenalty, missingPenalty, underfilledPenalty, incompatiblePenalty,
     CASE WHEN rawScore < 0 THEN 0 ELSE rawScore END AS compatibilityScore,
     [cls IN [
       CASE WHEN size(missingRoles) = 0 THEN 'DiverseTeam' ELSE NULL END,
       CASE WHEN size(clashingRoles) = 0 AND size(missingRoles) = 0 AND size(underfilledRoles) = 0 THEN 'BalancedTeam' ELSE NULL END,
       CASE WHEN size(clashingRoles) > 0 THEN 'TeamWithInterestClash' ELSE NULL END,
       CASE WHEN size(missingRoles) > 0 THEN 'TeamWithMissingRole' ELSE NULL END,
       CASE WHEN size(underfilledRoles) > 0 THEN 'TeamWithUnderfilledRole' ELSE NULL END
     ] WHERE cls IS NOT NULL] AS classifications
WITH t, p, roleDistribution, compatibilityScore, classifications,
     [part IN [
       CASE WHEN size(clashingRoles) > 0
         THEN 'Interest clash on [' + reduce(acc = '', x IN clashingRoles | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(clashPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(missingRoles) > 0
         THEN 'Missing required role [' + reduce(acc = '', x IN missingRoles | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(missingPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(underfilledRoles) > 0
         THEN 'Underfilled role [' + reduce(acc = '', x IN underfilledRoles | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(underfilledPenalty) + ')'
         ELSE NULL END,
       CASE WHEN size(incompatibleAssignments) > 0
         THEN 'Incompatible assignment [' + reduce(acc = '', x IN incompatibleAssignments | CASE WHEN acc = '' THEN x ELSE acc + ', ' + x END) + '] (-' + toString(incompatiblePenalty) + ')'
         ELSE NULL END
     ] WHERE part IS NOT NULL] AS penaltyReasons
RETURN t.teamName AS team,
       p.projectName AS project,
       compatibilityScore,
       classifications,
       roleDistribution,
       CASE
         WHEN size(penaltyReasons) = 0
           THEN t.teamName + ' scored 100/100 (DiverseTeam, BalancedTeam): all required roles for ' + p.projectName + ' are covered with 0 interest clashes and 0 incompatible assignments.'
         ELSE t.teamName + ' scored ' + toString(compatibilityScore) + '/100 (' +
              reduce(acc = '', c IN classifications | CASE WHEN acc = '' THEN c ELSE acc + ', ' + c END) +
              '): ' +
              reduce(acc = '', r IN penaltyReasons | CASE WHEN acc = '' THEN r ELSE acc + ' | ' + r END) + '.'
       END AS reasoningTrace
ORDER BY compatibilityScore DESC, team ASC;
