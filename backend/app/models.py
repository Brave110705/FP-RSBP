from typing import Literal, Optional, Union
from pydantic import BaseModel, Field


class RankPreferenceIn(BaseModel):
    rank: int = Field(..., ge=1)
    role: str = Field(..., min_length=1)


class SkillIn(BaseModel):
    name: str = Field(..., min_length=1)
    proficiencyLevel: Union[int, str] = Field(default=3)
    supportsRole: Optional[str] = None


class StudentCreate(BaseModel):
    studentID: str = Field(..., min_length=1)
    studentName: str = Field(..., min_length=1)
    ranks: list[RankPreferenceIn] = Field(..., min_length=1)
    skills: list[SkillIn] = Field(default_factory=list)
    experiences: list[str] = Field(default_factory=list)
    teamName: Optional[str] = None
    assignedRole: Optional[str] = None


class StudentUpdate(BaseModel):
    studentName: str = Field(..., min_length=1)
    ranks: list[RankPreferenceIn] = Field(..., min_length=1)
    skills: list[SkillIn] = Field(default_factory=list)
    experiences: list[str] = Field(default_factory=list)
    teamName: Optional[str] = None
    assignedRole: Optional[str] = None


class TeamCreate(BaseModel):
    teamName: str = Field(..., min_length=1)
    projectName: Optional[str] = None


class TeamAssignIn(BaseModel):
    studentID: str = Field(..., min_length=1)
    teamName: Optional[str] = None
    assignedRole: Optional[str] = None


class RoleRequirementIn(BaseModel):
    role: str = Field(..., min_length=1)
    requiredCapacity: int = Field(..., ge=1)


class ProjectCreate(BaseModel):
    projectName: str = Field(..., min_length=1)
    requirements: list[RoleRequirementIn] = Field(..., min_length=1)


class ProjectRequirementsUpdate(BaseModel):
    projectName: str = Field(..., min_length=1)
    requirements: list[RoleRequirementIn] = Field(..., min_length=1)


class WhatIfChange(BaseModel):
    type: Literal[
        "move_student",
        "change_ranks",
        "add_role",
        "remove_role",
        "change_capacity",
    ]
    studentID: Optional[str] = None
    targetTeamName: Optional[str] = None
    assignedRole: Optional[str] = None
    ranks: Optional[list[RankPreferenceIn]] = None
    projectName: Optional[str] = None
    role: Optional[str] = None
    requiredCapacity: Optional[int] = Field(default=None, ge=1)


class WhatIfRequest(BaseModel):
    projectName: Optional[str] = None
    changes: list[WhatIfChange] = Field(default_factory=list)


class AutoGenerateTeamMemberApply(BaseModel):
    studentID: str
    assignedRole: str


class AutoGenerateTeamApply(BaseModel):
    teamName: str
    members: list[AutoGenerateTeamMemberApply]


class AutoGenerateApplyRequest(BaseModel):
    projectName: str = Field(..., min_length=1)
    teams: list[AutoGenerateTeamApply]
