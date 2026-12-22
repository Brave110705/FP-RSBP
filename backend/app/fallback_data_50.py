"""
Built-in fallback snapshot and pure-Python reasoning/simulation engine.

Mirrors the exact 50 students (S001-S050), 4 projects, 9 teams, 6 roles,
10 skills (1-5 integer proficiency), 4 experiences, and Neo4j Queries 1-12
/ OWL SWRL Rules 1-4 so the dashboard works seamlessly even when Neo4j is offline.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Optional

ROLES: List[Dict[str, str]] = [
    {"name": "FrontendField", "label": "Frontend Developer"},
    {"name": "BackendField", "label": "Backend Developer"},
    {"name": "UIUXField", "label": "UI/UX Designer"},
    {"name": "DatabaseField", "label": "Database Administrator"},
    {"name": "ProjectManagementField", "label": "Project Manager"},
    {"name": "QualityAssuranceField", "label": "Quality Assurance"},
]

ROLE_LABELS: Dict[str, str] = {r["name"]: r["label"] for r in ROLES}

PROJECTS: List[Dict[str, Any]] = [
    {
        "projectName": "KBSE Final Project",
        "code": "Project_KBSE",
        "description": "Original 3-role ontology & compatibility benchmark scenario (Frontend, Backend, UI/UX).",
        "requiredRoles": [
            {"role": "FrontendField", "requiredCapacity": 1},
            {"role": "BackendField", "requiredCapacity": 1},
            {"role": "UIUXField", "requiredCapacity": 1},
        ],
    },
    {
        "projectName": "Campus App Platform",
        "code": "Project_CampusApp",
        "description": "Full 6-role campus super-app engineering scenario.",
        "requiredRoles": [
            {"role": "FrontendField", "requiredCapacity": 1},
            {"role": "BackendField", "requiredCapacity": 1},
            {"role": "UIUXField", "requiredCapacity": 1},
            {"role": "DatabaseField", "requiredCapacity": 1},
            {"role": "ProjectManagementField", "requiredCapacity": 1},
            {"role": "QualityAssuranceField", "requiredCapacity": 1},
        ],
    },
    {
        "projectName": "Smart Campus Transit",
        "code": "Project_SmartTransit",
        "description": "Real-time campus shuttle tracking and routing platform (6 roles).",
        "requiredRoles": [
            {"role": "FrontendField", "requiredCapacity": 1},
            {"role": "BackendField", "requiredCapacity": 1},
            {"role": "UIUXField", "requiredCapacity": 1},
            {"role": "DatabaseField", "requiredCapacity": 1},
            {"role": "ProjectManagementField", "requiredCapacity": 1},
            {"role": "QualityAssuranceField", "requiredCapacity": 1},
        ],
    },
    {
        "projectName": "Student Health Portal",
        "code": "Project_HealthPortal",
        "description": "Clinic appointment and student wellness records portal (6 roles).",
        "requiredRoles": [
            {"role": "FrontendField", "requiredCapacity": 1},
            {"role": "BackendField", "requiredCapacity": 1},
            {"role": "UIUXField", "requiredCapacity": 1},
            {"role": "DatabaseField", "requiredCapacity": 1},
            {"role": "ProjectManagementField", "requiredCapacity": 1},
            {"role": "QualityAssuranceField", "requiredCapacity": 1},
        ],
    },
]

SKILLS: List[Dict[str, Any]] = [
    {"name": "React", "label": "React", "supportsRole": "FrontendField", "owlBaseline": 4},
    {"name": "HTML_CSS", "label": "HTML & CSS", "supportsRole": "FrontendField", "owlBaseline": 4},
    {"name": "NodeJS", "label": "Node.js", "supportsRole": "BackendField", "owlBaseline": 4},
    {"name": "Python", "label": "Python", "supportsRole": "BackendField", "owlBaseline": 4},
    {"name": "Figma", "label": "Figma", "supportsRole": "UIUXField", "owlBaseline": 4},
    {"name": "SQL", "label": "SQL", "supportsRole": "DatabaseField", "owlBaseline": 4},
    {"name": "PostgreSQL", "label": "PostgreSQL", "supportsRole": "DatabaseField", "owlBaseline": 4},
    {"name": "Jira", "label": "Jira", "supportsRole": "ProjectManagementField", "owlBaseline": 3},
    {"name": "Selenium", "label": "Selenium", "supportsRole": "QualityAssuranceField", "owlBaseline": 4},
    {"name": "Cypress", "label": "Cypress", "supportsRole": "QualityAssuranceField", "owlBaseline": 3},
]

SKILL_MAP: Dict[str, Dict[str, Any]] = {s["name"]: s for s in SKILLS}

EXPERIENCES: Dict[str, str] = {
    "Web_Internship": "Web Development Internship",
    "Campus_Org_PM": "Campus Organization Project Manager",
    "QA_Bootcamp": "Quality Assurance Bootcamp",
    "Freelance_UIUX": "Freelance UI/UX Designer",
}

TEAMS: List[Dict[str, Any]] = [
    # Project_KBSE (3 teams: Red, Blue, Silver)
    {"teamName": "Team Red", "iri": "Team_Red", "projectName": "KBSE Final Project"},
    {"teamName": "Team Blue", "iri": "Team_Blue", "projectName": "KBSE Final Project"},
    {"teamName": "Team Silver", "iri": "Team_Silver", "projectName": "KBSE Final Project"},
    # Project_CampusApp (2 teams: Green, Yellow)
    {"teamName": "Team Green", "iri": "Team_Green", "projectName": "Campus App Platform"},
    {"teamName": "Team Yellow", "iri": "Team_Yellow", "projectName": "Campus App Platform"},
    # Project_SmartTransit (2 teams: Cobalt, Amber)
    {"teamName": "Team Cobalt", "iri": "Team_Cobalt", "projectName": "Smart Campus Transit"},
    {"teamName": "Team Amber", "iri": "Team_Amber", "projectName": "Smart Campus Transit"},
    # Project_HealthPortal (2 teams: Teal, Coral)
    {"teamName": "Team Teal", "iri": "Team_Teal", "projectName": "Student Health Portal"},
    {"teamName": "Team Coral", "iri": "Team_Coral", "projectName": "Student Health Portal"},
]

STUDENTS: List[Dict[str, Any]] = [
    # ==================== ORIGINAL S001-S020 (100% INTACT) ====================
    # --- Team Red (S001-S003) ---
    {
        "studentID": "S001", "studentName": "Andi", "teamName": "Team Red", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S002", "studentName": "Budi", "teamName": "Team Red", "assignedRole": "BackendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 5}, {"name": "Figma", "proficiencyLevel": 3}, {"name": "NodeJS", "proficiencyLevel": 1}],
        "experiences": [],
    },
    {
        "studentID": "S003", "studentName": "Citra", "teamName": "Team Red", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },
    # --- Team Blue (S004-S006) ---
    {
        "studentID": "S004", "studentName": "Deni", "teamName": "Team Blue", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "NodeJS", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S005", "studentName": "Eka", "teamName": "Team Blue", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 4}, {"name": "PostgreSQL", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S006", "studentName": "Fajar", "teamName": "Team Blue", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 3}],
        "experiences": ["Freelance_UIUX"],
    },
    # --- Unassigned Gita (S007) ---
    {
        "studentID": "S007", "studentName": "Gita", "teamName": None, "assignedRole": None,
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 4}, {"name": "SQL", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    # --- Team Green (S008-S013) ---
    {
        "studentID": "S008", "studentName": "Raka", "teamName": "Team Green", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S009", "studentName": "Nabila", "teamName": "Team Green", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "DatabaseField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 4}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S010", "studentName": "Bagas", "teamName": "Team Green", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S011", "studentName": "Tiara", "teamName": "Team Green", "assignedRole": "DatabaseField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S012", "studentName": "Dimas", "teamName": "Team Green", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "QualityAssuranceField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 5}, {"name": "Cypress", "proficiencyLevel": 3}],
        "experiences": ["Campus_Org_PM"],
    },
    {
        "studentID": "S013", "studentName": "Salsabila", "teamName": "Team Green", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "ProjectManagementField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 5}, {"name": "Jira", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },
    # --- Team Yellow (S014-S019) ---
    {
        "studentID": "S014", "studentName": "Iqbal", "teamName": "Team Yellow", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "NodeJS", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S015", "studentName": "Nadia", "teamName": "Team Yellow", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S016", "studentName": "Farhan", "teamName": "Team Yellow", "assignedRole": "DatabaseField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S017", "studentName": "Kezia", "teamName": "Team Yellow", "assignedRole": "UIUXField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 3}, {"name": "PostgreSQL", "proficiencyLevel": 3}, {"name": "Figma", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S018", "studentName": "Yogi", "teamName": "Team Yellow", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 3}, {"name": "React", "proficiencyLevel": 3}, {"name": "Jira", "proficiencyLevel": 2}],
        "experiences": ["QA_Bootcamp"],
    },
    {
        "studentID": "S019", "studentName": "Melati", "teamName": "Team Yellow", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 4}],
        "experiences": ["QA_Bootcamp", "Freelance_UIUX"],
    },
    # --- Unassigned Rafi (S020) ---
    {
        "studentID": "S020", "studentName": "Rafi", "teamName": None, "assignedRole": None,
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "QualityAssuranceField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 5}, {"name": "Selenium", "proficiencyLevel": 3}, {"name": "Cypress", "proficiencyLevel": 3}],
        "experiences": ["Campus_Org_PM"],
    },

    # ==================== EXPANDED S021-S050 (30 NEW STUDENTS) ====================
    # --- Team Cobalt (S021-S026, Smart Campus Transit — Balanced 6-role team, 100/100) ---
    {
        "studentID": "S021", "studentName": "Alya", "teamName": "Team Cobalt", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S022", "studentName": "Bintang", "teamName": "Team Cobalt", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "DatabaseField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 4}, {"name": "SQL", "proficiencyLevel": 4}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S023", "studentName": "Cahya", "teamName": "Team Cobalt", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "ProjectManagementField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 3}, {"name": "Jira", "proficiencyLevel": 3}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S024", "studentName": "Danang", "teamName": "Team Cobalt", "assignedRole": "DatabaseField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 5}, {"name": "NodeJS", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S025", "studentName": "Elvira", "teamName": "Team Cobalt", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 5}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Campus_Org_PM"],
    },
    {
        "studentID": "S026", "studentName": "Fadhil", "teamName": "Team Cobalt", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 5}, {"name": "Cypress", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },

    # --- Team Amber (S027-S032, Smart Campus Transit — Frontend clash [Galih, Hana], missing Database, Hana assigned Database Rank 3 -> Score 40) ---
    {
        "studentID": "S027", "studentName": "Galih", "teamName": "Team Amber", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "DatabaseField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "SQL", "proficiencyLevel": 4}, {"name": "PostgreSQL", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S028", "studentName": "Hana", "teamName": "Team Amber", "assignedRole": "DatabaseField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 5}, {"name": "Figma", "proficiencyLevel": 4}, {"name": "SQL", "proficiencyLevel": 1}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S029", "studentName": "Irfan", "teamName": "Team Amber", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "DatabaseField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 5}, {"name": "SQL", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S030", "studentName": "Jihan", "teamName": "Team Amber", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S031", "studentName": "Kevin", "teamName": "Team Amber", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 4}, {"name": "NodeJS", "proficiencyLevel": 3}],
        "experiences": ["Campus_Org_PM"],
    },
    {
        "studentID": "S032", "studentName": "Laras", "teamName": "Team Amber", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "ProjectManagementField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 4}, {"name": "Jira", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },

    # --- Team Teal (S033-S038, Student Health Portal — Backend clash [Naufal, Prama], missing QA, Prama assigned QA Rank 2 -> Score 55) ---
    {
        "studentID": "S033", "studentName": "Mahesa", "teamName": "Team Teal", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 5}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S034", "studentName": "Naufal", "teamName": "Team Teal", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "DatabaseField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 4}, {"name": "Selenium", "proficiencyLevel": 1}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S035", "studentName": "Olivia", "teamName": "Team Teal", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "ProjectManagementField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 3}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S036", "studentName": "Prama", "teamName": "Team Teal", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "QualityAssuranceField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "Python", "proficiencyLevel": 4}, {"name": "Selenium", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },
    {
        "studentID": "S037", "studentName": "Qonita", "teamName": "Team Teal", "assignedRole": "DatabaseField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S038", "studentName": "Reza", "teamName": "Team Teal", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "QualityAssuranceField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 2}],
        "experiences": ["Campus_Org_PM"],
    },

    # --- Team Coral (S039-S044, Student Health Portal — PM clash [Tegar, Vino], missing Backend, Vino assigned Backend Rank 3 -> Score 40) ---
    {
        "studentID": "S039", "studentName": "Syifa", "teamName": "Team Coral", "assignedRole": "FrontendField",
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 4}, {"name": "HTML_CSS", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S040", "studentName": "Tegar", "teamName": "Team Coral", "assignedRole": "ProjectManagementField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 4}, {"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Campus_Org_PM"],
    },
    {
        "studentID": "S041", "studentName": "Utami", "teamName": "Team Coral", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },
    {
        "studentID": "S042", "studentName": "Vino", "teamName": "Team Coral", "assignedRole": "BackendField",
        "preferences": [{"role": "ProjectManagementField", "rank": 1}, {"role": "QualityAssuranceField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Jira", "proficiencyLevel": 5}, {"name": "Cypress", "proficiencyLevel": 3}, {"name": "NodeJS", "proficiencyLevel": 1}],
        "experiences": ["Campus_Org_PM"],
    },
    {
        "studentID": "S043", "studentName": "Wulan", "teamName": "Team Coral", "assignedRole": "DatabaseField",
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 4}, {"name": "PostgreSQL", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S044", "studentName": "Yudha", "teamName": "Team Coral", "assignedRole": "QualityAssuranceField",
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 4}, {"name": "Cypress", "proficiencyLevel": 5}, {"name": "React", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },

    # --- Team Silver (S045-S047, KBSE Final Project — Backend clash [Zahra, Arya], missing Frontend, Arya assigned Frontend Rank 3 -> Safe Swap Partner for Team Red!) ---
    {
        "studentID": "S045", "studentName": "Zahra", "teamName": "Team Silver", "assignedRole": "BackendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "UIUXField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 4}, {"name": "Python", "proficiencyLevel": 4}, {"name": "React", "proficiencyLevel": 4}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S046", "studentName": "Arya", "teamName": "Team Silver", "assignedRole": "FrontendField",
        "preferences": [{"role": "BackendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "FrontendField", "rank": 3}],
        "skills": [{"name": "NodeJS", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 5}, {"name": "React", "proficiencyLevel": 1}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S047", "studentName": "Bella", "teamName": "Team Silver", "assignedRole": "UIUXField",
        "preferences": [{"role": "UIUXField", "rank": 1}, {"role": "FrontendField", "rank": 2}, {"role": "BackendField", "rank": 3}],
        "skills": [{"name": "Figma", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 4}],
        "experiences": ["Freelance_UIUX"],
    },

    # --- 3 New Unassigned Students (S048-S050) ---
    {
        "studentID": "S048", "studentName": "Candra", "teamName": None, "assignedRole": None,
        "preferences": [{"role": "DatabaseField", "rank": 1}, {"role": "BackendField", "rank": 2}, {"role": "ProjectManagementField", "rank": 3}],
        "skills": [{"name": "SQL", "proficiencyLevel": 5}, {"name": "PostgreSQL", "proficiencyLevel": 5}, {"name": "Python", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
    {
        "studentID": "S049", "studentName": "Dinda", "teamName": None, "assignedRole": None,
        "preferences": [{"role": "QualityAssuranceField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "DatabaseField", "rank": 3}],
        "skills": [{"name": "Selenium", "proficiencyLevel": 5}, {"name": "Cypress", "proficiencyLevel": 4}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["QA_Bootcamp"],
    },
    {
        "studentID": "S050", "studentName": "Endra", "teamName": None, "assignedRole": None,
        "preferences": [{"role": "FrontendField", "rank": 1}, {"role": "UIUXField", "rank": 2}, {"role": "QualityAssuranceField", "rank": 3}],
        "skills": [{"name": "React", "proficiencyLevel": 5}, {"name": "HTML_CSS", "proficiencyLevel": 5}, {"name": "Figma", "proficiencyLevel": 3}],
        "experiences": ["Web_Internship"],
    },
]

TECHNICAL_RULES: Dict[str, Dict[str, str]] = {
    "compatibility_score": {
        "title": "Query 12 — Compatibility Score (0–100) & Reasoning Trace",
        "swrl": (
            "DiverseTeam ≡ Team ⊓ (∃hasMember.(∃isRecommendedFor.FrontendField)) ⊓ ...\n"
            "BalancedTeam ≡ Team ⊓ (=1 hasMember.(∃hasPrimaryInterest.FrontendField)) ⊓ ...\n"
            "TeamWithInterestClash ≡ Team ⊓ (≥2 hasMember.(∃hasPrimaryInterest.RoleField))\n"
            "TeamWithMissingRole ≡ Team ⊓ (¬∃hasMember.(∃hasPrimaryInterest.CoreRole))"
        ),
        "cypher": (
            "MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)\n"
            "OPTIONAL MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(r)\n"
            "WITH t, p, r, req.requiredCapacity AS cap, count(DISTINCT s) AS cnt\n"
            "// Score = max(0, 100 - 20*clashes - 25*missing - 15*underfilled - 15*incompatible)"
        ),
    },
    "skill_tiebreaker": {
        "title": "Query 11 — Skill-Based Clash Tie-Breaker",
        "swrl": (
            "RecommendPrimaryRole:\n"
            "  Student(?s) ^ hasPreference(?s, ?pref) ^ prefersField(?pref, ?f) ^ hasRank(?pref, 1)\n"
            "  -> isRecommendedFor(?s, ?f) ^ hasPrimaryInterest(?s, ?f)\n"
            "IdentifyAlternativeRole:\n"
            "  Student(?s) ^ hasPreference(?s, ?pref) ^ prefersField(?pref, ?f) ^ hasRank(?pref, 2)\n"
            "  -> hasAlternativeRole(?s, ?f)"
        ),
        "cypher": (
            "MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(clashRole:Role)\n"
            "MATCH (t)-[:HAS_MEMBER]->(s:Student)-[:HAS_PRIMARY_INTEREST]->(clashRole)\n"
            "WITH t, p, clashRole, req.requiredCapacity AS cap, collect(DISTINCT s) AS competing\n"
            "WHERE size(competing) > cap\n"
            "UNWIND competing AS student\n"
            "OPTIONAL MATCH (student)-[hsMiss:HAS_SKILL]->(skMiss:Skill)-[:SUPPORTS_ROLE]->(missingRole:Role)\n"
            "// Compares clashRoleSkillAvg vs missingRoleSkillAvg + Rank 2 preference"
        ),
    },
    "incompatible_assignment": {
        "title": "SWRL Rule 3 & Query 10 — DetectIncompatibleAssignment",
        "swrl": (
            "Team(?t) ^ Student(?s) ^ hasMember(?t, ?s) ^ hasAssignedRole(?s, ?f) ^\n"
            "hasPreference(?s, ?pref) ^ prefersField(?pref, ?f) ^ hasRank(?pref, ?r) ^\n"
            "swrlb:greaterThanOrEqual(?r, 3)\n"
            "  -> HighlyIncompatibleAssignment(?s)"
        ),
        "cypher": (
            "MATCH (t:Team)-[:HAS_MEMBER]->(s:Student)-[:HAS_ASSIGNED_ROLE]->(r:Role)\n"
            "MATCH (s)-[:HAS_PREFERENCE]->(pref:InterestPreference)-[:PREFERS_FIELD]->(r)\n"
            "WHERE pref.hasRank >= 3\n"
            "RETURN t.teamName, s.studentName, r.name, pref.hasRank, 'HighlyIncompatibleAssignment'"
        ),
    },
    "unassigned_matching": {
        "title": "SWRL Rule 4 & Query 6 — SuggestUnassignedForTeam",
        "swrl": (
            "UnassignedStudent(?s) ^ hasPrimaryInterest(?s, ?f) ^ Team(?t) ^ needsRole(?t, ?f)\n"
            "  -> suggestedForTeam(?s, ?t)"
        ),
        "cypher": (
            "MATCH (t:Team)-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(missingRole:Role)\n"
            "OPTIONAL MATCH (t)-[:HAS_MEMBER]->(m:Student)-[:HAS_PRIMARY_INTEREST]->(missingRole)\n"
            "WITH t, missingRole, req.requiredCapacity AS cap, count(DISTINCT m) AS currentCount\n"
            "WHERE currentCount < cap\n"
            "MATCH (unassigned:Student)-[:HAS_PREFERENCE]->(pref)-[:PREFERS_FIELD]->(missingRole)\n"
            "WHERE NOT EXISTS { (unassigned)-[:ASSIGNED_TO]->(:Team) } AND pref.hasRank <= 2"
        ),
    },
    "cross_team_swap": {
        "title": "Query 7 — Safe vs Unsafe Cross-Team Swap Check",
        "swrl": (
            "OWA Closure Axiom per Team:\n"
            "  Team_Blue ⊑ ∀hasMember.{Deni, Eka, Fajar}\n"
            "  Safe swap requires partner team t2 to hold surplus on missingRole and room on clashRole."
        ),
        "cypher": (
            "CASE\n"
            "  WHEN t2MissingRoleCount > missingCap AND t2ClashRoleCount < clashCap\n"
            "    THEN 'Safe / Mutually Beneficial'\n"
            "  ELSE 'Unsafe (Breaks Partner Team Balance)'\n"
            "END AS swapSafety"
        ),
    },
    "what_if_simulation": {
        "title": "Query 9 — Non-Destructive Read-Only What-If Simulation",
        "swrl": (
            "Evaluates hypothetical team membership closure {M \\ {remove} ∪ {add}}\n"
            "against BalancedTeam, DiverseTeam, TeamWithInterestClash, and TeamWithMissingRole\n"
            "without mutating persisted ABox assertions."
        ),
        "cypher": (
            "WITH 'Team Red' AS targetTeamName, 'S002' AS removeStudentID, 'S007' AS addStudentID\n"
            "MATCH (t:Team {teamName: targetTeamName})-[:BELONGS_TO_PROJECT]->(p:Project)-[req:REQUIRES_ROLE]->(r:Role)\n"
            "OPTIONAL MATCH (t)-[:HAS_MEMBER]->(cur:Student)-[:HAS_PRIMARY_INTEREST]->(r)\n"
            "// Recomputes role counts & classifications purely via WITH list projection (0 writes)"
        ),
    },
}


