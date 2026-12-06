import { isAxiosError } from 'axios'
import { apiClient } from './api'
import type {
  Resume,
  ResumeExtraction,
  ResumeProcessingStatus,
  ResumeSkills,
  JobMatch,
  DashboardSummary,
  CareerRecommendationResponse,
  ResumeImprovementResponse,
  InterviewPreparationRequest,
  InterviewPreparationResponse,
} from '../types/resume'

export async function listResumes(offset: number, limit: number): Promise<Resume[]> {
  const response = await apiClient.get<Resume[]>('/resumes', {
    params: { limit, offset },
  })
  return response.data
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
  const response = await apiClient.get<DashboardSummary>('/dashboard/summary')
  return response.data
}

export async function uploadResume(
  file: File,
  onProgress: (progress: number) => void,
): Promise<Resume> {
  const body = new FormData()
  body.append('file', file)

  const response = await apiClient.post<Resume>('/resumes/upload', body, {
    onUploadProgress: (event) => {
      const progress = event.progress ?? (event.total ? event.loaded / event.total : undefined)
      if (progress !== undefined) {
        onProgress(Math.min(100, Math.round(progress * 100)))
      }
    },
  })
  return response.data
}

export async function deleteResume(resumeId: string): Promise<void> {
  await apiClient.delete(`/resumes/${encodeURIComponent(resumeId)}`)
}

export async function getResumeExtraction(resumeId: string): Promise<ResumeExtraction> {
  const response = await apiClient.get<ResumeExtraction>(
    `/resumes/${encodeURIComponent(resumeId)}/extraction`,
  )
  return response.data
}

export async function getResumeSkills(resumeId: string): Promise<ResumeSkills> {
  const response = await apiClient.get<ResumeSkills>(
    `/resumes/${encodeURIComponent(resumeId)}/skills`,
  )
  return response.data
}

export async function getResumeProcessingStatus(
  resumeId: string,
): Promise<ResumeProcessingStatus> {
  const response = await apiClient.get<ResumeProcessingStatus>(
    `/resumes/${encodeURIComponent(resumeId)}/processing`,
  )
  return response.data
}

export async function createJobMatch(
  resumeId: string,
  payload: { job_description: string; job_title?: string; company?: string },
): Promise<JobMatch> {
  const response = await apiClient.post<JobMatch>(
    `/resumes/${encodeURIComponent(resumeId)}/matches`,
    payload,
  )
  return response.data
}

export async function listJobMatches(resumeId: string): Promise<JobMatch[]> {
  const response = await apiClient.get<JobMatch[]>(
    `/resumes/${encodeURIComponent(resumeId)}/matches`,
  )
  return response.data
}

export async function getJobMatch(matchId: string): Promise<JobMatch> {
  const response = await apiClient.get<JobMatch>(
    `/job-matches/${encodeURIComponent(matchId)}`,
  )
  return response.data
}

export async function deleteJobMatch(matchId: string): Promise<void> {
  await apiClient.delete(`/job-matches/${encodeURIComponent(matchId)}`)
}

export async function generateCareerRecommendations(
  resumeId: string,
  limit = 5,
): Promise<CareerRecommendationResponse> {
  const response = await apiClient.post<CareerRecommendationResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/recommendations`,
    undefined,
    { params: { limit } },
  )
  return response.data
}

export async function getCareerRecommendations(
  resumeId: string,
): Promise<CareerRecommendationResponse> {
  const response = await apiClient.get<CareerRecommendationResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/recommendations`,
  )
  return response.data
}

export async function analyzeResumeImprovement(
  resumeId: string,
): Promise<ResumeImprovementResponse> {
  const response = await apiClient.post<ResumeImprovementResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/improvement`,
  )
  return response.data
}

export async function getResumeImprovement(
  resumeId: string,
): Promise<ResumeImprovementResponse> {
  const response = await apiClient.get<ResumeImprovementResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/improvement`,
  )
  return response.data
}

export async function generateInterviewPreparation(
  resumeId: string,
  payload: InterviewPreparationRequest,
): Promise<InterviewPreparationResponse> {
  const response = await apiClient.post<InterviewPreparationResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/interview-preparation`,
    payload,
  )
  return response.data
}

export async function getInterviewPreparation(
  resumeId: string,
): Promise<InterviewPreparationResponse> {
  const response = await apiClient.get<InterviewPreparationResponse>(
    `/resumes/${encodeURIComponent(resumeId)}/interview-preparation`,
  )
  return response.data
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail
    if (typeof detail === 'string' && detail.trim()) return detail
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item) => {
          if (typeof item === 'object' && item !== null && 'msg' in item) {
            return String(item.msg)
          }
          return ''
        })
        .filter(Boolean)
      if (messages.length) return messages.join('; ')
    }
    if (!error.response) {
      return 'Unable to reach the backend. Check that the API is running and try again.'
    }
    return error.message || fallback
  }

  return error instanceof Error && error.message ? error.message : fallback
}
