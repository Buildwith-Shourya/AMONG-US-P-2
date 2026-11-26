"""Resume builder Pydantic schemas."""

from typing import Literal, Optional
from pydantic import BaseModel, Field

TemplateId = Literal["classic", "modern", "minimal"]


class PersonalInfo(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    headline: str = ""


class ExperienceItem(BaseModel):
    company: str = ""
    role: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    current: bool = False
    bullets: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    gpa: str = ""
    highlights: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    link: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: list[str] = Field(default_factory=list)


class SkillCategory(BaseModel):
    category: str = "Technical Skills"
    items: list[str] = Field(default_factory=list)


class CertificationItem(BaseModel):
    name: str = ""
    issuer: str = ""
    date: str = ""
    link: str = ""


class ResumeCreate(BaseModel):
    title: str = Field(default="Untitled Resume", min_length=1, max_length=150)
    template: TemplateId = "classic"
    target_role: str = ""
    personal_info: PersonalInfo = Field(default_factory=PersonalInfo)
    summary: str = ""
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    skills: list[SkillCategory] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)


class ResumeUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    template: Optional[TemplateId] = None
    target_role: Optional[str] = None
    personal_info: Optional[PersonalInfo] = None
    summary: Optional[str] = None
    experience: Optional[list[ExperienceItem]] = None
    education: Optional[list[EducationItem]] = None
    projects: Optional[list[ProjectItem]] = None
    skills: Optional[list[SkillCategory]] = None
    certifications: Optional[list[CertificationItem]] = None
    achievements: Optional[list[str]] = None
    languages: Optional[list[str]] = None


class ResumeResponse(ResumeCreate):
    id: str
    user_id: str
    last_ats_score: Optional[int] = None
    is_public: bool = False
    share_slug: Optional[str] = None
    created_at: str
    updated_at: str


class ShareToggleRequest(BaseModel):
    is_public: bool


class ShareToggleResponse(BaseModel):
    resume_id: str
    is_public: bool
    share_slug: Optional[str] = None
    public_url: Optional[str] = None
    pdf_url: Optional[str] = None


class TemplateInfo(BaseModel):
    id: TemplateId
    name: str
    description: str
    ats_friendly_rating: str
    best_for: str
