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


def _primary_role(student: Dict[str, Any]) -> Optional[str]:
    for p in student["preferences"]:
        if p["rank"] == 1:
            return p["role"]
    return None


def _pref_rank_for(student: Dict[str, Any], role: str) -> Optional[int]:
    for p in student["preferences"]:
        if p["role"] == role:
            return p["rank"]
    return None


def _enrich_student(student: Dict[str, Any]) -> Dict[str, Any]:
    prefs_sorted = sorted(student["preferences"], key=lambda x: x["rank"])
    primary = _primary_role(student)
    assigned = student.get("assignedRole")
    assigned_rank = _pref_rank_for(student, assigned) if assigned else None
    is_incompatible = bool(
        student.get("teamName") and assigned and assigned_rank is not None and assigned_rank >= 3
    )
    enriched_skills = [
        {
            "name": sk["name"],
            "label": SKILL_MAP[sk["name"]]["label"],
            "supportsRole": SKILL_MAP[sk["name"]]["supportsRole"],
            "proficiencyLevel": sk["proficiencyLevel"],
        }
        for sk in student.get("skills", [])
    ]
    return {
        **student,
        "primaryRole": primary,
        "primaryRoleLabel": ROLE_LABELS.get(primary, primary) if primary else None,
        "assignedRoleLabel": ROLE_LABELS.get(assigned, assigned) if assigned else None,
        "assignedRoleRank": assigned_rank,
        "isIncompatibleAssignment": is_incompatible,
        "preferences": [
            {**p, "roleLabel": ROLE_LABELS.get(p["role"], p["role"])} for p in prefs_sorted
        ],
        "skills": enriched_skills,
        "experienceLabels": [EXPERIENCES.get(e, e) for e in student.get("experiences", [])],
    }


