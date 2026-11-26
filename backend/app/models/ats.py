"""ATS checker and AI assistant Pydantic schemas."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class ATSTextCheckRequest(BaseModel):
    resume_text: str = Field(..., min_length=30)
    job_description: str = ""
    target_role: str = ""
    include_ai_feedback: bool = True


class ATSResumeCheckRequest(BaseModel):
    job_description: str = ""
    target_role: str = ""
    include_ai_feedback: bool = True


class CategoryScore(BaseModel):
    name: str
    score: int
    max_score: int
    percentage: float
    status: Literal["excellent", "good", "fair", "needs_work"]
    summary: str


class KeywordAnalysis(BaseModel):
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    extra_skills_found: list[str] = Field(default_factory=list)
    match_percentage: float
    total_jd_keywords: int


class ImpactAnalysis(BaseModel):
    quantified_bullets_count: int
    total_bullets_count: int
    quantification_rate: float
    strong_verbs_found: list[str] = Field(default_factory=list)
    weak_phrases_found: list[str] = Field(default_factory=list)


class FormattingCheck(BaseModel):
    check: str
    passed: bool
    message: str


class Recommendation(BaseModel):
    priority: Literal["high", "medium", "low"]
    category: str
    title: str
    suggestion: str


class ATSReportResponse(BaseModel):
    id: Optional[str] = None
    overall_score: int
    grade: str
    summary_verdict: str
    word_count: int
    estimated_pages: float
    target_role: str = ""
    source_type: str = "text"
    source_name: str = ""
    score_breakdown: list[CategoryScore]
    keyword_analysis: KeywordAnalysis
    impact_analysis: ImpactAnalysis
    formatting_checks: list[FormattingCheck]
    recommendations: list[Recommendation]
    ai_feedback: Optional[dict] = None
    ai_provider: str = "rule_based"
    created_at: str


class EnhanceBulletsRequest(BaseModel):
    bullets: list[str] = Field(..., min_length=1, max_length=15)
    role: str = ""
    job_description: str = ""


class EnhanceBulletsResponse(BaseModel):
    enhanced: list[dict]
    provider_used: str


class GenerateSummaryRequest(BaseModel):
    target_role: str = Field(..., min_length=2)
    skills: list[str] = Field(default_factory=list)
    experience_years: float = 0
    highlights: list[str] = Field(default_factory=list)
    job_description: str = ""


class GenerateSummaryResponse(BaseModel):
    summary: str
    alternatives: list[str] = Field(default_factory=list)
    provider_used: str


class TailorRequest(BaseModel):
    resume_text: str = Field(..., min_length=30)
    job_description: str = Field(..., min_length=20)


class TailorResponse(BaseModel):
    match_score: float
    missing_skills: list[str]
    suggested_additions: list[str]
    rewritten_summary_hint: str
    priority_actions: list[str]
    provider_used: str


class ATSCompareRequest(BaseModel):
    before_text: str = Field(..., min_length=30)
    after_text: str = Field(..., min_length=30)
    job_description: str = ""
    target_role: str = ""


class ATSCompareResponse(BaseModel):
    before_score: int
    after_score: int
    score_delta: int
    before_grade: str
    after_grade: str
    newly_matched_keywords: list[str] = Field(default_factory=list)
    still_missing_keywords: list[str] = Field(default_factory=list)
    category_deltas: list[dict] = Field(default_factory=list)
    summary: str


class CoverLetterRequest(BaseModel):
    resume_text: str = ""
    resume_id: Optional[str] = None
    job_description: str = Field(..., min_length=20)
    company_name: str = ""
    role_title: str = ""
    tone: Literal["professional", "enthusiastic", "concise"] = "professional"


class CoverLetterResponse(BaseModel):
    subject_line: str
    cover_letter: str
    highlighted_skills: list[str] = Field(default_factory=list)
    provider_used: str


class InterviewPrepRequest(BaseModel):
    resume_text: str = Field(..., min_length=30)
    job_description: str = ""
    target_role: str = ""
    num_questions: int = Field(default=8, ge=3, le=15)


class InterviewPrepResponse(BaseModel):
    technical_questions: list[dict] = Field(default_factory=list)
    behavioral_questions: list[dict] = Field(default_factory=list)
    resume_deep_dive: list[dict] = Field(default_factory=list)
    focus_topics: list[str] = Field(default_factory=list)
    provider_used: str
