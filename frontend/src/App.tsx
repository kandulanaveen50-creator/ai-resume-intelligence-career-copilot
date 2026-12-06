import { useCallback, useEffect, useRef, useState, type ChangeEvent } from 'react'
import { AlertCircle, CheckCircle2, FileText, LoaderCircle, RefreshCw, Trash2, Upload } from 'lucide-react'
import { BrowserRouter, useLocation, useNavigate } from 'react-router-dom'
import {
  deleteResume,
  getDashboardSummary,
  getApiErrorMessage,
  getResumeExtraction,
  getResumeProcessingStatus,
  getResumeSkills,
  listResumes,
  uploadResume,
  createJobMatch,
  listJobMatches,
  generateCareerRecommendations,
  getCareerRecommendations,
} from './services/resumes'
import type { CareerRecommendationResponse, DashboardSummary, JobMatch, ProcessingStatus, Resume, ResumeExtraction, ResumeProcessingStatus, ResumeSkills, SkillMatch } from './types/resume'
import { getJobMatchDisplay } from './utils/jobMatchMetadata'
import {
  applyThemePreference,
  createDefaultWorkspacePreferences,
  readWorkspacePreferences,
  saveWorkspacePreferences,
  type WorkspacePreferences,
} from './utils/workspacePreferences'
import { DashboardHome } from './components/DashboardHome'
import { DashboardLayout, type DashboardPage } from './components/DashboardLayout'
import { ResumeImprovementPage } from './components/ResumeImprovementPage'
import { InterviewPreparationPage } from './components/InterviewPreparationPage'
import { WorkspaceSettingsPage } from './components/WorkspaceSettingsPage'

const RESUME_PAGE_SIZE = 100
const PAGE_PATHS: Record<DashboardPage, string> = {
  dashboard: '/',
  resumes: '/resumes',
  analysis: '/analysis',
  'job-matching': '/job-matching',
  'skill-gaps': '/skill-gaps',
  recommendations: '/recommendations',
  improvement: '/improvement',
  interview: '/interview',
  settings: '/settings',
}
const PATH_PAGES = Object.fromEntries(
  Object.entries(PAGE_PATHS).map(([page, path]) => [path, page as DashboardPage]),
) as Record<string, DashboardPage>

interface ResumeSummary {
  processing: ResumeProcessingStatus
  skills: ResumeSkills
}

async function fetchAllResumes(): Promise<Resume[]> {
  const allResumes = new Map<string, Resume>()
  let offset = 0

  while (true) {
    const page = await listResumes(offset, RESUME_PAGE_SIZE)
    for (const resume of page) allResumes.set(resume.id, resume)
    if (page.length < RESUME_PAGE_SIZE) return [...allResumes.values()]
    offset += page.length
  }
}

function readInitialPreferences(): { value: WorkspacePreferences; error: string } {
  try {
    return { value: readWorkspacePreferences(), error: '' }
  } catch {
    return {
      value: createDefaultWorkspacePreferences(),
      error: 'Saved preferences could not be loaded. Review them and save replacements in Settings.',
    }
  }
}
const PROCESSING_STYLES: Record<ProcessingStatus, string> = {
  pending: 'bg-amber-50 text-amber-800',
  processing: 'bg-blue-50 text-blue-800',
  completed: 'bg-emerald-50 text-emerald-800',
  failed: 'bg-red-50 text-red-800',
}