def evaluate_team_state(
    team_name: str,
    project: Dict[str, Any],
    members: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute role distribution, classifications, 0-100 score, and reasoningTrace."""
    role_distribution: List[Dict[str, Any]] = []
    clashing_roles: List[str] = []
    missing_roles: List[str] = []
    underfilled_roles: List[str] = []

    for req in project["requiredRoles"]:
        role_name = req["role"]
        cap = req["requiredCapacity"]
        matching = [m for m in members if _primary_role(m) == role_name]
        cnt = len(matching)
        role_distribution.append(
            {
                "role": role_name,
                "roleLabel": ROLE_LABELS.get(role_name, role_name),
                "count": cnt,
                "capacity": cap,
                "members": [m["studentName"] for m in matching],
            }
        )
        if cnt > cap:
            clashing_roles.append(role_name)
        if cnt == 0:
            missing_roles.append(role_name)
        elif cnt < cap:
            underfilled_roles.append(role_name)

    incompatible_list: List[Dict[str, Any]] = []
    for m in members:
        ar = m.get("assignedRole")
        if ar:
            rk = _pref_rank_for(m, ar)
            if rk is not None and rk >= 3:
                incompatible_list.append(
                    {
                        "studentID": m["studentID"],
                        "studentName": m["studentName"],
                        "assignedRole": ar,
                        "assignedRoleLabel": ROLE_LABELS.get(ar, ar),
                        "preferenceRank": rk,
                        "tag": f"{m['studentName']}->{ar}(Rank {rk})",
                    }
                )

    clash_penalty = len(clashing_roles) * 20
    missing_penalty = len(missing_roles) * 25
    underfilled_penalty = len(underfilled_roles) * 15
    incompatible_penalty = len(incompatible_list) * 15
    raw_score = 100 - clash_penalty - missing_penalty - underfilled_penalty - incompatible_penalty
    score = max(0, raw_score)

    classifications: List[str] = []
    if not missing_roles:
        classifications.append("DiverseTeam")
    if not clashing_roles and not missing_roles and not underfilled_roles:
        classifications.append("BalancedTeam")
    if clashing_roles:
        classifications.append("TeamWithInterestClash")
    if missing_roles:
        classifications.append("TeamWithMissingRole")
    if underfilled_roles:
        classifications.append("TeamWithUnderfilledRole")

    reasons: List[str] = []
    if clashing_roles:
        reasons.append(f"Interest clash on [{', '.join(clashing_roles)}] (-{clash_penalty})")
    if missing_roles:
        reasons.append(f"Missing required role [{', '.join(missing_roles)}] (-{missing_penalty})")
    if underfilled_roles:
        reasons.append(
            f"Underfilled role [{', '.join(underfilled_roles)}] (-{underfilled_penalty})"
        )
    if incompatible_list:
        tags = ", ".join(item["tag"] for item in incompatible_list)
        reasons.append(f"Incompatible assignment [{tags}] (-{incompatible_penalty})")

    if not reasons:
        trace = (
            f"{team_name} scored 100/100 (DiverseTeam, BalancedTeam): "
            f"all required roles for {project['projectName']} are covered with "
            f"0 interest clashes and 0 incompatible assignments."
        )
    else:
        trace = (
            f"{team_name} scored {score}/100 ({', '.join(classifications)}): "
            + " | ".join(reasons)
            + "."
        )

    return {
        "teamName": team_name,
        "projectName": project["projectName"],
        "compatibilityScore": score,
        "rawScore": raw_score,
        "penalties": {
            "clash": clash_penalty,
            "missing": missing_penalty,
            "underfilled": underfilled_penalty,
            "incompatible": incompatible_penalty,
        },
        "classifications": classifications,
        "clashingRoles": clashing_roles,
        "missingRoles": missing_roles,
        "underfilledRoles": underfilled_roles,
        "incompatibleAssignments": incompatible_list,
        "roleDistribution": role_distribution,
        "reasoningTrace": trace,
        "members": [_enrich_student(m) for m in members],
    }


def build_fallback_dashboard(
    projects_override: Optional[List[Dict[str, Any]]] = None,
    teams_override: Optional[List[Dict[str, Any]]] = None,
    students_override: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Compute the complete dashboard payload (identical schema for live Neo4j or fallback)."""
    projects_src = projects_override if projects_override is not None else PROJECTS
    teams_src = teams_override if teams_override is not None else TEAMS
    students_src = students_override if students_override is not None else STUDENTS

    proj_map = {p["projectName"]: p for p in projects_src}

    evaluated_teams: List[Dict[str, Any]] = []
    for t in teams_src:
        mems = [s for s in students_src if s.get("teamName") == t["teamName"]]
        evaluated_teams.append(evaluate_team_state(t["teamName"], proj_map[t["projectName"]], mems))

    proj_order = {p["projectName"]: i for i, p in enumerate(projects_src)}
    evaluated_teams.sort(key=lambda x: (proj_order.get(x["projectName"], 99), x["teamName"]))
    team_map = {t["teamName"]: t for t in evaluated_teams}

    # Incompatible Assignments (Query 10)
    incompatible_assignments: List[Dict[str, Any]] = []
    for t in evaluated_teams:
        for inc in t["incompatibleAssignments"]:
            incompatible_assignments.append(
                {
                    "team": t["teamName"],
                    "project": t["projectName"],
                    "studentID": inc["studentID"],
                    "student": inc["studentName"],
                    "assignedRole": inc["assignedRole"],
                    "assignedRoleLabel": inc["assignedRoleLabel"],
                    "preferenceRank": inc["preferenceRank"],
                    "classification": "HighlyIncompatibleAssignment",
                }
            )

    # Skill-Based Clash Tie-Breaker (Query 11)
    tie_breakers: List[Dict[str, Any]] = []
    for t in evaluated_teams:
        proj = proj_map[t["projectName"]]
        raw_members = [s for s in students_src if s.get("teamName") == t["teamName"]]
        for clash_role in t["clashingRoles"]:
            competing = [m for m in raw_members if _primary_role(m) == clash_role]
            for missing_role in t["missingRoles"]:
                rows = []
                for student in competing:
                    clash_skills = [
                        sk
                        for sk in student.get("skills", [])
                        if SKILL_MAP[sk["name"]]["supportsRole"] == clash_role
                    ]
                    clash_avg = (
                        round(
                            sum(s["proficiencyLevel"] for s in clash_skills) / len(clash_skills), 2
                        )
                        if clash_skills
                        else 0.0
                    )
                    miss_skills = [
                        sk
                        for sk in student.get("skills", [])
                        if SKILL_MAP[sk["name"]]["supportsRole"] == missing_role
                    ]
                    miss_avg = (
                        round(
                            sum(s["proficiencyLevel"] for s in miss_skills) / len(miss_skills), 2
                        )
                        if miss_skills
                        else 0.0
                    )
                    miss_rank = _pref_rank_for(student, missing_role)
                    if miss_rank == 2 and miss_avg >= 3.0:
                        verdict = "Recommended to Pivot (Rank 2 + Strong Skill)"
                    elif miss_rank == 2:
                        verdict = "Viable Pivot (Rank 2 Preference)"
                    elif miss_avg >= 3.5:
                        verdict = "Skill-Capable Fallback (Low Preference)"
                    else:
                        verdict = "Keep in Clashing Role"
                    rows.append(
                        {
                            "team": t["teamName"],
                            "project": proj["projectName"],
                            "clashingRole": clash_role,
                            "clashingRoleLabel": ROLE_LABELS.get(clash_role, clash_role),
                            "studentID": student["studentID"],
                            "student": student["studentName"],
                            "clashRoleSkillAvg": clash_avg,
                            "clashRoleSkills": [
                                f"{s['name']}:{s['proficiencyLevel']}" for s in clash_skills
                            ],
                            "candidateMissingRole": missing_role,
                            "candidateMissingRoleLabel": ROLE_LABELS.get(
                                missing_role, missing_role
                            ),
                            "prefRankForMissingRole": miss_rank,
                            "missingRoleSkillAvg": miss_avg,
                            "missingRoleSkills": [
                                f"{s['name']}:{s['proficiencyLevel']}" for s in miss_skills
                            ],
                            "experiences": [
                                EXPERIENCES.get(e, e) for e in student.get("experiences", [])
                            ],
                            "tieBreakerRecommendation": verdict,
                        }
                    )
                rows.sort(
                    key=lambda r: (
                        0 if r["prefRankForMissingRole"] == 2 else 1,
                        -r["missingRoleSkillAvg"],
                        r["clashRoleSkillAvg"],
                    )
                )
                tie_breakers.extend(rows)

    # Cross-Team Swaps (Query 7) — Safe swaps sorted FIRST!
    cross_team_swaps: List[Dict[str, Any]] = []
    for t1 in evaluated_teams:
        proj = proj_map[t1["projectName"]]
        cap_map = {r["role"]: r["requiredCapacity"] for r in proj["requiredRoles"]}
        t1_raw = [s for s in students_src if s.get("teamName") == t1["teamName"]]
        for clash_role in t1["clashingRoles"]:
            clashing_members = [m for m in t1_raw if _primary_role(m) == clash_role]
            for missing_role in t1["missingRoles"]:
                for t2 in evaluated_teams:
                    if t2["teamName"] == t1["teamName"] or t2["projectName"] != t1["projectName"]:
                        continue
                    t2_raw = [s for s in students_src if s.get("teamName") == t2["teamName"]]
                    t2_miss_members = [m for m in t2_raw if _primary_role(m) == missing_role]
                    if not t2_miss_members:
                        continue
                    t2_miss_cnt = len(t2_miss_members)
                    t2_clash_cnt = len([m for m in t2_raw if _primary_role(m) == clash_role])
                    is_safe = (
                        t2_miss_cnt > cap_map[missing_role] and t2_clash_cnt < cap_map[clash_role]
                    )
                    safety = (
                        "Safe / Mutually Beneficial"
                        if is_safe
                        else "Unsafe (Breaks Partner Team Balance)"
                    )
                    for s1 in clashing_members:
                        for s2 in t2_miss_members:
                            cross_team_swaps.append(
                                {
                                    "project": t1["projectName"],
                                    "clashingTeam": t1["teamName"],
                                    "moveOutStudentID": s1["studentID"],
                                    "moveOutStudent": s1["studentName"],
                                    "moveOutPrimaryRole": clash_role,
                                    "partnerTeam": t2["teamName"],
                                    "moveInStudentID": s2["studentID"],
                                    "moveInStudent": s2["studentName"],
                                    "fillsMissingRole": missing_role,
                                    "t2MissingRoleCount": t2_miss_cnt,
                                    "t2ClashRoleCount": t2_clash_cnt,
                                    "isSafe": is_safe,
                                    "swapSafety": safety,
                                }
                            )
    cross_team_swaps.sort(
        key=lambda x: (0 if x["isSafe"] else 1, x["clashingTeam"], x["moveOutStudent"])
    )

    # Unassigned Students & Best-Fit Team Suggestions (Query 6 / Rule 4)
    unassigned_students: List[Dict[str, Any]] = []
    for st in students_src:
        if st.get("teamName"):
            continue
        enriched = _enrich_student(st)
        suggestions: List[Dict[str, Any]] = []
        for t in evaluated_teams:
            for rd in t["roleDistribution"]:
                if rd["count"] < rd["capacity"]:
                    rk = _pref_rank_for(st, rd["role"])
                    if rk is not None and rk <= 2:
                        replace_candidate = None
                        if t["incompatibleAssignments"]:
                            replace_candidate = {
                                "studentID": t["incompatibleAssignments"][0]["studentID"],
                                "studentName": t["incompatibleAssignments"][0]["studentName"],
                            }
                        elif t["clashingRoles"]:
                            clash_role = t["clashingRoles"][0]
                            clash_mems = [
                                m for m in t["members"] if m["primaryRole"] == clash_role
                            ]
                            if clash_mems:
                                replace_candidate = {
                                    "studentID": clash_mems[-1]["studentID"],
                                    "studentName": clash_mems[-1]["studentName"],
                                }
                        suggestions.append(
                            {
                                "targetTeam": t["teamName"],
                                "projectName": t["projectName"],
                                "missingRole": rd["role"],
                                "missingRoleLabel": rd["roleLabel"],
                                "preferenceRank": rk,
                                "matchType": "Primary Match" if rk == 1 else "Alternative Match",
                                "suggestedReplace": replace_candidate,
                            }
                        )
        suggestions.sort(key=lambda s: (s["preferenceRank"], s["targetTeam"]))
        enriched["suggestions"] = suggestions
        unassigned_students.append(enriched)

    # Enrich all students with team/project context for tabular workbook view
    all_students_enriched = []
    for st in students_src:
        e = _enrich_student(st)
        t_obj = team_map.get(st.get("teamName") or "")
        e["projectName"] = t_obj["projectName"] if t_obj else None
        e["isClashingMember"] = bool(t_obj and e["primaryRole"] in t_obj["clashingRoles"])
        all_students_enriched.append(e)

    avg_score = round(
        sum(t["compatibilityScore"] for t in evaluated_teams) / len(evaluated_teams), 1
    )
    summary = {
        "totalStudents": len(students_src),
        "assignedStudents": len([s for s in students_src if s.get("teamName")]),
        "unassignedStudents": len(unassigned_students),
        "totalTeams": len(evaluated_teams),
        "balancedTeams": len([t for t in evaluated_teams if "BalancedTeam" in t["classifications"]]),
        "clashingTeams": len(
            [t for t in evaluated_teams if "TeamWithInterestClash" in t["classifications"]]
        ),
        "incompatibleAssignments": len(incompatible_assignments),
        "safeSwaps": len([s for s in cross_team_swaps if s["isSafe"]]),
        "averageScore": avg_score,
        "totalProjects": len(projects_src),
        "totalRoles": len(ROLES),
        "totalSkills": len(SKILLS),
    }

    return {
        "summary": summary,
        "projects": projects_src,
        "roles": ROLES,
        "skills": SKILLS,
        "teams": evaluated_teams,
        "teamsByName": team_map,
        "unassignedStudents": unassigned_students,
        "students": all_students_enriched,
        "incompatibleAssignments": incompatible_assignments,
        "tieBreakers": tie_breakers,
        "crossTeamSwaps": cross_team_swaps,
        "technicalRules": TECHNICAL_RULES,
    }


def build_graph_payload(dashboard: Dict[str, Any]) -> Dict[str, Any]:
    """Construct vis-network nodes and edges with semantic metadata and clash flags."""
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    added_nodes = set()

    def add_node(node: Dict[str, Any]) -> None:
        if node["id"] not in added_nodes:
            added_nodes.add(node["id"])
            nodes.append(node)

    for proj in dashboard["projects"]:
        pid = f"project:{proj['projectName']}"
        add_node(
            {
                "id": pid,
                "label": proj["projectName"],
                "group": "Project",
                "project": proj["projectName"],
                "roleTag": "ALL",
                "isIssue": False,
                "details": {
                    "type": "Project",
                    "name": proj["projectName"],
                    "code": proj.get("code", ""),
                    "requiredRoles": [r["role"] for r in proj["requiredRoles"]],
                    "description": proj.get("description", ""),
                },
            }
        )

    for role in dashboard["roles"]:
        rid = f"role:{role['name']}"
        add_node(
            {
                "id": rid,
                "label": role["label"],
                "group": "Role",
                "project": "ALL",
                "roleTag": role["name"],
                "isIssue": True,  # Always eligible when clash-only is enabled if connected
                "details": {
                    "type": "Role",
                    "name": role["name"],
                    "label": role["label"],
                },
            }
        )

    for proj in dashboard["projects"]:
        pid = f"project:{proj['projectName']}"
        for req in proj["requiredRoles"]:
            edges.append(
                {
                    "id": f"e:req:{proj['projectName']}:{req['role']}",
                    "from": pid,
                    "to": f"role:{req['role']}",
                    "label": f"cap {req['requiredCapacity']}",
                    "edgeType": "REQUIRES_ROLE",
                    "project": proj["projectName"],
                    "isIssue": False,
                    "details": {
                        "type": "REQUIRES_ROLE",
                        "from": proj["projectName"],
                        "to": req["role"],
                        "summary": f"{proj['projectName']} requires {req['requiredCapacity']} member(s) for {req['role']}.",
                    },
                }
            )

    for sk in dashboard["skills"]:
        skid = f"skill:{sk['name']}"
        add_node(
            {
                "id": skid,
                "label": sk["label"],
                "group": "Skill",
                "project": "ALL",
                "roleTag": sk["supportsRole"],
                "isIssue": False,
                "details": {
                    "type": "Skill",
                    "name": sk["name"],
                    "label": sk["label"],
                    "supportsRole": sk["supportsRole"],
                    "supportsRoleLabel": ROLE_LABELS.get(sk["supportsRole"], sk["supportsRole"]),
                },
            }
        )
        edges.append(
            {
                "id": f"e:sup:{sk['name']}:{sk['supportsRole']}",
                "from": skid,
                "to": f"role:{sk['supportsRole']}",
                "label": "supports",
                "edgeType": "SUPPORTS_ROLE",
                "project": "ALL",
                "isIssue": False,
                "details": {
                    "type": "SUPPORTS_ROLE",
                    "from": sk["label"],
                    "to": sk["supportsRole"],
                    "summary": f"Skill {sk['label']} supports role {sk['supportsRole']}.",
                },
            }
        )

    for team in dashboard["teams"]:
        tid = f"team:{team['teamName']}"
        is_balanced = "BalancedTeam" in team["classifications"]
        add_node(
            {
                "id": tid,
                "label": f"{team['teamName']} ({team['compatibilityScore']})",
                "group": "TeamBalanced" if is_balanced else "TeamIssue",
                "project": team["projectName"],
                "roleTag": "ALL",
                "isIssue": not is_balanced,
                "details": {
                    "type": "Team",
                    "name": team["teamName"],
                    "project": team["projectName"],
                    "compatibilityScore": team["compatibilityScore"],
                    "classifications": team["classifications"],
                    "clashingRoles": team["clashingRoles"],
                    "missingRoles": team["missingRoles"],
                    "reasoningTrace": team["reasoningTrace"],
                    "roleDistribution": team["roleDistribution"],
                },
            }
        )
        edges.append(
            {
                "id": f"e:proj:{team['teamName']}",
                "from": tid,
                "to": f"project:{team['projectName']}",
                "label": "belongsTo",
                "edgeType": "BELONGS_TO_PROJECT",
                "project": team["projectName"],
                "isIssue": False,
                "details": {
                    "type": "BELONGS_TO_PROJECT",
                    "from": team["teamName"],
                    "to": team["projectName"],
                    "summary": f"{team['teamName']} belongs to {team['projectName']}.",
                },
            }
        )

        for miss_role in team["missingRoles"]:
            edges.append(
                {
                    "id": f"e:miss:{team['teamName']}:{miss_role}",
                    "from": tid,
                    "to": f"role:{miss_role}",
                    "label": "MISSING",
                    "edgeType": "MISSING_ROLE",
                    "project": team["projectName"],
                    "isIssue": True,
                    "details": {
                        "type": "MISSING_ROLE",
                        "from": team["teamName"],
                        "to": miss_role,
                        "summary": f"{team['teamName']} has 0 primary-interest members for required role {miss_role} (-25 pts).",
                    },
                }
            )

        for mem in team["members"]:
            sid = f"student:{mem['studentID']}"
            is_clash = mem["primaryRole"] in team["clashingRoles"]
            is_student_issue = is_clash or mem["isIncompatibleAssignment"]
            add_node(
                {
                    "id": sid,
                    "label": f"{mem['studentName']} ({mem['studentID']})",
                    "group": "StudentIncompatible" if mem["isIncompatibleAssignment"] else "Student",
                    "project": team["projectName"],
                    "roleTag": mem["primaryRole"] or "ALL",
                    "isIssue": is_student_issue,
                    "details": {
                        "type": "Student",
                        "studentID": mem["studentID"],
                        "name": mem["studentName"],
                        "team": team["teamName"],
                        "project": team["projectName"],
                        "primaryRole": mem["primaryRole"],
                        "assignedRole": mem["assignedRole"],
                        "assignedRoleRank": mem["assignedRoleRank"],
                        "isIncompatibleAssignment": mem["isIncompatibleAssignment"],
                        "preferences": mem["preferences"],
                        "skills": mem["skills"],
                        "experiences": mem["experienceLabels"],
                        "reasoningTrace": (
                            f"{mem['studentName']} is flagged as HighlyIncompatibleAssignment "
                            f"(assigned to {mem['assignedRole']} which they ranked #{mem['assignedRoleRank']})."
                            if mem["isIncompatibleAssignment"]
                            else (
                                f"{mem['studentName']} clashes on {mem['primaryRole']} in {team['teamName']}."
                                if is_clash
                                else f"{mem['studentName']} aligns cleanly with {team['teamName']} ({mem['primaryRole']})."
                            )
                        ),
                    },
                }
            )
            edges.append(
                {
                    "id": f"e:mem:{team['teamName']}:{mem['studentID']}",
                    "from": tid,
                    "to": sid,
                    "label": "member",
                    "edgeType": "HAS_MEMBER_BALANCED" if is_balanced else "HAS_MEMBER",
                    "project": team["projectName"],
                    "isIssue": is_student_issue,
                    "details": {
                        "type": "HAS_MEMBER",
                        "from": team["teamName"],
                        "to": f"{mem['studentName']} ({mem['studentID']})",
                        "summary": f"{mem['studentName']} is a member of {team['teamName']}.",
                    },
                }
            )
            if mem["primaryRole"]:
                edges.append(
                    {
                        "id": f"e:pri:{mem['studentID']}:{mem['primaryRole']}",
                        "from": sid,
                        "to": f"role:{mem['primaryRole']}",
                        "label": "CLASH R1" if is_clash else "Rank 1",
                        "edgeType": "PRIMARY_CLASH" if is_clash else "PRIMARY_BALANCED",
                        "project": team["projectName"],
                        "isIssue": is_clash,
                        "details": {
                            "type": "HAS_PRIMARY_INTEREST",
                            "from": f"{mem['studentName']} ({mem['studentID']})",
                            "to": mem["primaryRole"],
                            "summary": (
                                f"Interest clash: {mem['studentName']} competes for {mem['primaryRole']} in {team['teamName']}."
                                if is_clash
                                else f"{mem['studentName']} holds Rank 1 primary interest in {mem['primaryRole']}."
                            ),
                        },
                    }
                )
            if mem["isIncompatibleAssignment"] and mem["assignedRole"]:
                edges.append(
                    {
                        "id": f"e:inc:{mem['studentID']}:{mem['assignedRole']}",
                        "from": sid,
                        "to": f"role:{mem['assignedRole']}",
                        "label": f"ASSIGNED R{mem['assignedRoleRank']}",
                        "edgeType": "INCOMPATIBLE_ASSIGNMENT",
                        "project": team["projectName"],
                        "isIssue": True,
                        "details": {
                            "type": "HAS_ASSIGNED_ROLE (Incompatible)",
                            "from": f"{mem['studentName']} ({mem['studentID']})",
                            "to": mem["assignedRole"],
                            "summary": f"SWRL Rule 3 violation: {mem['studentName']} is assigned {mem['assignedRole']} (Rank {mem['assignedRoleRank']} >= 3, -15 pts).",
                        },
                    }
                )
            for sk in mem["skills"]:
                edges.append(
                    {
                        "id": f"e:sk:{mem['studentID']}:{sk['name']}",
                        "from": sid,
                        "to": f"skill:{sk['name']}",
                        "label": f"L{sk['proficiencyLevel']}",
                        "edgeType": "HAS_SKILL",
                        "project": team["projectName"],
                        "isIssue": False,
                        "details": {
                            "type": "HAS_SKILL",
                            "from": f"{mem['studentName']} ({mem['studentID']})",
                            "to": sk["label"],
                            "summary": f"{mem['studentName']} has {sk['label']} proficiency {sk['proficiencyLevel']}/5.",
                        },
                    }
                )

    for u in dashboard["unassignedStudents"]:
        uid = f"student:{u['studentID']}"
        sugg_teams = [s["targetTeam"] for s in u["suggestions"] if s["preferenceRank"] == 1]
        sugg_projects = list({s["projectName"] for s in u["suggestions"] if s["preferenceRank"] == 1})
        add_node(
            {
                "id": uid,
                "label": f"{u['studentName']} ({u['studentID']})\nUnassigned",
                "group": "Unassigned",
                "project": sugg_projects[0] if len(sugg_projects) == 1 else "ALL",
                "roleTag": u["primaryRole"] or "ALL",
                "isIssue": True,
                "details": {
                    "type": "UnassignedStudent",
                    "studentID": u["studentID"],
                    "name": u["studentName"],
                    "primaryRole": u["primaryRole"],
                    "preferences": u["preferences"],
                    "skills": u["skills"],
                    "experiences": u["experienceLabels"],
                    "suggestions": u["suggestions"],
                    "reasoningTrace": (
                        f"{u['studentName']} is an UnassignedStudent whose Rank 1 interest "
                        f"({u['primaryRole']}) fills missing roles in: {', '.join(sugg_teams)}."
                        if sugg_teams
                        else f"{u['studentName']} is currently unassigned."
                    ),
                },
            }
        )
        if u["primaryRole"]:
            edges.append(
                {
                    "id": f"e:upri:{u['studentID']}:{u['primaryRole']}",
                    "from": uid,
                    "to": f"role:{u['primaryRole']}",
                    "label": "Rank 1",
                    "edgeType": "PRIMARY_UNASSIGNED",
                    "project": "ALL",
                    "isIssue": True,
                    "details": {
                        "type": "HAS_PRIMARY_INTEREST",
                        "from": f"{u['studentName']} ({u['studentID']})",
                        "to": u["primaryRole"],
                        "summary": f"Unassigned student {u['studentName']} has primary interest in {u['primaryRole']}.",
                    },
                }
            )
        for sugg in u["suggestions"]:
            if sugg["preferenceRank"] == 1:
                edges.append(
                    {
                        "id": f"e:sugg:{u['studentID']}:{sugg['targetTeam']}",
                        "from": uid,
                        "to": f"team:{sugg['targetTeam']}",
                        "label": f"match ({sugg['missingRole']})",
                        "edgeType": "SUGGESTED_FOR_TEAM",
                        "project": sugg["projectName"],
                        "isIssue": True,
                        "details": {
                            "type": "SUGGESTED_FOR_TEAM",
                            "from": f"{u['studentName']} ({u['studentID']})",
                            "to": sugg["targetTeam"],
                            "summary": f"SWRL Rule 4 match: {u['studentName']} fills {sugg['missingRole']} missing in {sugg['targetTeam']}.",
                        },
                    }
                )
        for sk in u["skills"]:
            edges.append(
                {
                    "id": f"e:usk:{u['studentID']}:{sk['name']}",
                    "from": uid,
                    "to": f"skill:{sk['name']}",
                    "label": f"L{sk['proficiencyLevel']}",
                    "edgeType": "HAS_SKILL",
                    "project": "ALL",
                    "isIssue": False,
                    "details": {
                        "type": "HAS_SKILL",
                        "from": f"{u['studentName']} ({u['studentID']})",
                        "to": sk["label"],
                        "summary": f"{u['studentName']} has {sk['label']} proficiency {sk['proficiencyLevel']}/5.",
                    },
                }
            )

    return {"nodes": nodes, "edges": edges}


def simulate_what_if(
    mode: str,
    target_team: str,
    add_student_id: Optional[str] = None,
    remove_student_id: Optional[str] = None,
    partner_team: Optional[str] = None,
    partner_student_id: Optional[str] = None,
    projects_src: Optional[List[Dict[str, Any]]] = None,
    teams_src: Optional[List[Dict[str, Any]]] = None,
    students_src: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Non-destructive What-If simulation across 'replace', 'assign', and 'swap' modes."""
    projects = deepcopy(projects_src if projects_src is not None else PROJECTS)
    teams = deepcopy(teams_src if teams_src is not None else TEAMS)
    students = deepcopy(students_src if students_src is not None else STUDENTS)

    proj_map = {p["projectName"]: p for p in projects}
    team_proj = {t["teamName"]: proj_map[t["projectName"]] for t in teams}

    if target_team not in team_proj:
        raise ValueError(f"Unknown target team: {target_team}")

    affected_teams = [target_team]
    if mode == "swap":
        if not partner_team or partner_team not in team_proj:
            raise ValueError(f"Unknown partner team: {partner_team}")
        if partner_team == target_team:
            raise ValueError("Partner team must differ from target team for a swap.")
        affected_teams.append(partner_team)

    before_states = {
        t: evaluate_team_state(
            t, team_proj[t], [s for s in students if s.get("teamName") == t]
        )
        for t in affected_teams
    }

    sim_students = deepcopy(students)
    sim_by_id = {s["studentID"]: s for s in sim_students}

    if mode == "replace":
        if not remove_student_id or remove_student_id not in sim_by_id:
            raise ValueError("Please select a valid member to remove.")
        if not add_student_id or add_student_id not in sim_by_id:
            raise ValueError("Please select a valid incoming student.")
        rem = sim_by_id[remove_student_id]
        add = sim_by_id[add_student_id]
        if rem.get("teamName") != target_team:
            raise ValueError(f"{rem['studentName']} is not currently in {target_team}.")
        rem["teamName"] = None
        rem["assignedRole"] = None
        add["teamName"] = target_team
        add["assignedRole"] = _primary_role(add)
        scenario_label = (
            f"Replace {rem['studentName']} ({rem['studentID']}) with "
            f"{add['studentName']} ({add['studentID']}) on {target_team}"
        )
    elif mode == "assign":
        if not add_student_id or add_student_id not in sim_by_id:
            raise ValueError("Please select a valid unassigned student to assign.")
        add = sim_by_id[add_student_id]
        add["teamName"] = target_team
        add["assignedRole"] = _primary_role(add)
        scenario_label = f"Assign {add['studentName']} ({add['studentID']}) to {target_team}"
    elif mode == "swap":
        if not remove_student_id or remove_student_id not in sim_by_id:
            raise ValueError("Please select a valid student from the target team.")
        if not partner_student_id or partner_student_id not in sim_by_id:
            raise ValueError("Please select a valid student from the partner team.")
        s1 = sim_by_id[remove_student_id]
        s2 = sim_by_id[partner_student_id]
        if s1.get("teamName") != target_team:
            raise ValueError(f"{s1['studentName']} is not in {target_team}.")
        if s2.get("teamName") != partner_team:
            raise ValueError(f"{s2['studentName']} is not in {partner_team}.")
        s1["teamName"] = partner_team
        s1["assignedRole"] = _primary_role(s1)
        s2["teamName"] = target_team
        s2["assignedRole"] = _primary_role(s2)
        scenario_label = (
            f"Swap {s1['studentName']} ({target_team}) <-> "
            f"{s2['studentName']} ({partner_team})"
        )
    else:
        raise ValueError(f"Unsupported simulation mode: {mode}")

    after_states = {
        t: evaluate_team_state(
            t, team_proj[t], [s for s in sim_students if s.get("teamName") == t]
        )
        for t in affected_teams
    }

    comparisons = []
    for t in affected_teams:
        b = before_states[t]
        a = after_states[t]
        comparisons.append(
            {
                "teamName": t,
                "projectName": b["projectName"],
                "scoreDelta": a["compatibilityScore"] - b["compatibilityScore"],
                "before": b,
                "after": a,
            }
        )

    net_delta = sum(c["scoreDelta"] for c in comparisons)
    return {
        "mode": mode,
        "scenario": scenario_label,
        "readOnly": True,
        "netScoreDelta": net_delta,
        "comparisons": comparisons,
    }
