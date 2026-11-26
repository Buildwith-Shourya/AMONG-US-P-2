export type TemplateId = "classic" | "modern" | "minimal";

export interface UserPublic {
  id: string;
  full_name: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface PersonalInfo {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  portfolio: string;
  headline: string;
}

export interface ExperienceItem {
  company: string;
  role: string;
  location: string;
  start_date: string;
  end_date: string;
  current: boolean;
  bullets: string[];
}

export interface EducationItem {
  institution: string;
  degree: string;
  field_of_study: string;
  location: string;
  start_date: string;
  end_date: string;
  gpa: string;
  highlights: string[];
}

export interface ProjectItem {
  name: string;
  tech_stack: string[];
  link: string;
  start_date: string;
  end_date: string;
  bullets: string[];
}

export interface SkillCategory {
  category: string;
  items: string[];
}

export interface CertificationItem {
  name: string;
  issuer: string;
  date: string;
  link: string;
}

export interface ResumeData {
  title: string;
  template: TemplateId;
  target_role: string;
  personal_info: PersonalInfo;
  summary: string;
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  skills: SkillCategory[];
  certifications: CertificationItem[];
  achievements: string[];
  languages: string[];
}

export interface ResumeResponse extends ResumeData {
  id: string;
  user_id: string;
  last_ats_score: number | null;
  is_public: boolean;
  share_slug: string | null;
  created_at: string;
  updated_at: string;
}

export interface ShareToggleResponse {
  resume_id: string;
  is_public: boolean;
  share_slug: string | null;
  public_url: string | null;
  pdf_url: string | null;
}

export interface TemplateInfo {
  id: TemplateId;
  name: string;
  description: string;
  ats_friendly_rating: string;
  best_for: string;
}

export interface CategoryScore {
  name: string;
  score: number;
  max_score: number;
  percentage: number;
  status: "excellent" | "good" | "fair" | "needs_work";
  summary: string;
}

export interface KeywordAnalysis {
  matched_keywords: string[];
  missing_keywords: string[];
  extra_skills_found: string[];
  match_percentage: number;
  total_jd_keywords: number;
}

export interface ImpactAnalysis {
  quantified_bullets_count: number;
  total_bullets_count: number;
  quantification_rate: number;
  strong_verbs_found: string[];
  weak_phrases_found: string[];
}

export interface FormattingCheck {
  check: string;
  passed: boolean;
  message: string;
}

export interface Recommendation {
  priority: "high" | "medium" | "low";
  category: string;
  title: string;
  suggestion: string;
}

export interface ATSReportResponse {
  id: string | null;
  overall_score: number;
  grade: string;
  summary_verdict: string;
  word_count: number;
  estimated_pages: number;
  target_role: string;
  source_type: string;
  source_name: string;
  score_breakdown: CategoryScore[];
  keyword_analysis: KeywordAnalysis;
  impact_analysis: ImpactAnalysis;
  formatting_checks: FormattingCheck[];
  recommendations: Recommendation[];
  ai_feedback: {
    executive_summary?: string;
    top_strengths?: string[];
    critical_gaps?: string[];
    quick_wins?: string[];
  } | null;
  ai_provider: string;
  created_at: string;
}

export interface ATSCompareResponse {
  before_score: number;
  after_score: number;
  score_delta: number;
  before_grade: string;
  after_grade: string;
  newly_matched_keywords: string[];
  still_missing_keywords: string[];
  category_deltas: {
    category: string;
    before_score: number;
    after_score: number;
    max_score: number;
    delta: number;
  }[];
  summary: string;
}

export interface RoleProfile {
  id: string;
  label: string;
  core_skills: string[];
  bonus_skills: string[];
}

export interface EnhanceBulletsResponse {
  enhanced: { original: string; improved: string; tip: string }[];
  provider_used: string;
}

export interface GenerateSummaryResponse {
  summary: string;
  alternatives: string[];
  provider_used: string;
}

export interface TailorResponse {
  match_score: number;
  missing_skills: string[];
  suggested_additions: string[];
  rewritten_summary_hint: string;
  priority_actions: string[];
  provider_used: string;
}

export interface CoverLetterResponse {
  subject_line: string;
  cover_letter: string;
  highlighted_skills: string[];
  provider_used: string;
}

export interface InterviewQuestionItem {
  question: string;
  why_asked: string;
  answer_hint: string;
}

export interface InterviewPrepResponse {
  technical_questions: InterviewQuestionItem[];
  behavioral_questions: InterviewQuestionItem[];
  resume_deep_dive: InterviewQuestionItem[];
  focus_topics: string[];
  provider_used: string;
}

export interface DashboardStats {
  total_resumes: number;
  total_ats_scans: number;
  average_ats_score: number;
  best_ats_score: number | null;
  latest_ats_score: number | null;
  score_trend: {
    id: string;
    date: string;
    score: number;
    grade: string;
    source_name: string;
  }[];
  top_missing_skills: { skill: string; count: number }[];
  recent_resumes: {
    id: string;
    title: string;
    template: TemplateId;
    target_role: string;
    last_ats_score: number | null;
    is_public: boolean;
    share_slug: string | null;
    updated_at: string;
  }[];
}

export interface DemoSeedResponse {
  message: string;
  email: string;
  password: string;
  access_token: string;
  resumes: ResumeResponse[];
  analyses: ATSReportResponse[];
}

export interface HealthResponse {
  status: string;
  database: {
    mode: string;
    json_persistence?: boolean;
    detail: string;
  };
  ai_provider: string;
}
