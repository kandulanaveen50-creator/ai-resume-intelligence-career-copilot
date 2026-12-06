import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AxiosError, AxiosHeaders } from 'axios'
import type { CareerRecommendationResponse, DashboardSummary, JobMatch, Resume, ResumeExtraction, ResumeProcessingStatus, ResumeSkills } from './types/resume'
import App from './App'
import { getJobMatchDisplay } from './utils/jobMatchMetadata'
import {
  createDefaultWorkspacePreferences,
  PREFERENCES_STORAGE_KEY,
} from './utils/workspacePreferences'
import {
  deleteResume,
  getDashboardSummary,
  getResumeExtraction,
  getResumeProcessingStatus,
  getResumeSkills,
  listResumes,
  listJobMatches,
  uploadResume,
  createJobMatch,
  generateCareerRecommendations,
  getCareerRecommendations,
  getResumeImprovement,
  getInterviewPreparation,
} from './services/resumes'

vi.mock('./services/resumes', async (importOriginal) => ({
  ...await importOriginal<typeof import('./services/resumes')>(),
  deleteResume: vi.fn(),
  getDashboardSummary: vi.fn(),
  createJobMatch: vi.fn(),
  getResumeExtraction: vi.fn(),
  getResumeProcessingStatus: vi.fn(),
  getResumeSkills: vi.fn(),
  listResumes: vi.fn(),
  listJobMatches: vi.fn(),
  uploadResume: vi.fn(),
  generateCareerRecommendations: vi.fn(),
  getCareerRecommendations: vi.fn(),
  getResumeImprovement: vi.fn(),
  getInterviewPreparation: vi.fn(),
}))

const mockedListResumes = vi.mocked(listResumes)
const mockedUploadResume = vi.mocked(uploadResume)
const mockedDeleteResume = vi.mocked(deleteResume)
const mockedGetResumeExtraction = vi.mocked(getResumeExtraction)
const mockedGetResumeProcessingStatus = vi.mocked(getResumeProcessingStatus)
const mockedGetResumeSkills = vi.mocked(getResumeSkills)
const mockedCreateJobMatch = vi.mocked(createJobMatch)
const mockedGetDashboardSummary = vi.mocked(getDashboardSummary)
const mockedListJobMatches = vi.mocked(listJobMatches)
const mockedGenerateCareerRecommendations = vi.mocked(generateCareerRecommendations)
const mockedGetCareerRecommendations = vi.mocked(getCareerRecommendations)
const mockedGetResumeImprovement = vi.mocked(getResumeImprovement)
const mockedGetInterviewPreparation = vi.mocked(getInterviewPreparation)

const emptySummary: DashboardSummary = {
  total_resumes: 0,
  processing_counts: {},
  latest_resume: null,
  latest_resume_skills: [],
  recent_job_matches: [],
}

const existingResume: Resume = {
  id: 'resume-existing',
  original_filename: 'existing.pdf',
  file_type: 'pdf',
  mime_type: 'application/pdf',
  size_bytes: 2048,
  status: 'uploaded',
  processing_status: 'completed',
  processing_error: null,
  created_at: '2026-12-04T10:00:00Z',
  updated_at: '2026-12-04T10:00:00Z',
}

const uploadedResume: Resume = {
  ...existingResume,
  id: 'resume-new',
  original_filename: 'new-resume.docx',
  file_type: 'docx',
  mime_type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  size_bytes: 4096,
}

const existingExtraction: ResumeExtraction = {
  resume_id: existingResume.id,
  processing_status: 'completed',
  extracted_text: 'Python and Machine Learning project experience.',
  normalized_text: 'Python and Machine Learning project experience.',
  page_count: 1,
  extraction_metadata: { extractor: 'PyMuPDF' },
  skills: [
    {
      name: 'Python',
      category: 'Programming Languages',
      aliases: [],
      occurrences: 1,
      evidence: ['Python project experience'],
    },
    {
      name: 'Machine Learning',
      category: 'AI and Machine Learning',
      aliases: [],
      occurrences: 1,
      evidence: ['Machine Learning project experience'],
    },
  ],
  total_skills: 2,
  error_code: null,
  error_message: null,
  created_at: '2026-12-04T10:00:00Z',
  updated_at: '2026-12-04T10:00:00Z',
}
const existingProcessing: ResumeProcessingStatus = {
  resume_id: existingResume.id,
  processing_status: 'completed',
  error_code: null,
  error_message: null,
  page_count: 1,
  extraction_metadata: {},
  created_at: existingResume.created_at,
  updated_at: existingResume.updated_at,
}
const existingSkills: ResumeSkills = {
  resume_id: existingResume.id,
  processing_status: 'completed',
  skills: existingExtraction.skills,
  total_skills: existingExtraction.total_skills,
  error_code: null,
  error_message: null,
}