function formatFileSize(sizeBytes: number): string {
  if (sizeBytes < 1024) return `${sizeBytes} B`
  if (sizeBytes < 1024 * 1024) return `${(sizeBytes / 1024).toFixed(1)} KB`
  return `${(sizeBytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatUploadDate(value: string | null): string {
  if (!value) return 'Date unavailable'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Date unavailable'
    : date.toLocaleDateString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      })
}

function groupSkills(skills: SkillMatch[]): [string, SkillMatch[]][] {
  const groups = new Map<string, SkillMatch[]>()
  for (const skill of skills) {
    const category = groups.get(skill.category) ?? []
    category.push(skill)
    groups.set(skill.category, category)
  }
  return [...groups.entries()]
}

function ExtractionDetails({ extraction }: { extraction: ResumeExtraction }) {
  if (extraction.processing_status === 'failed') {
    return (
      <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
        {extraction.error_message ?? 'Resume extraction failed.'}
      </p>
    )
  }

  if (extraction.processing_status !== 'completed') {
    return (
      <p role="status" className="text-sm text-slate-600">
        Extraction status: {extraction.processing_status}.
      </p>
    )
  }

  const skillGroups = groupSkills(extraction.skills)
  return (
    <div className="space-y-6">
      <p className="text-sm text-slate-600">
        {extraction.total_skills} technical {extraction.total_skills === 1 ? 'skill' : 'skills'} detected
        {extraction.page_count === null ? '' : ` · ${extraction.page_count} pages`}
      </p>

      <section>
        <h5 className="mb-2 text-sm font-semibold">Extracted resume text</h5>
        <pre className="max-h-96 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-sm leading-6 text-slate-700">
          {extraction.extracted_text}
        </pre>
      </section>

      <section>
        <h5 className="mb-3 text-sm font-semibold">Technical skills</h5>
        {skillGroups.length === 0 ? (
          <p className="text-sm text-slate-600">No taxonomy skills were found in this resume.</p>
        ) : (
          <div className="space-y-4">
            {skillGroups.map(([category, skills]) => (
              <div key={category}>
                <h6 className="mb-2 text-sm font-medium text-slate-700">{category}</h6>
                <ul className="grid gap-3 sm:grid-cols-2">
                  {skills.map((skill) => {
                    const evidence = skill.evidence.filter((snippet) => snippet.trim().length > 0)
                    return (
                      <li key={skill.name} className="rounded-lg border border-slate-200 p-3">
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <span className="font-medium">{skill.name}</span>
                          <span className="text-xs text-slate-500">
                            {skill.occurrences} {skill.occurrences === 1 ? 'match' : 'matches'}
                          </span>
                        </div>
                        {skill.aliases.length > 0 && (
                          <p className="mt-1 text-xs text-slate-500">
                            Matched as: {skill.aliases.join(', ')}
                          </p>
                        )}
                        <details className="mt-2 text-xs text-slate-600">
                          <summary className="cursor-pointer font-medium">Evidence</summary>
                          {evidence.length > 0 ? (
                          <ul className="mt-2 list-disc space-y-1 pl-4">
                            {evidence.map((snippet, index) => (
                              <li key={`${skill.name}-${index}`}>{snippet}</li>
                            ))}
                          </ul>
                          ) : (
                            <p className="mt-2">No evidence snippets available for this skill.</p>
                          )}
                        </details>
                      </li>
                    )
                  })}
                </ul>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}

function AppContent() {
  const { pathname } = useLocation()
  const routerNavigate = useNavigate()
  const activePage = PATH_PAGES[pathname] ?? 'dashboard'
  const [initialPreferences] = useState(readInitialPreferences)
  const [preferences, setPreferences] = useState(initialPreferences.value)
  const [preferencesError, setPreferencesError] = useState(initialPreferences.error)
  const [resumes, setResumes] = useState<Resume[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [listError, setListError] = useState('')
  const [feedback, setFeedback] = useState<{ kind: 'success' | 'error'; message: string } | null>(null)
  const [deleteFeedback, setDeleteFeedback] = useState<{ kind: 'success' | 'error'; message: string } | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [openResumeSummaryId, setOpenResumeSummaryId] = useState<string | null>(null)
  const [loadingSummaryId, setLoadingSummaryId] = useState<string | null>(null)
  const [loadingExtractionId, setLoadingExtractionId] = useState<string | null>(null)
  const [resumeSummaries, setResumeSummaries] = useState<Record<string, ResumeSummary>>({})
  const [resumeSummaryErrors, setResumeSummaryErrors] = useState<Record<string, string>>({})
  const [extractions, setExtractions] = useState<Record<string, ResumeExtraction>>({})
  const [extractionErrors, setExtractionErrors] = useState<Record<string, string>>({})
  const [matchingResumeId, setMatchingResumeId] = useState('')
  const [jobTitle, setJobTitle] = useState('')
  const [company, setCompany] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [jobMatch, setJobMatch] = useState<JobMatch | null>(null)
  const [isMatching, setIsMatching] = useState(false)
  const [matchError, setMatchError] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dashboardSummary, setDashboardSummary] = useState<DashboardSummary | null>(null)
  const [isLoadingSummary, setIsLoadingSummary] = useState(true)
  const [summaryError, setSummaryError] = useState('')
  const [pendingDelete, setPendingDelete] = useState<Resume | null>(null)
  const [analysisResumeId, setAnalysisResumeId] = useState('')
  const [gapResumeId, setGapResumeId] = useState('')
  const [savedMatches, setSavedMatches] = useState<JobMatch[]>([])
  const [isLoadingMatches, setIsLoadingMatches] = useState(false)
  const [savedMatchError, setSavedMatchError] = useState('')
  const [recommendationResumeId, setRecommendationResumeId] = useState('')
  const [recommendations, setRecommendations] = useState<CareerRecommendationResponse | null>(null)
  const [isLoadingRecommendations, setIsLoadingRecommendations] = useState(false)
  const [recommendationError, setRecommendationError] = useState('')
  const preferredResumeId = resumes.some((resume) => resume.id === preferences.defaultResumeId)
    ? preferences.defaultResumeId ?? ''
    : ''
  const defaultResumeId = preferredResumeId || resumes[0]?.id || ''

  useEffect(() => {
    applyThemePreference(preferences.theme)
    if (preferences.theme !== 'system' || typeof window.matchMedia !== 'function') return
    const colorScheme = window.matchMedia('(prefers-color-scheme: dark)')
    const updateSystemTheme = () => applyThemePreference('system')
    colorScheme.addEventListener('change', updateSystemTheme)
    return () => colorScheme.removeEventListener('change', updateSystemTheme)
  }, [preferences.theme])

  useEffect(() => {
    if (!PATH_PAGES[pathname]) routerNavigate('/', { replace: true })
  }, [pathname, routerNavigate])

  const loadDashboardSummary = useCallback(async () => {
    setIsLoadingSummary(true)
    setSummaryError('')
    try {
      setDashboardSummary(await getDashboardSummary())
    } catch (error) {
      setSummaryError(getApiErrorMessage(error, 'Could not load dashboard data.'))
    } finally {
      setIsLoadingSummary(false)
    }
  }, [])

  const loadResumes = useCallback(async () => {
    setIsLoading(true)
    setListError('')
    try {
      const result = await fetchAllResumes()
      setResumes(result)
    } catch (error) {
      setListError(getApiErrorMessage(error, 'Could not load resumes.'))
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function loadInitialResumes() {
      try {
        const result = await fetchAllResumes()
        if (active) {
          setResumes(result)
        }
      } catch (error) {
        if (active) setListError(getApiErrorMessage(error, 'Could not load resumes.'))
      } finally {
        if (active) setIsLoading(false)
      }
    }

    void loadInitialResumes()
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    void loadDashboardSummary()
  }, [loadDashboardSummary])

  useEffect(() => {
    if (activePage !== 'recommendations') return
    const resumeId = recommendationResumeId || defaultResumeId
    if (resumeId) {
      void loadPersistedCareerRecommendations(resumeId)
    }
  }, [activePage, recommendationResumeId, defaultResumeId])

  async function loadExtraction(resumeId: string) {
    setLoadingExtractionId(resumeId)
    setExtractionErrors((current) => {
      const next = { ...current }
      delete next[resumeId]
      return next
    })
    try {
      const result = await getResumeExtraction(resumeId)
      setExtractions((current) => ({ ...current, [resumeId]: result }))
    } catch (error) {
      setExtractionErrors((current) => ({
        ...current,
        [resumeId]: getApiErrorMessage(error, 'Could not load extraction details.'),
      }))
    } finally {
      setLoadingExtractionId(null)
    }
  }

  async function loadResumeSummary(resumeId: string) {
    setLoadingSummaryId(resumeId)
    setResumeSummaryErrors((current) => {
      const next = { ...current }
      delete next[resumeId]
      return next
    })
    try {
      const [processing, skills] = await Promise.all([
        getResumeProcessingStatus(resumeId),
        getResumeSkills(resumeId),
      ])
      setResumeSummaries((current) => ({ ...current, [resumeId]: { processing, skills } }))
    } catch (error) {
      setResumeSummaryErrors((current) => ({
        ...current,
        [resumeId]: getApiErrorMessage(error, 'Could not load resume summary.'),
      }))
    } finally {
      setLoadingSummaryId(null)
    }
  }

  function toggleResumeSummary(resumeId: string) {
    if (openResumeSummaryId === resumeId) {
      setOpenResumeSummaryId(null)
      return
    }
    setOpenResumeSummaryId(resumeId)
    void loadResumeSummary(resumeId)
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.currentTarget.files?.[0]
    event.currentTarget.value = ''
    if (!file) return

    if (!/\.(pdf|docx)$/i.test(file.name)) {
      setFeedback({ kind: 'error', message: 'Choose a PDF or DOCX file.' })
      return
    }

    setFeedback(null)
    setIsUploading(true)
    setUploadProgress(0)
    try {
      const resume = await uploadResume(file, setUploadProgress)
      setResumes((current) => {
        return [resume, ...current.filter((item) => item.id !== resume.id)]
      })
      setFeedback({ kind: 'success', message: `${resume.original_filename} uploaded successfully.` })
      setResumeSummaries((current) => {
        const next = { ...current }
        delete next[resume.id]
        return next
      })
      void loadDashboardSummary()
    } catch (error) {
      setFeedback({
        kind: 'error',
        message: getApiErrorMessage(error, 'The resume could not be uploaded.'),
      })
    } finally {
      setIsUploading(false)
    }
  }

  async function handleJobMatch() {
    setMatchError('')
    setJobMatch(null)
    const resumeId = matchingResumeId || defaultResumeId
    if (!resumeId) {
      setMatchError('Select an uploaded resume.')
      return
    }
    if (jobDescription.trim().length < 20) {
      setMatchError('Enter a job description of at least 20 characters.')
      return
    }
    setIsMatching(true)
    try {
      const result = await createJobMatch(resumeId, {
        job_description: jobDescription,
        job_title: jobTitle || undefined,
        company: company || undefined,
      })
      setJobMatch(result)
      void loadDashboardSummary()
    } catch (error) {
      setMatchError(getApiErrorMessage(error, 'Could not analyze the job match.'))
    } finally {
      setIsMatching(false)
    }
  }

  async function handleDelete(resume: Resume) {
    setDeletingId(resume.id)
    setFeedback(null)
    setDeleteFeedback(null)
    try {
      await deleteResume(resume.id)
      setResumes((current) => current.filter((item) => item.id !== resume.id))
      setOpenResumeSummaryId((current) => (current === resume.id ? null : current))
      setResumeSummaries((current) => {
        const next = { ...current }
        delete next[resume.id]
        return next
      })
      if (preferences.defaultResumeId === resume.id) {
        const replacement = resumes.find((item) => item.id !== resume.id)?.id ?? null
        const nextPreferences = { ...preferences, defaultResumeId: replacement }
        setPreferences(nextPreferences)
        try {
          saveWorkspacePreferences(nextPreferences)
          setPreferencesError('')
        } catch {
          setPreferencesError('The resume was deleted, but the updated default resume could not be saved in this browser.')
        }
      }
      setExtractions((current) => {
        const next = { ...current }
        delete next[resume.id]
        return next
      })
      setExtractionErrors((current) => {
        const next = { ...current }
        delete next[resume.id]
        return next
      })
      setFeedback({ kind: 'success', message: `${resume.original_filename} was deleted.` })
      setDeleteFeedback({ kind: 'success', message: `${resume.original_filename} was deleted.` })
      setPendingDelete(null)
      if (matchingResumeId === resume.id) {
        setMatchingResumeId('')
        setJobMatch(null)
      }
      if (analysisResumeId === resume.id) setAnalysisResumeId('')
      if (gapResumeId === resume.id) {
        setGapResumeId('')
        setSavedMatches([])
      }
      if (recommendationResumeId === resume.id) {
        setRecommendationResumeId('')
        setRecommendations(null)
        setRecommendationError('')
      }
      void loadDashboardSummary()
    } catch (error) {
      const message = getApiErrorMessage(error, 'The resume could not be deleted.')
      setFeedback({
        kind: 'error',
        message,
      })
      setDeleteFeedback({ kind: 'error', message })
    } finally {
      setDeletingId(null)
    }
  }

  async function loadSavedMatches(resumeId: string) {
    setGapResumeId(resumeId)
    setSavedMatches([])
    setSavedMatchError('')
    if (!resumeId) return
    setIsLoadingMatches(true)
    try {
      setSavedMatches(await listJobMatches(resumeId))
    } catch (error) {
      setSavedMatchError(getApiErrorMessage(error, 'Could not load saved job matches.'))
    } finally {
      setIsLoadingMatches(false)
    }
  }

  async function loadCareerRecommendations(resumeId: string) {
    setRecommendationResumeId(resumeId)
    setRecommendationError('')
    setRecommendations(null)
    if (!resumeId) return
    setIsLoadingRecommendations(true)
    try {
      setRecommendations(await generateCareerRecommendations(resumeId))
    } catch (error) {
      setRecommendationError(getApiErrorMessage(error, 'Could not generate career recommendations.'))
    } finally {
      setIsLoadingRecommendations(false)
    }
  }

  async function loadPersistedCareerRecommendations(resumeId: string) {
    setRecommendationResumeId(resumeId)
    setRecommendationError('')
    setRecommendations(null)
    if (!resumeId) return
    setIsLoadingRecommendations(true)
    try {
      setRecommendations(await getCareerRecommendations(resumeId))
    } catch (error) {
      if (
        typeof error === 'object'
        && error !== null
        && 'response' in error
        && typeof error.response === 'object'
        && error.response !== null
        && 'status' in error.response
        && error.response.status === 404
      ) {
        setRecommendations(null)
      } else {
        setRecommendationError(
          getApiErrorMessage(error, 'Could not load career recommendations.'),
        )
      }
    } finally {
      setIsLoadingRecommendations(false)
    }
  }

  function navigateTo(page: DashboardPage, resumeId?: string) {
    if (resumeId) {
      if (page === 'analysis') setAnalysisResumeId(resumeId)
      if (page === 'skill-gaps') {
        setGapResumeId(resumeId)
        void loadSavedMatches(resumeId)
      }
    }
    routerNavigate(PAGE_PATHS[page])
  }

  function openResumePicker() {
    routerNavigate(PAGE_PATHS.resumes)
    window.setTimeout(() => fileInputRef.current?.click(), 0)
  }

  function handlePreferencesSaved(nextPreferences: WorkspacePreferences) {
    setPreferences(nextPreferences)
    setPreferencesError('')
  }

  const selectedAnalysisResumeId = resumes.some((resume) => resume.id === analysisResumeId)
    ? analysisResumeId
    : defaultResumeId
  const selectedGapResumeId = resumes.some((resume) => resume.id === gapResumeId)
    ? gapResumeId
    : defaultResumeId
  const selectedRecommendationResumeId = resumes.some((resume) => resume.id === recommendationResumeId)
    ? recommendationResumeId
    : defaultResumeId

  return (
    <DashboardLayout activePage={activePage} onNavigate={navigateTo} onAddResume={openResumePicker}>
      {activePage === 'dashboard' && (
        <DashboardHome
          summary={dashboardSummary}
          resumes={resumes}
          isLoading={isLoadingSummary}
          error={summaryError}
          onRetry={() => void loadDashboardSummary()}
          onNavigate={navigateTo}
        />
      )}

      {activePage === 'resumes' && (
        <div className="space-y-7">
        <section
          aria-labelledby="upload-heading"
          className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7"
        >
          <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 id="upload-heading" className="text-xl font-semibold">
                Add a resume
              </h2>
              <p className="mt-1 text-sm text-slate-600">Accepted formats: PDF and DOCX.</p>
            </div>
            <label
              htmlFor="resume-file"
              className={`inline-flex cursor-pointer items-center justify-center gap-2 rounded-lg bg-indigo-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-indigo-800 focus-within:outline-none focus-within:ring-2 focus-within:ring-indigo-500 focus-within:ring-offset-2 ${
                isUploading ? 'pointer-events-none opacity-60' : ''
              }`}
            >
              {isUploading ? (
                <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
              ) : (
                <Upload aria-hidden="true" className="size-4" />
              )}
              {isUploading ? 'Uploading…' : 'Choose a file'}
              <input
                id="resume-file"
                ref={fileInputRef}
                className="sr-only"
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                disabled={isUploading}
                onChange={(event) => void handleUpload(event)}
              />
            </label>
          </div>

          {isUploading && (
            <div className="mt-5" aria-live="polite">
              <div className="mb-1 flex justify-between text-sm text-slate-600">
                <span>Uploading resume…</span>
                <span>{uploadProgress}%</span>
              </div>
              <div
                className="h-2 overflow-hidden rounded-full bg-slate-100"
                role="progressbar"
                aria-label="Upload progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={uploadProgress}
              >
                <div
                  className="h-full rounded-full bg-indigo-600 transition-all"
                  style={{ width: `${uploadProgress}%` }}
                />
              </div>
            </div>
          )}

          {feedback && (
            <p
              className={`mt-5 flex items-start gap-2 rounded-lg px-4 py-3 text-sm ${
                feedback.kind === 'success'
                  ? 'bg-emerald-50 text-emerald-800'
                  : 'bg-red-50 text-red-800'
              }`}
              role={feedback.kind === 'error' ? 'alert' : 'status'}
            >
              {feedback.kind === 'success' ? (
                <CheckCircle2 aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
              ) : (
                <AlertCircle aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
              )}
              {feedback.message}
            </p>
          )}
        </section>

        <section aria-labelledby="resume-list-heading">
          <div className="mb-4 flex items-center justify-between gap-4">
            <div>
              <h2 id="resume-list-heading" className="text-lg font-semibold">Your resumes</h2>
              <p className="mt-1 text-sm text-slate-500">
                {dashboardSummary ? `${dashboardSummary.total_resumes} uploaded` : `${resumes.length} loaded`}
              </p>
            </div>
            <button
              type="button"
              onClick={() => void loadResumes()}
              disabled={isLoading}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <RefreshCw aria-hidden="true" className={`size-4 ${isLoading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>

          {listError && (
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
              <p role="alert">{listError}</p>
              <button
                type="button"
                onClick={() => void loadResumes()}
                className="font-semibold underline underline-offset-2"
              >
                Try again
              </button>
            </div>
          )}

          {isLoading ? (
            <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-slate-600">
              <LoaderCircle aria-hidden="true" className="mx-auto mb-3 size-6 animate-spin text-indigo-700" />
              Loading resumes…
            </div>
          ) : resumes.length === 0 && !listError ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <FileText aria-hidden="true" className="mx-auto mb-3 size-8 text-slate-400" />
              <h3 className="font-semibold">No resumes yet</h3>
              <p className="mt-1 text-sm text-slate-600">
                Choose a PDF or DOCX file above to add your first resume.
              </p>
            </div>
          ) : (
            <ul className="space-y-3">
              {resumes.map((resume) => (
                <li
                  key={resume.id}
                  className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
                >
                  <div className="flex min-w-0 items-center gap-4">
                    <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-700">
                      <FileText aria-hidden="true" className="size-5" />
                    </span>
                    <div className="min-w-0">
                      <h3 className="truncate font-semibold" title={resume.original_filename}>
                        {resume.original_filename}
                      </h3>
                      <p className="mt-1 text-sm text-slate-500">
                        {resume.file_type.toUpperCase()} · {formatFileSize(resume.size_bytes)} ·{' '}
                        {formatUploadDate(resume.created_at)}
                      </p>
                      {resume.id === preferences.defaultResumeId && (
                        <span className="mt-2 inline-flex rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-800">
                          Default resume
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center justify-between gap-3 sm:justify-end">
                    <span className={`rounded-full px-3 py-1 text-xs font-medium capitalize ${PROCESSING_STYLES[resume.processing_status]}`}>
                      {resume.processing_status}
                    </span>
                    <button
                      type="button"
                      aria-expanded={openResumeSummaryId === resume.id}
                      aria-controls={`resume-summary-${resume.id}`}
                      onClick={() => toggleResumeSummary(resume.id)}
                      className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
                    >
                      {openResumeSummaryId === resume.id ? 'Hide summary' : 'View summary'}
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${resume.original_filename}`}
                      onClick={() => setPendingDelete(resume)}
                      disabled={deletingId !== null}
                      className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:border-red-300 hover:bg-red-50 hover:text-red-700 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {deletingId === resume.id ? (
                        <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
                      ) : (
                        <Trash2 aria-hidden="true" className="size-4" />
                      )}
                      Delete
                    </button>
                  </div>
                  {openResumeSummaryId === resume.id && (
                    <div
                      id={`resume-summary-${resume.id}`}
                      className="w-full border-t border-slate-200 pt-4 sm:basis-full"
                    >
                      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                        <h4 className="font-semibold">Resume summary</h4>
                        <button
                          type="button"
                          onClick={() => void loadResumeSummary(resume.id)}
                          disabled={loadingSummaryId === resume.id}
                          className="text-sm font-semibold text-indigo-700 hover:text-indigo-900 disabled:opacity-60"
                        >
                          {loadingSummaryId === resume.id ? 'Refreshing…' : 'Refresh summary'}
                        </button>
                      </div>
                      {loadingSummaryId === resume.id && (
                        <p role="status" className="text-sm text-slate-600">Loading resume summary…</p>
                      )}
                      {resumeSummaryErrors[resume.id] && (
                        <p role="alert" className="rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">{resumeSummaryErrors[resume.id]}</p>
                      )}
                      {resumeSummaries[resume.id] && (
                        <div className="space-y-3">
                          {resumeSummaries[resume.id].processing.error_message && (
                            <p role={resumeSummaries[resume.id].processing.processing_status === 'failed' ? 'alert' : 'status'} className="text-sm text-slate-600">
                              {resumeSummaries[resume.id].processing.error_message}
                            </p>
                          )}
                          <p className="text-sm text-slate-600">
                            Processing status: {resumeSummaries[resume.id].processing.processing_status}
                          </p>
                          <p className="text-sm text-slate-600">
                            {resumeSummaries[resume.id].skills.total_skills} technical {resumeSummaries[resume.id].skills.total_skills === 1 ? 'skill' : 'skills'} detected
                            {resumeSummaries[resume.id].processing.page_count === null ? '' : ` · ${resumeSummaries[resume.id].processing.page_count} pages`}
                          </p>
                          {resumeSummaries[resume.id].processing.updated_at && (
                            <p className="text-sm text-slate-500">
                              Last analyzed: {formatUploadDate(resumeSummaries[resume.id].processing.updated_at)}
                            </p>
                          )}
                          <button
                            type="button"
                            onClick={() => navigateTo('analysis', resume.id)}
                            className="text-sm font-semibold text-indigo-700 hover:text-indigo-900"
                          >
                            View extracted content
                          </button>
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
        </div>
      )}

      {activePage === 'job-matching' && (
        <section aria-labelledby="job-match-heading" className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <h2 id="job-match-heading" className="text-xl font-semibold">Job matching</h2>
          <p className="mt-1 text-sm text-slate-600">Compare one uploaded resume with a job description.</p>
          <div className="mt-5 grid gap-4 md:grid-cols-3">
            <label className="text-sm font-medium text-slate-700">
              Resume
              <select
                aria-label="Select a resume"
                  value={matchingResumeId || defaultResumeId}
                onChange={(event) => setMatchingResumeId(event.target.value)}
                className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="">Choose a resume</option>
                {resumes.map((resume) => (
                  <option key={resume.id} value={resume.id}>
                    {resume.original_filename}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-sm font-medium text-slate-700">
              Job title (optional)
              <input list="preferred-job-roles" value={jobTitle} onChange={(event) => setJobTitle(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2" />
              <datalist id="preferred-job-roles">
                {preferences.job.preferredRoles.map((role) => <option key={role} value={role} />)}
              </datalist>
            </label>
            <label className="text-sm font-medium text-slate-700">
              Company (optional)
              <input value={company} onChange={(event) => setCompany(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2" />
            </label>
          </div>
          <label className="mt-4 block text-sm font-medium text-slate-700">
            Job description
            <textarea
              aria-label="Job description"
              value={jobDescription}
              onChange={(event) => setJobDescription(event.target.value)}
              rows={8}
              maxLength={20000}
              placeholder="Paste the required and preferred qualifications..."
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3"
            />
          </label>
          <button
            type="button"
            onClick={() => void handleJobMatch()}
            disabled={isMatching}
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-indigo-700 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
          >
            {isMatching && <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />}
            {isMatching ? 'Analyzing…' : 'Analyze Job Match'}
          </button>
          {matchError && (
            <p role="alert" className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
              {matchError}
              <button type="button" onClick={() => void handleJobMatch()} className="ml-3 font-semibold underline">Try again</button>
            </p>
          )}
          {jobMatch && (
            <div className="mt-6 space-y-5 border-t border-slate-200 pt-6">
              <div className="grid gap-3 sm:grid-cols-4">
                {[
                  ['Compatibility', jobMatch.final_compatibility_score],
                  ['Skill coverage', jobMatch.skill_coverage_score],
                  ['TF-IDF', jobMatch.tfidf_score],
                  ['Semantic', jobMatch.semantic_score],
                ].map(([label, value]) => (
                  <div key={String(label)} className="rounded-lg bg-slate-50 p-4">
                    <p className="text-xs font-medium uppercase text-slate-500">{label}</p>
                    <p className="mt-1 text-2xl font-semibold">{typeof value === 'number' ? `${value.toFixed(1)}%` : 'Unavailable'}</p>
                  </div>
                ))}
              </div>
              {jobMatch.semantic_status !== 'available' && (
                <p role="status" className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-900">
                  Semantic model status: {jobMatch.semantic_status}. {jobMatch.semantic_error ?? 'Semantic scoring is unavailable.'}
                </p>
              )}
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <h3 className="font-semibold">Matched skills</h3>
                  {jobMatch.matched_skills.length ? (
                    <ul className="mt-2 list-disc pl-5 text-sm">{jobMatch.matched_skills.map((skill) => <li key={skill.name}>{skill.name}</li>)}</ul>
                  ) : <p className="mt-2 text-sm text-slate-600">No matched taxonomy skills found.</p>}
                </div>
                <div>
                  <h3 className="font-semibold">Missing required skills</h3>
                  {jobMatch.missing_required_skills.length ? (
                    <ul className="mt-2 list-disc pl-5 text-sm">{jobMatch.missing_required_skills.map((skill) => <li key={skill.name}>{skill.name}</li>)}</ul>
                  ) : <p className="mt-2 text-sm text-slate-600">None identified as explicitly required.</p>}
                </div>
              </div>
              {jobMatch.missing_preferred_skills.length > 0 && (
                <div><h3 className="font-semibold">Missing preferred skills</h3><ul className="mt-2 list-disc pl-5 text-sm">{jobMatch.missing_preferred_skills.map((skill) => <li key={skill.name}>{skill.name}</li>)}</ul></div>
              )}
              {jobMatch.missing_keywords.length > 0 && (
                <details className="text-sm"><summary className="cursor-pointer font-semibold">Job keywords absent from the resume</summary><p className="mt-2 break-words text-slate-600">{jobMatch.missing_keywords.slice(0, 50).join(', ')}</p></details>
              )}
              <div>
                <h3 className="font-semibold">Recommendations</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{jobMatch.recommendations.map((recommendation) => <li key={recommendation}>{recommendation}</li>)}</ul>
              </div>
              <details className="text-sm">
                <summary className="cursor-pointer font-semibold">Score breakdown and method</summary>
                <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-slate-50 p-4 text-xs text-slate-700">{JSON.stringify(jobMatch.score_explanation, null, 2)}</pre>
              </details>
            </div>
          )}
        </section>
      )}

      {activePage === 'analysis' && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <label className="block w-full text-sm font-medium text-slate-700 sm:max-w-md">
              Resume to analyze
              <select
                aria-label="Resume to analyze"
                value={selectedAnalysisResumeId}
                onChange={(event) => setAnalysisResumeId(event.target.value)}
                className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
              >
                {resumes.length === 0 && <option value="">No resumes available</option>}
                {resumes.map((resume) => (
                  <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
                ))}
              </select>
            </label>
            <button
              type="button"
              disabled={resumes.length === 0 || loadingExtractionId === selectedAnalysisResumeId}
              onClick={() => {
                if (selectedAnalysisResumeId) void loadExtraction(selectedAnalysisResumeId)
              }}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
            >
              {loadingExtractionId === selectedAnalysisResumeId ? 'Analyzing…' : 'Analyze Resume'}
            </button>
          </div>
          {resumes.length === 0 ? (
            <p className="mt-6 rounded-lg bg-slate-50 p-5 text-sm text-slate-600">
              Upload a resume first to view its extracted content and detected skills.
            </p>
          ) : (
            <div className="mt-6 border-t border-slate-100 pt-5">
              {selectedAnalysisResumeId && extractionErrors[selectedAnalysisResumeId] && (
                <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 p-4 text-sm text-red-800">
                  <span>{extractionErrors[selectedAnalysisResumeId]}</span>
                  <button
                    type="button"
                    onClick={() => void loadExtraction(selectedAnalysisResumeId)}
                    className="font-semibold underline"
                  >
                    Try again
                  </button>
                </div>
              )}
              {selectedAnalysisResumeId && extractions[selectedAnalysisResumeId] ? (
                <ExtractionDetails extraction={extractions[selectedAnalysisResumeId]} />
              ) : (
                <p className="text-sm text-slate-500">
                  Select Analyze resume to load the persisted extraction and taxonomy results.
                </p>
              )}
            </div>
          )}
        </section>
      )}

      {activePage === 'skill-gaps' && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
            <label className="block w-full text-sm font-medium text-slate-700 sm:max-w-md">
              Resume
              <select
                aria-label="Resume for skill gaps"
                value={selectedGapResumeId}
                onChange={(event) => setGapResumeId(event.target.value)}
                className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
              >
                {resumes.length === 0 && <option value="">No resumes available</option>}
                {resumes.map((resume) => (
                  <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
                ))}
              </select>
            </label>
            <button
              type="button"
              disabled={resumes.length === 0 || isLoadingMatches}
              onClick={() => void loadSavedMatches(selectedGapResumeId)}
              className="rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
            >
              {isLoadingMatches ? 'Loading…' : 'Load saved analyses'}
            </button>
          </div>
          {savedMatchError && (
            <p role="alert" className="mt-5 rounded-lg bg-red-50 p-4 text-sm text-red-800">
              {savedMatchError}
              <button type="button" onClick={() => void loadSavedMatches(gapResumeId)} className="ml-3 font-semibold underline">
                Try again
              </button>
            </p>
          )}
          {!isLoadingMatches && !savedMatchError && savedMatches.length === 0 && (
            <div className="mt-6 rounded-lg bg-slate-50 p-6 text-center">
              <p className="text-sm font-medium text-slate-700">No saved job analyses for this resume.</p>
              <button type="button" onClick={() => navigateTo('job-matching')} className="mt-3 text-sm font-semibold text-indigo-700">
                Analyze a job description
              </button>
            </div>
          )}
          {isLoadingMatches && <p role="status" className="mt-6 text-sm text-slate-500">Loading saved analyses…</p>}
          {savedMatches.length > 0 && (
            <ul className="mt-6 space-y-3">
              {savedMatches.map((match) => (
                <li key={match.id} className="rounded-lg border border-slate-200 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      {(() => {
                        const display = getJobMatchDisplay(
                          match.job_title,
                          match.company,
                          match.created_at,
                        )
                        return (
                          <>
                            <h3 className="font-semibold">{display.title}</h3>
                          </>
                        )
                      })()}
                    </div>
                    <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-semibold text-indigo-800">
                      {match.final_compatibility_score.toFixed(1)}% compatibility
                    </span>
                  </div>
                  <div className="mt-4 grid gap-4 sm:grid-cols-2">
                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Missing required skills</h4>
                      <p className="mt-1 text-sm text-slate-700">
                        {match.missing_required_skills.length
                          ? match.missing_required_skills.map((skill) => skill.name).join(', ')
                          : 'None identified'}
                      </p>
                    </div>
                    <div>
                      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Missing preferred skills</h4>
                      <p className="mt-1 text-sm text-slate-700">
                        {match.missing_preferred_skills.length
                          ? match.missing_preferred_skills.map((skill) => skill.name).join(', ')
                          : 'None identified'}
                      </p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {activePage === 'recommendations' && (
        <section className="space-y-5">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
              <label className="block w-full text-sm font-medium text-slate-700 sm:max-w-md">
                Resume
                <select
                  aria-label="Resume for career recommendations"
                  value={selectedRecommendationResumeId}
                  onChange={(event) => void loadPersistedCareerRecommendations(event.target.value)}
                  className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
                >
                  {resumes.length === 0 && <option value="">No resumes available</option>}
                  {resumes.map((resume) => (
                    <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                disabled={resumes.length === 0 || isLoadingRecommendations}
                onClick={() => void loadCareerRecommendations(selectedRecommendationResumeId)}
                className="rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
              >
                {isLoadingRecommendations ? 'Analyzing…' : recommendations ? 'Refresh recommendations' : 'Generate recommendations'}
              </button>
            </div>
          </div>

          {recommendationError && (
            <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
              <p>{recommendationError}</p>
              <button
                type="button"
                onClick={() => void loadPersistedCareerRecommendations(
                  selectedRecommendationResumeId,
                )}
                className="font-semibold underline"
              >
                Try again
              </button>
            </div>
          )}
          {isLoadingRecommendations && (
            <p role="status" className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
              <LoaderCircle aria-hidden="true" className="mx-auto mb-3 size-6 animate-spin text-indigo-700" />
              Generating career recommendations…
            </p>
          )}
          {!isLoadingRecommendations && !recommendationError && !recommendations && resumes.length > 0 && (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <h3 className="font-semibold">No career recommendations generated yet</h3>
              <p className="mt-2 text-sm text-slate-600">
                Generate recommendations using the selected resume.
              </p>
            </div>
          )}
          {!isLoadingRecommendations && resumes.length === 0 && (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <h3 className="font-semibold">Upload a resume first</h3>
              <p className="mt-2 text-sm text-slate-600">
                Career recommendations require a resume with completed text extraction.
              </p>
            </div>
          )}
          {!isLoadingRecommendations && !recommendationError && recommendations && recommendations.recommendations.length === 0 && (
            <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
              <h3 className="font-semibold">No explainable career matches found</h3>
              <p className="mt-2 text-sm text-slate-600">
                The resume did not demonstrate enough overlap with the supported role mappings.
              </p>
            </div>
          )}
          {!isLoadingRecommendations && recommendations && recommendations.recommendations.length > 0 && (
            <div className="space-y-4">
              {recommendations.recommendations.map((recommendation) => (
                <article key={recommendation.role_title} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h3 className="text-lg font-semibold text-slate-900">{recommendation.role_title}</h3>
                      <p className="mt-1 text-sm text-slate-500">
                        Explainable compatibility, not a hiring probability
                      </p>
                    </div>
                    <span className="rounded-full bg-indigo-50 px-3 py-2 text-sm font-semibold text-indigo-800">
                      {recommendation.compatibility_score.toFixed(1)}%
                    </span>
                  </div>

                  <div className="mt-5 grid gap-4 md:grid-cols-2">
                    <div>
                      <h4 className="text-sm font-semibold">Matching skills</h4>
                      {recommendation.matching_skills.length > 0 ? (
                        <ul className="mt-2 flex flex-wrap gap-2">
                          {recommendation.matching_skills.map((skill) => (
                            <li key={skill} className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">{skill}</li>
                          ))}
                        </ul>
                      ) : <p className="mt-2 text-sm text-slate-500">No matching skills detected.</p>}
                    </div>
                    <div>
                      <h4 className="text-sm font-semibold">Skills to improve</h4>
                      {recommendation.skills_to_improve.length > 0 ? (
                        <ul className="mt-2 flex flex-wrap gap-2">
                          {recommendation.skills_to_improve.map((skill) => (
                            <li key={skill} className="rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800">{skill}</li>
                          ))}
                        </ul>
                      ) : <p className="mt-2 text-sm text-slate-500">No additional role skills identified.</p>}
                    </div>
                  </div>

                  {recommendation.relevant_projects.length > 0 && (
                    <div className="mt-5">
                      <h4 className="text-sm font-semibold">Relevant resume evidence</h4>
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
                        {recommendation.relevant_projects.map((project) => <li key={project}>{project}</li>)}
                      </ul>
                    </div>
                  )}

                  <div className="mt-5">
                    <h4 className="text-sm font-semibold">Why this role fits</h4>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
                      {recommendation.reasons.map((reason) => <li key={reason}>{reason}</li>)}
                    </ul>
                  </div>

                  {recommendation.learning_roadmap.length > 0 && (
                    <details className="mt-5 rounded-lg border border-slate-200 p-4 text-sm">
                      <summary className="cursor-pointer font-semibold">Learning roadmap</summary>
                      <ol className="mt-3 space-y-3">
                        {recommendation.learning_roadmap.map((item) => (
                          <li key={`${item.skill}-${item.learning_order}`} className="rounded-lg bg-slate-50 p-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <p className="font-semibold">{item.learning_order}. {item.skill}</p>
                              <span className="text-xs text-slate-500">{item.priority} priority</span>
                            </div>
                            <p className="mt-1 text-slate-600">{item.why_it_matters}</p>
                            <p className="mt-1 text-slate-700"><span className="font-medium">Project:</span> {item.project_idea}</p>
                          </li>
                        ))}
                      </ol>
                    </details>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      {activePage === 'improvement' && (
        <ResumeImprovementPage resumes={resumes} defaultResumeId={defaultResumeId} />
      )}
      {activePage === 'interview' && (
        <InterviewPreparationPage resumes={resumes} defaultResumeId={defaultResumeId} />
      )}

      {activePage === 'settings' && (
        <WorkspaceSettingsPage
          resumes={resumes}
          preferences={preferences}
          preferencesError={preferencesError}
          deleteFeedback={deleteFeedback}
          onPreferencesSaved={handlePreferencesSaved}
          onDeleteResume={setPendingDelete}
          onNavigateToDashboard={() => navigateTo('dashboard')}
        />
      )}

      {pendingDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4">
          <section
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-resume-title"
            aria-describedby="delete-resume-description"
            className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl"
          >
            <h2 id="delete-resume-title" className="text-lg font-semibold">Delete this resume?</h2>
            <p id="delete-resume-description" className="mt-2 text-sm leading-6 text-slate-600">
              {pendingDelete.original_filename}, its extracted data, and its saved analyses will be removed from the active application storage. Retention in backups or external systems is not verified.
            </p>
            {feedback?.kind === 'error' && <p role="alert" className="mt-3 text-sm text-red-700">{feedback.message}</p>}
            <div className="mt-6 flex justify-end gap-3">
              <button type="button" onClick={() => setPendingDelete(null)} disabled={deletingId !== null} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50">
                Cancel
              </button>
              <button type="button" onClick={() => void handleDelete(pendingDelete)} disabled={deletingId !== null} className="rounded-lg bg-red-700 px-4 py-2 text-sm font-semibold text-white hover:bg-red-800 disabled:opacity-60">
                {deletingId ? 'Deleting…' : 'Delete resume'}
              </button>
            </div>
          </section>
        </div>
      )}
    </DashboardLayout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}
