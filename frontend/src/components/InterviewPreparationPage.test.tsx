import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AxiosError, AxiosHeaders } from 'axios'

import {
  generateInterviewPreparation,
  getInterviewPreparation,
  listJobMatches,
} from '../services/resumes'
import type {
  InterviewPreparationResponse,
  JobMatch,
  Resume,
} from '../types/resume'
import { InterviewPreparationPage } from './InterviewPreparationPage'

vi.mock('../services/resumes', async (importOriginal) => ({
  ...await importOriginal<typeof import('../services/resumes')>(),
  generateInterviewPreparation: vi.fn(),
  getInterviewPreparation: vi.fn(),
  listJobMatches: vi.fn(),
}))

const mockedGenerate = vi.mocked(generateInterviewPreparation)
const mockedGet = vi.mocked(getInterviewPreparation)
const mockedListMatches = vi.mocked(listJobMatches)

const resume: Resume = {
  id: 'resume-1',
  original_filename: 'candidate.pdf',
  file_type: 'pdf',
  mime_type: 'application/pdf',
  size_bytes: 100,
  status: 'uploaded',
  processing_status: 'completed',
  processing_error: null,
  created_at: '2026-12-06T00:00:00Z',
  updated_at: '2026-12-06T00:00:00Z',
}

const match: JobMatch = {
  id: 'match-1',
  resume_id: resume.id,
  job_title: 'Python Developer',
  company: 'Example',
  job_description: 'Python developer role requiring API development and database skills.',
  extracted_job_skills: [],
  matched_skills: [],
  missing_required_skills: [],
  missing_preferred_skills: [],
  missing_unspecified_skills: [],
  partially_matched_skills: [],
  keyword_matches: [],
  missing_keywords: [],
  tfidf_score: 0,
  semantic_score: null,
  skill_coverage_score: 0,
  final_compatibility_score: 0,
  scoring_weights: {},
  score_explanation: {},
  recommendations: [],
  model_name: null,
  matching_method: 'tfidf',
  semantic_status: 'disabled',
  semantic_error: null,
  created_at: '2026-12-06T00:00:00Z',
}

const preparation: InterviewPreparationResponse = {
  resume_id: resume.id,
  job_match_id: null,
  category: 'project_based',
  difficulty: 'beginner',
  question_count: 10,
  questions: [
    {
      category: 'project_based',
      question: 'What problem did the project address?',
      sample_answer: 'The resume states: “Built a Python API.”',
      simple_answer: 'The resume states: “Built a Python API.”',
      important_points: ['State the documented problem.'],
      interview_tip: 'Use only accurate project details.',
      knowledge_basis: 'resume_evidence',
      evidence: ['Built a Python API.'],
    },
  ],
  disclaimer: 'Verify every statement before using it.',
  generated_at: '2026-12-06T00:00:00Z',
}

function notFoundError() {
  return new AxiosError(
    'Not found',
    undefined,
    undefined,
    undefined,
    {
      status: 404,
      statusText: 'Not Found',
      headers: {},
      config: { headers: new AxiosHeaders() },
      data: { detail: 'Not generated' },
    },
  )
}

