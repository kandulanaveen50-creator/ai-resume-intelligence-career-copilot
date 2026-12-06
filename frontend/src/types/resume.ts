export type ProcessingStatus = 'pending' | 'processing' | 'completed' | 'failed'

export interface Resume {
  id: string
  original_filename: string
  file_type: string
  mime_type: string
  size_bytes: number
  status: string
  processing_status: ProcessingStatus
  processing_error: string | null
  created_at: string
  updated_at: string
}

export interface SkillMatch {
  name: string
  category: string
  aliases: string[]
  occurrences: number
  evidence: string[]
}

export interface ResumeExtraction {
  resume_id: string
  processing_status: ProcessingStatus
  extracted_text: string | null
  normalized_text: string | null
  page_count: number | null
  extraction_metadata: Record<string, unknown>
  skills: SkillMatch[]
  total_skills: number
  error_code: string | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface ResumeSkills {
  resume_id: string
  processing_status: ProcessingStatus
  skills: SkillMatch[]
  total_skills: number
  error_code: string | null
  error_message: string | null
}

export interface ResumeProcessingStatus {
  resume_id: string
  processing_status: ProcessingStatus
  error_code: string | null
  error_message: string | null
  page_count: number | null
  extraction_metadata: Record<string, unknown>
  created_at: string | null
  updated_at: string | null
}

export interface JobSkillMatch {
  name: string
  category: string
  priority: 'required' | 'preferred' | 'unspecified'
  evidence: string[]
  resume_evidence?: string[]
  job_evidence?: string[]
  aliases?: string[]
  occurrences?: number
}

export interface JobMatch {
  id: string
  resume_id: string
  job_title: string | null
  company: string | null
  job_description: string
  extracted_job_skills: JobSkillMatch[]
  matched_skills: JobSkillMatch[]
  missing_required_skills: JobSkillMatch[]
  missing_preferred_skills: JobSkillMatch[]
  missing_unspecified_skills: JobSkillMatch[]
  partially_matched_skills: JobSkillMatch[]
  keyword_matches: string[]
  missing_keywords: string[]
  tfidf_score: number
  semantic_score: number | null
  skill_coverage_score: number
  final_compatibility_score: number
  scoring_weights: Record<string, unknown>
  score_explanation: Record<string, unknown>
  recommendations: string[]
  model_name: string | null
  matching_method: string
  semantic_status: 'available' | 'unavailable' | 'disabled' | 'insufficient_text'
  semantic_error: string | null
  created_at: string
}

export interface DashboardSummary {
  total_resumes: number
  processing_counts: Record<string, number>
  latest_resume: Resume | null
  latest_resume_skills: SkillMatch[]
  recent_job_matches: (JobMatch & { resume_filename: string })[]
}

export interface LearningRoadmapItem {
  skill: string
  priority: 'High' | 'Medium'
  why_it_matters: string
  learning_order: number
  project_idea: string
}

export interface CareerRoleRecommendation {
  role_title: string
  compatibility_score: number
  matching_skills: string[]
  missing_skills: string[]
  important_missing_skills: string[]
  relevant_projects: string[]
  reasons: string[]
  skills_to_improve: string[]
  learning_roadmap: LearningRoadmapItem[]
  evidence: string[]
  score_explanation: Record<string, unknown>
}

export interface CareerRecommendationResponse {
  resume_id: string
  recommendations: CareerRoleRecommendation[]
  generated_at: string
}

export interface ResumeImprovementSuggestion {
  category: string
  severity: 'info' | 'low' | 'medium'
  original_text: string
  suggested_text: string
  explanation: string
  evidence: string[]
}

export interface ResumeImprovementSection {
  key: string
  title: string
  found: boolean
  original_text: string
  detected_skills: string[]
  suggestions: ResumeImprovementSuggestion[]
}

export interface ResumeImprovementResponse {
  resume_id: string
  summary: {
    total_suggestions: number
    sections_found: number
    sections_analyzed: number
    category_counts: Record<string, number>
    text: string
  }
  sections: ResumeImprovementSection[]
  disclaimer: string
  generated_at: string
}

export type InterviewCategory =
  | 'technical'
  | 'hr'
  | 'resume_based'
  | 'project_based'
  | 'job_description_based'
  | 'mixed'

export type InterviewDifficulty = 'beginner' | 'intermediate' | 'advanced'
export type InterviewQuestionCount = 10 | 15 | 20 | 30

export interface InterviewQuestion {
  category: Exclude<InterviewCategory, 'mixed'>
  question: string
  sample_answer: string
  simple_answer: string
  skill_name?: string | null
  topic_group?: string | null
  difficulty_level?: InterviewDifficulty | null
  job_skill_priority?: 'required' | 'preferred' | 'unspecified' | null
  important_points: string[]
  interview_tip: string
  knowledge_basis:
    | 'general_technical_knowledge'
    | 'resume_evidence'
    | 'job_requirement'
    | 'resume_and_job_evidence'
    | 'personalization_prompt'
    | 'legacy_saved_result'
  evidence: string[]
}

export interface InterviewPreparationResponse {
  resume_id: string
  job_match_id: string | null
  category: InterviewCategory
  difficulty: InterviewDifficulty
  question_count: InterviewQuestionCount
  questions: InterviewQuestion[]
  disclaimer: string
  generated_at: string
}

export interface InterviewPreparationRequest {
  category: InterviewCategory
  difficulty: InterviewDifficulty
  question_count: InterviewQuestionCount
  job_match_id?: string
  job_description?: string
}