describe('resume workspace', () => {
  it('formats all job metadata combinations for dashboard display', () => {
    const createdAt = '2024-01-15T12:00:00Z'
    const formattedDate = new Date(createdAt).toLocaleDateString(undefined, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    })
    expect(getJobMatchDisplay('Senior Python Developer', 'Example Corp', createdAt)).toEqual({
      title: 'Senior Python Developer – Example Corp',
    })
    expect(getJobMatchDisplay('Backend Engineer', null, createdAt)).toEqual({
      title: 'Backend Engineer',
    })
    expect(getJobMatchDisplay(null, 'Example Corp', createdAt)).toEqual({
      title: 'Example Corp',
    })
    expect(getJobMatchDisplay(null, null, createdAt)).toEqual({
      title: `Job Match – ${formattedDate}`,
    })
  })
  function openPage(label: string) {
    fireEvent.click(screen.getAllByRole('button', { name: label })[0])
  }

  beforeEach(() => {
    vi.clearAllMocks()
    window.history.replaceState({}, '', '/')
    window.localStorage.clear()
    delete document.documentElement.dataset.theme
    delete document.documentElement.dataset.themePreference
    mockedListResumes.mockResolvedValue([])
    mockedUploadResume.mockResolvedValue(uploadedResume)
    mockedDeleteResume.mockResolvedValue()
    mockedGetResumeExtraction.mockResolvedValue(existingExtraction)
    mockedGetResumeProcessingStatus.mockResolvedValue(existingProcessing)
    mockedGetResumeSkills.mockResolvedValue(existingSkills)
    mockedGetDashboardSummary.mockResolvedValue(emptySummary)
    mockedListJobMatches.mockResolvedValue([])
    mockedGetCareerRecommendations.mockRejectedValue(
      Object.assign(new Error('Not found'), { response: { status: 404 } }),
    )
    mockedGetResumeImprovement.mockRejectedValue(
      new AxiosError('Not found', undefined, undefined, undefined, {
        status: 404,
        statusText: 'Not Found',
        headers: {},
        config: { headers: new AxiosHeaders() },
        data: { detail: 'Not generated' },
      }),
    )
    mockedGetInterviewPreparation.mockRejectedValue(
      new AxiosError('Not found', undefined, undefined, undefined, {
        status: 404,
        statusText: 'Not Found',
        headers: {},
        config: { headers: new AxiosHeaders() },
        data: { detail: 'Not generated' },
      }),
    )
  })

  it('shows dashboard counts and skills from the summary API', async () => {
    mockedListResumes.mockResolvedValue([existingResume])
    mockedGetDashboardSummary.mockResolvedValue({
      total_resumes: 1,
      processing_counts: { completed: 1 },
      latest_resume: existingResume,
      latest_resume_skills: [existingExtraction.skills[0]],
      recent_job_matches: [],
    })

    render(<App />)

    expect(await screen.findByText('All resumes saved in this workspace')).toBeInTheDocument()
    expect(screen.getByText('existing.pdf')).toBeInTheDocument()
    expect(screen.getByText('Python')).toBeInTheDocument()
    expect(mockedGetDashboardSummary).toHaveBeenCalledOnce()
  })

  it('shows an empty dashboard and retries summary failures', async () => {
    mockedGetDashboardSummary.mockRejectedValueOnce(new Error('Summary is unavailable.'))
    mockedGetDashboardSummary.mockResolvedValueOnce(emptySummary)
    const user = userEvent.setup()

    render(<App />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Summary is unavailable.')
    await user.click(screen.getByRole('button', { name: 'Retry' }))
    expect(await screen.findByText('Your workspace is ready')).toBeInTheDocument()
  })

  it('loads and displays resumes returned by the API', async () => {
    mockedListResumes.mockResolvedValue([existingResume])

    render(<App />)
    openPage('My Resumes')

    expect(window.location.pathname).toBe('/resumes')
    expect(screen.getAllByRole('button', { name: 'My Resumes' }).some(
      (button) => button.getAttribute('aria-current') === 'page',
    )).toBe(true)
    expect(await screen.findByRole('heading', { name: 'existing.pdf' })).toBeInTheDocument()
    expect(mockedListResumes).toHaveBeenCalledWith(0, 100)
  })

  it('refreshes the resume management list from the API', async () => {
    const user = userEvent.setup()
    mockedListResumes
      .mockResolvedValueOnce([existingResume])
      .mockResolvedValueOnce([uploadedResume])

    render(<App />)
    openPage('My Resumes')
    expect(await screen.findByRole('heading', { name: 'existing.pdf' })).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Refresh' }))

    expect(await screen.findByRole('heading', { name: 'new-resume.docx' })).toBeInTheDocument()
    expect(mockedListResumes).toHaveBeenNthCalledWith(2, 0, 100)
  })

  it('shows a compact resume summary without exposing full analysis in My Resumes', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])

    render(<App />)
    openPage('My Resumes')

    await user.click(await screen.findByRole('button', { name: 'View summary' }))

    expect(await screen.findByText('Processing status: completed')).toBeInTheDocument()
    expect(screen.getByText('2 technical skills detected · 1 pages')).toBeInTheDocument()
    expect(screen.getByText(/Last analyzed:/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'View extracted content' })).toBeInTheDocument()
    expect(screen.queryByText(existingExtraction.extracted_text ?? '')).not.toBeInTheDocument()
    expect(screen.queryByText('Technical skills')).not.toBeInTheDocument()
    expect(mockedGetResumeExtraction).not.toHaveBeenCalled()
    expect(mockedGetResumeSkills).toHaveBeenCalledWith(existingResume.id)
  })

  it('opens selected resume analysis only after requesting it', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])

    render(<App />)
    openPage('My Resumes')
    await user.click(await screen.findByRole('button', { name: 'View summary' }))
    await user.click(screen.getByRole('button', { name: 'View extracted content' }))

    expect(window.location.pathname).toBe('/analysis')
    expect(screen.getByRole('combobox', { name: 'Resume to analyze' })).toHaveValue(existingResume.id)
    expect(screen.queryByText(existingExtraction.extracted_text ?? '')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))

    expect(await screen.findByText(existingExtraction.extracted_text ?? '')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Programming Languages' })).toBeInTheDocument()
    expect(screen.getByText('Python project experience')).toBeInTheDocument()
    expect(screen.getAllByText('1 match')).toHaveLength(2)
    expect(mockedGetResumeExtraction).toHaveBeenCalledExactlyOnceWith(existingResume.id)
  })

  it('uses the selected resume ID when analysis switches resumes', async () => {
    const user = userEvent.setup()
    const secondResume: Resume = {
      ...existingResume,
      id: 'resume-second',
      original_filename: 'second.pdf',
    }
    const secondExtraction: ResumeExtraction = {
      ...existingExtraction,
      resume_id: secondResume.id,
      extracted_text: 'Java and SQL project details.',
      skills: [{
        name: 'Java',
        category: 'Programming Languages',
        aliases: [],
        occurrences: 2,
        evidence: ['Java project details'],
      }],
      total_skills: 1,
    }
    mockedListResumes.mockResolvedValue([existingResume, secondResume])
    mockedGetResumeExtraction
      .mockResolvedValueOnce(existingExtraction)
      .mockResolvedValueOnce(secondExtraction)

    render(<App />)
    openPage('Resume Analysis')
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))
    expect(await screen.findByText(existingExtraction.extracted_text ?? '')).toBeInTheDocument()

    await user.selectOptions(screen.getByRole('combobox', { name: 'Resume to analyze' }), secondResume.id)
    expect(screen.queryByText(existingExtraction.extracted_text ?? '')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))
    expect(await screen.findByText('Java and SQL project details.')).toBeInTheDocument()
    expect(mockedGetResumeExtraction).toHaveBeenNthCalledWith(1, existingResume.id)
    expect(mockedGetResumeExtraction).toHaveBeenNthCalledWith(2, secondResume.id)
  })

  it('uses the stored default resume in Resume Analysis', async () => {
    const user = userEvent.setup()
    const preferences = {
      ...createDefaultWorkspacePreferences(),
      defaultResumeId: uploadedResume.id,
    }
    window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(preferences))
    mockedListResumes.mockResolvedValue([existingResume, uploadedResume])
    mockedGetResumeExtraction.mockResolvedValue({
      ...existingExtraction,
      resume_id: uploadedResume.id,
    })
    window.history.replaceState({}, '', '/analysis')
    render(<App />)

    expect(await screen.findByRole('combobox', { name: 'Resume to analyze' })).toHaveValue(uploadedResume.id)
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))
    await screen.findByText(existingExtraction.extracted_text ?? '')
    expect(mockedGetResumeExtraction).toHaveBeenCalledExactlyOnceWith(uploadedResume.id)
  })

  it('offers locally saved preferred roles as Job Matching title suggestions', async () => {
    const preferences = {
      ...createDefaultWorkspacePreferences(),
      job: {
        ...createDefaultWorkspacePreferences().job,
        preferredRoles: ['Data Analyst'],
      },
    }
    window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(preferences))
    render(<App />)
    openPage('Job Matching')

    expect(screen.getByLabelText('Job title (optional)')).toHaveAttribute('list', 'preferred-job-roles')
    expect(document.querySelector('#preferred-job-roles option[value="Data Analyst"]')).not.toBeNull()
  })

  it('shows an analysis empty state on a direct route with no resumes', async () => {
    window.history.replaceState({}, '', '/analysis')
    render(<App />)

    expect(await screen.findByText('Upload a resume first to view its extracted content and detected skills.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Analyze Resume' })).toBeDisabled()
  })

  it('shows analysis API errors and retries with the selected resume ID', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    mockedGetResumeExtraction
      .mockRejectedValueOnce(new Error('Extraction could not be loaded.'))
      .mockResolvedValueOnce(existingExtraction)
    render(<App />)
    openPage('Resume Analysis')

    await user.click(await screen.findByRole('button', { name: 'Analyze Resume' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Extraction could not be loaded.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(existingExtraction.extracted_text ?? '')).toBeInTheDocument()
    expect(mockedGetResumeExtraction).toHaveBeenNthCalledWith(1, existingResume.id)
    expect(mockedGetResumeExtraction).toHaveBeenNthCalledWith(2, existingResume.id)
  })

  it('supports direct Settings routing and returns to Dashboard', async () => {
    const user = userEvent.setup()
    window.history.replaceState({}, '', '/settings')
    render(<App />)

    expect(await screen.findByText(/Profile and job preferences are stored only in this browser/)).toBeInTheDocument()
    expect(screen.queryByText('Coming soon')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Back to Dashboard' }))
    expect(window.location.pathname).toBe('/')
    expect(await screen.findByText('Your workspace is ready')).toBeInTheDocument()
  })

  it('restores a saved appearance preference when the app is refreshed', async () => {
    const preferences = {
      ...createDefaultWorkspacePreferences(),
      theme: 'dark' as const,
    }
    window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(preferences))
    render(<App />)

    await waitFor(() => expect(document.documentElement.dataset.theme).toBe('dark'))
  })

  it('updates the stored default resume when that resume is deleted', async () => {
    const user = userEvent.setup()
    const preferences = {
      ...createDefaultWorkspacePreferences(),
      defaultResumeId: existingResume.id,
    }
    window.localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(preferences))
    mockedListResumes.mockResolvedValue([existingResume, uploadedResume])
    render(<App />)
    openPage('Settings')

    const deleteButtons = await screen.findAllByRole('button', { name: 'Delete resume' })
    await user.click(deleteButtons[0])
    const dialog = screen.getByRole('alertdialog')
    await user.click(within(dialog).getByRole('button', { name: 'Delete resume' }))

    await waitFor(() => {
      expect(screen.getByRole('combobox', { name: 'Default resume' })).toHaveValue(uploadedResume.id)
    })
    expect(await screen.findByRole('status')).toHaveTextContent('existing.pdf was deleted.')
    expect(
      JSON.parse(window.localStorage.getItem(PREFERENCES_STORAGE_KEY) ?? '{}').defaultResumeId,
    ).toBe(uploadedResume.id)
    expect(mockedDeleteResume).toHaveBeenCalledWith(existingResume.id)
  })

  it('shows summary loading and errors without rendering full extraction data', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    mockedGetResumeSkills.mockRejectedValue(new Error('Skill summary is unavailable.'))

    render(<App />)
    openPage('My Resumes')

    await user.click(await screen.findByRole('button', { name: 'View summary' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Skill summary is unavailable.')
    expect(screen.queryByText(existingExtraction.extracted_text ?? '')).not.toBeInTheDocument()
    expect(mockedGetResumeExtraction).not.toHaveBeenCalled()
  })

  it('shows loading and empty states', async () => {
    let finishLoading!: (resumes: Resume[]) => void
    mockedListResumes.mockReturnValue(
      new Promise((resolve) => {
        finishLoading = resolve
      }),
    )

    render(<App />)
    openPage('My Resumes')

    expect(screen.getByText('Loading resumes…')).toBeInTheDocument()
    finishLoading([])
    expect(await screen.findByText('No resumes yet')).toBeInTheDocument()
  })

  it('uploads a file, displays progress and removes it through the API', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    let finishUpload!: (resume: Resume) => void
    mockedUploadResume.mockImplementation(async (_file, onProgress) => {
      onProgress(67)
      return new Promise((resolve) => {
        finishUpload = resolve
      })
    })

    render(<App />)
    openPage('My Resumes')

    const file = new File(['%PDF-1.4 test'], 'new-resume.pdf', { type: 'application/pdf' })
    await user.upload(screen.getByLabelText('Choose a file', { selector: 'input' }), file)

    expect(await screen.findByRole('progressbar')).toHaveAttribute('aria-valuenow', '67')
    finishUpload(uploadedResume)
    expect(await screen.findByText('new-resume.docx uploaded successfully.')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'existing.pdf' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'new-resume.docx' })).toBeInTheDocument()
    expect(mockedUploadResume).toHaveBeenCalledWith(file, expect.any(Function))

    await user.click(screen.getByRole('button', { name: 'Delete new-resume.docx' }))
    await user.click(screen.getByRole('button', { name: 'Delete resume' }))

    await waitFor(() => expect(mockedDeleteResume).toHaveBeenCalledWith('resume-new'))
    expect(await screen.findByText('new-resume.docx was deleted.')).toBeInTheDocument()
    expect(screen.queryByText('new-resume.docx')).not.toBeInTheDocument()
  })

  it('shows backend upload errors and rejects unsupported extensions', async () => {
    const user = userEvent.setup()
    mockedUploadResume.mockRejectedValue(new Error('The uploaded PDF is invalid.'))

    render(<App />)
    openPage('My Resumes')

    const input = screen.getByLabelText('Choose a file', { selector: 'input' })
    await user.upload(input, new File(['bad'], 'broken.pdf', { type: 'application/pdf' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('The uploaded PDF is invalid.')

    fireEvent.change(input, {
      target: { files: [new File(['text'], 'notes.txt', { type: 'text/plain' })] },
    })
    await waitFor(() =>
      expect(screen.getByRole('alert')).toHaveTextContent('Choose a PDF or DOCX file.'),
    )
    expect(mockedUploadResume).toHaveBeenCalledTimes(1)
  })

  it('shows persisted extraction failure details', async () => {
    const user = userEvent.setup()
    const failedResume: Resume = {
      ...existingResume,
      processing_status: 'failed',
      processing_error: 'OCR is required for this scanned PDF.',
    }
    mockedListResumes.mockResolvedValue([failedResume])
    mockedGetResumeProcessingStatus.mockResolvedValue({
      ...existingProcessing,
      resume_id: failedResume.id,
      processing_status: 'failed',
      error_code: 'ocr_required',
      error_message: failedResume.processing_error,
    })
    mockedGetResumeSkills.mockResolvedValue({
      ...existingSkills,
      resume_id: failedResume.id,
      processing_status: 'failed',
      skills: [],
      total_skills: 0,
      error_code: 'ocr_required',
      error_message: failedResume.processing_error,
    })

    render(<App />)
    openPage('My Resumes')

    expect(await screen.findByText('failed')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'View summary' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'OCR is required for this scanned PDF.',
    )
  })

  it('loads every resume page so resumes beyond the first page remain selectable', async () => {
    const user = userEvent.setup()
    const firstPage = Array.from({ length: 100 }, (_, index) => ({
      ...existingResume,
      id: `resume-${index}`,
      original_filename: `resume-${index}.pdf`,
    }))
    mockedListResumes
      .mockResolvedValueOnce(firstPage)
      .mockResolvedValueOnce([uploadedResume])

    render(<App />)
    openPage('My Resumes')

    expect(await screen.findByRole('heading', { name: 'resume-99.pdf' })).toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'new-resume.docx' })).toBeInTheDocument()
    expect(mockedListResumes).toHaveBeenNthCalledWith(1, 0, 100)
    expect(mockedListResumes).toHaveBeenNthCalledWith(2, 100, 100)

    openPage('Job Matching')
    const matchingSelector = screen.getByRole('combobox', { name: 'Select a resume' })
    expect(within(matchingSelector).getByRole('option', { name: 'new-resume.docx' })).toBeInTheDocument()
    await user.selectOptions(matchingSelector, uploadedResume.id)
    expect(matchingSelector).toHaveValue(uploadedResume.id)

    openPage('Resume Improvement')
    const improvementSelector = screen.getByRole('combobox', { name: 'Resume to improve' })
    expect(within(improvementSelector).getByRole('option', { name: 'new-resume.docx' })).toBeInTheDocument()
    await user.selectOptions(improvementSelector, uploadedResume.id)
    expect(improvementSelector).toHaveValue(uploadedResume.id)

    openPage('Interview Preparation')
    const interviewSelector = screen.getByRole('combobox', { name: 'Resume' })
    expect(within(interviewSelector).getByRole('option', { name: 'new-resume.docx' })).toBeInTheDocument()
    await user.selectOptions(interviewSelector, uploadedResume.id)
    expect(interviewSelector).toHaveValue(uploadedResume.id)

    openPage('Resume Analysis')
    const analysisSelector = screen.getByRole('combobox', { name: 'Resume to analyze' })
    expect(within(analysisSelector).getByRole('option', { name: 'new-resume.docx' })).toBeInTheDocument()
    await user.selectOptions(analysisSelector, uploadedResume.id)
    expect(analysisSelector).toHaveValue(uploadedResume.id)
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))

    await waitFor(() => {
      expect(mockedGetResumeExtraction).toHaveBeenCalledExactlyOnceWith(uploadedResume.id)
    })
  })

  it('offers retry when listing fails', async () => {
    const user = userEvent.setup()
    mockedListResumes
      .mockRejectedValueOnce(new Error('Backend is unavailable.'))
      .mockResolvedValueOnce([existingResume])

    render(<App />)
    openPage('My Resumes')

    expect(await screen.findByRole('alert')).toHaveTextContent('Backend is unavailable.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'existing.pdf' })).toBeInTheDocument()
  })

  it('submits a job description and renders backend match results', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    const match: JobMatch = {
      id: 'match-1',
      resume_id: existingResume.id,
      job_title: 'Python Developer',
      company: 'Example',
      job_description: 'Required Python and FastAPI experience.',
      extracted_job_skills: [],
      matched_skills: [{ name: 'Python', category: 'Programming Languages', priority: 'required', evidence: [] }],
      missing_required_skills: [{ name: 'Docker', category: 'Cloud', priority: 'required', evidence: [] }],
      missing_preferred_skills: [],
      missing_unspecified_skills: [],
      partially_matched_skills: [],
      keyword_matches: ['python'],
      missing_keywords: ['docker'],
      tfidf_score: 42,
      semantic_score: null,
      skill_coverage_score: 50,
      final_compatibility_score: 46,
      scoring_weights: {},
      score_explanation: { fallback_explanation: 'Semantic unavailable' },
      recommendations: ['Review genuinely relevant skills.'],
      model_name: 'all-MiniLM-L6-v2',
      matching_method: 'TF-IDF with semantic unavailable',
      semantic_status: 'unavailable',
      semantic_error: 'Sentence Transformer model could not be loaded.',
      created_at: '2026-12-05T10:00:00Z',
    }
    mockedCreateJobMatch.mockResolvedValue(match)

    render(<App />)
    openPage('Job Matching')
    await screen.findByRole('option', { name: 'existing.pdf' })
    await user.selectOptions(screen.getByLabelText('Select a resume'), existingResume.id)
    await user.type(screen.getByLabelText('Job description'), 'Required Python and FastAPI experience.')
    await user.click(screen.getByRole('button', { name: 'Analyze Job Match' }))

    expect(await screen.findByText('Missing required skills')).toBeInTheDocument()
    expect(screen.getByText('Docker')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Semantic model status: unavailable')
    expect(mockedCreateJobMatch).toHaveBeenCalledWith(existingResume.id, {
      job_description: 'Required Python and FastAPI experience.',
      job_title: undefined,
      company: undefined,
    })
  })

  it('loads skill gaps and renders real career recommendation states', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    render(<App />)
    openPage('Skill Gap Analysis')
    await screen.findByRole('option', { name: 'existing.pdf' })
    await user.click(screen.getByRole('button', { name: 'Load saved analyses' }))
    expect(await screen.findByText('No saved job analyses for this resume.')).toBeInTheDocument()
    expect(mockedListJobMatches).toHaveBeenCalledWith(existingResume.id)

    openPage('Career Recommendations')
    await screen.findByRole('option', { name: 'existing.pdf' })
    mockedGenerateCareerRecommendations.mockResolvedValue({
      resume_id: existingResume.id,
      generated_at: '2026-12-06T08:00:00Z',
      recommendations: [
        {
          role_title: 'Python Developer',
          compatibility_score: 82,
          matching_skills: ['Python', 'FastAPI'],
          missing_skills: ['Docker'],
          important_missing_skills: ['Docker'],
          relevant_projects: ['Built a Python API project'],
          reasons: ['Resume evidence demonstrates Python and FastAPI.'],
          skills_to_improve: ['Docker'],
          learning_roadmap: [
            {
              skill: 'Docker',
              priority: 'High',
              why_it_matters: 'Adds deployment experience for the role.',
              learning_order: 1,
              project_idea: 'Containerize the Python API.',
            },
          ],
          evidence: ['Python API project'],
          score_explanation: {},
        },
      ],
    } satisfies CareerRecommendationResponse)
    await user.click(screen.getByRole('button', { name: 'Generate recommendations' }))
    expect(await screen.findByText('Python Developer')).toBeInTheDocument()
    expect(screen.getByText('82.0%')).toBeInTheDocument()
    expect(screen.getByText('Docker')).toBeInTheDocument()
    expect(mockedGenerateCareerRecommendations).toHaveBeenCalledWith(existingResume.id)
  })

  it('shows career recommendation API errors', async () => {
    const user = userEvent.setup()
    mockedListResumes.mockResolvedValue([existingResume])
    mockedGenerateCareerRecommendations.mockRejectedValue(
      new Error('Could not generate recommendations.'),
    )
    render(<App />)
    openPage('Career Recommendations')
    await screen.findByRole('option', { name: 'existing.pdf' })
    await user.click(screen.getByRole('button', { name: 'Generate recommendations' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not generate recommendations.',
    )
  })

  it('routes Resume Improvement navigation to the working analysis page', async () => {
    mockedListResumes.mockResolvedValue([existingResume])
    render(<App />)
    openPage('Resume Improvement')

    expect(await screen.findByRole('combobox', { name: 'Resume to improve' })).toBeInTheDocument()
    expect(await screen.findByRole('button', { name: 'Analyze Resume' })).toBeInTheDocument()
    expect(screen.queryByText('Coming soon')).not.toBeInTheDocument()
  })
})