describe('InterviewPreparationPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    window.localStorage.clear()
    mockedListMatches.mockResolvedValue([])
    mockedGet.mockRejectedValue(notFoundError())
  })

  it('shows an empty state without a completed resume', () => {
    render(
      <InterviewPreparationPage
        resumes={[{ ...resume, processing_status: 'processing' }]}
      />,
    )
    expect(screen.getByText('Resume processing required')).toBeInTheDocument()
  })

  it('loads previous results and supports generating manual job-description practice', async () => {
    const user = userEvent.setup()
    mockedListMatches.mockResolvedValue([match])
    mockedGenerate.mockResolvedValue(preparation)
    render(<InterviewPreparationPage resumes={[resume]} />)

    await screen.findByText('No interview preparation yet')
    await user.selectOptions(screen.getByLabelText('Interview category'), 'job_description_based')
    await user.selectOptions(screen.getByLabelText('Difficulty'), 'advanced')
    await user.selectOptions(screen.getByLabelText('Number of questions'), '15')
    await user.type(
      screen.getByLabelText('Job description'),
      'Python engineer needed for API and database development.',
    )
    await user.click(screen.getByRole('button', { name: 'Generate questions' }))

    expect(await screen.findByText(preparation.questions[0].question)).toBeInTheDocument()
    expect(mockedGenerate).toHaveBeenCalledWith(resume.id, {
      category: 'job_description_based',
      difficulty: 'advanced',
      question_count: 15,
      job_description: 'Python engineer needed for API and database development.',
    })
    expect(screen.getByText(preparation.questions[0].evidence[0])).toBeInTheDocument()
  })

  it('uses a saved job match and displays persisted preparation', async () => {
    mockedListMatches.mockResolvedValue([match])
    mockedGet.mockResolvedValue(preparation)
    render(<InterviewPreparationPage resumes={[resume]} />)

    expect(await screen.findByText(preparation.questions[0].question)).toBeInTheDocument()
    expect(await screen.findByRole('option', { name: 'Python Developer – Example' })).toBeInTheDocument()
    expect(mockedGet).toHaveBeenCalledWith(resume.id)
  })

  it('searches, filters, favorites, expands, copies, and downloads answers', async () => {
    const user = userEvent.setup()
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      value: vi.fn(() => 'blob:test'),
    })
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      value: vi.fn(),
    })
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    mockedGet.mockResolvedValue(preparation)
    mockedListMatches.mockResolvedValue([])
    render(<InterviewPreparationPage resumes={[resume]} />)

    await screen.findByText(preparation.questions[0].question)
    await user.click(screen.getByRole('button', { name: 'Save favorite' }))
    expect(screen.getByRole('button', { name: 'Remove favorite' })).toHaveAttribute('aria-pressed', 'true')

    await user.click(screen.getByRole('button', { name: 'Hide sample answer' }))
    expect(screen.queryByText(preparation.questions[0].simple_answer)).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Show sample answer' }))
    expect(screen.getByText(preparation.questions[0].simple_answer)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Copy answer' }))
    expect(writeText).toHaveBeenCalledWith(preparation.questions[0].simple_answer)
    expect(await screen.findByRole('status')).toHaveTextContent('Sample answer copied.')

    await user.click(screen.getByRole('button', { name: 'Download answers' }))
    expect(URL.createObjectURL).toHaveBeenCalledOnce()
    expect(click).toHaveBeenCalledOnce()

    await user.click(screen.getByRole('checkbox', { name: 'Show favorites only' }))
    expect(screen.getByText(preparation.questions[0].question)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Remove favorite' }))
    expect(screen.getByText('No questions match the current search and filters.')).toBeInTheDocument()
    click.mockRestore()
  })

  it('persists saved favorites in browser storage across page reloads', async () => {
    const user = userEvent.setup()
    mockedGet.mockResolvedValue(preparation)
    mockedListMatches.mockResolvedValue([])
    const firstRender = render(<InterviewPreparationPage resumes={[resume]} />)

    await screen.findByText(preparation.questions[0].question)
    await user.click(screen.getByRole('button', { name: 'Save favorite' }))
    expect(window.localStorage.getItem('interview-preparation-favorites')).toContain(
      `${resume.id}:${preparation.questions[0].question}`,
    )

    firstRender.unmount()
    render(<InterviewPreparationPage resumes={[resume]} />)
    expect(await screen.findByRole('button', { name: 'Remove favorite' })).toHaveAttribute('aria-pressed', 'true')
  })

  it('filters cards by category and search text', async () => {
    const user = userEvent.setup()
    const mixedPreparation: InterviewPreparationResponse = {
      ...preparation,
      category: 'mixed',
      questions: [
        {
          ...preparation.questions[0],
          category: 'technical',
          question: 'What is the difference between a list and a tuple?',
          skill_name: 'Python',
          topic_group: 'Programming · Python',
          difficulty_level: 'beginner',
          job_skill_priority: 'required',
          knowledge_basis: 'resume_and_job_evidence',
        },
        {
          ...preparation.questions[0],
          category: 'technical',
          question: 'What is the difference between WHERE and HAVING?',
          skill_name: 'SQL',
          topic_group: 'Data · SQL and DBMS',
          difficulty_level: 'intermediate',
          job_skill_priority: 'preferred',
          knowledge_basis: 'job_requirement',
        },
        {
          ...preparation.questions[0],
          category: 'hr',
          question: 'Tell me about yourself.',
          sample_answer: 'I am [your name].',
          simple_answer: 'I am [your name].',
          evidence: [],
        },
      ],
    }
    mockedGet.mockResolvedValue(mixedPreparation)
    mockedListMatches.mockResolvedValue([])
    render(<InterviewPreparationPage resumes={[resume]} />)

    expect(await screen.findByText('Tell me about yourself.')).toBeInTheDocument()
    expect(screen.getByText('Python: 1')).toBeInTheDocument()
    expect(screen.getByText(/Required job skill; also mentioned in resume/)).toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Filter by technical topic'), 'SQL')
    expect(screen.getByText('What is the difference between WHERE and HAVING?')).toBeInTheDocument()
    expect(screen.queryByText('What is the difference between a list and a tuple?')).not.toBeInTheDocument()
    await user.selectOptions(screen.getByLabelText('Filter by technical topic'), 'all')
    await user.selectOptions(screen.getByLabelText('Filter by category'), 'hr')
    expect(screen.getByText('Tell me about yourself.')).toBeInTheDocument()
    expect(screen.queryByText('What is the difference between a list and a tuple?')).not.toBeInTheDocument()
    await user.type(screen.getByLabelText('Search questions and answers'), 'unmatched phrase')
    expect(screen.getByText('No questions match the current search and filters.')).toBeInTheDocument()
  })

  it('explains when no evidence-supported questions can be generated', async () => {
    mockedGet.mockResolvedValue({
      ...preparation,
      questions: [],
    })
    mockedListMatches.mockResolvedValue([])
    render(<InterviewPreparationPage resumes={[resume]} />)

    expect(await screen.findByText(/No distinct questions could be supported/)).toBeInTheDocument()
  })

  it('sends a selected saved match as job-description context', async () => {
    const user = userEvent.setup()
    mockedListMatches.mockResolvedValue([match])
    mockedGenerate.mockResolvedValue(preparation)
    render(<InterviewPreparationPage resumes={[resume]} />)

    await screen.findByText('No interview preparation yet')
    await user.selectOptions(screen.getByLabelText('Interview category'), 'job_description_based')
    await user.selectOptions(screen.getByLabelText('Optional saved job match'), match.id)
    await user.click(screen.getByRole('button', { name: 'Generate questions' }))

    expect(await screen.findByText(preparation.questions[0].question)).toBeInTheDocument()
    expect(mockedGenerate).toHaveBeenCalledWith(resume.id, {
      category: 'job_description_based',
      difficulty: 'intermediate',
      question_count: 10,
      job_match_id: match.id,
    })
  })

  it('shows loading and API error states with retry', async () => {
    const user = userEvent.setup()
    let resolveMatches!: (matches: JobMatch[]) => void
    mockedListMatches.mockReturnValue(new Promise((resolve) => { resolveMatches = resolve }))
    render(<InterviewPreparationPage resumes={[resume]} />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading saved interview preparation')
    resolveMatches([])
    await screen.findByText('No interview preparation yet')

    mockedGenerate
      .mockRejectedValueOnce(new Error('Generation unavailable.'))
      .mockResolvedValueOnce(preparation)
    await user.click(screen.getByRole('button', { name: 'Generate questions' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Generation unavailable.')

    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(preparation.questions[0].question)).toBeInTheDocument()
    expect(mockedGenerate).toHaveBeenCalledTimes(2)
  })

  it('requires a job description for the job-description category', async () => {
    const user = userEvent.setup()
    render(<InterviewPreparationPage resumes={[resume]} />)
    await screen.findByText('No interview preparation yet')
    await user.selectOptions(screen.getByLabelText('Interview category'), 'job_description_based')
    await user.click(screen.getByRole('button', { name: 'Generate questions' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Select a saved job match or enter a job description')
    expect(mockedGenerate).not.toHaveBeenCalled()
  })
})
