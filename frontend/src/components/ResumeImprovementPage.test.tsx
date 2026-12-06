import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AxiosError, AxiosHeaders } from 'axios'

import {
  analyzeResumeImprovement,
  getResumeImprovement,
} from '../services/resumes'
import type { Resume, ResumeImprovementResponse } from '../types/resume'
import { ResumeImprovementPage } from './ResumeImprovementPage'

vi.mock('../services/resumes', async (importOriginal) => ({
  ...await importOriginal<typeof import('../services/resumes')>(),
  analyzeResumeImprovement: vi.fn(),
  getResumeImprovement: vi.fn(),
}))

const mockedAnalyze = vi.mocked(analyzeResumeImprovement)
const mockedGet = vi.mocked(getResumeImprovement)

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

const analysis: ResumeImprovementResponse = {
  resume_id: resume.id,
  generated_at: '2026-12-06T00:00:00Z',
  summary: {
    total_suggestions: 1,
    sections_found: 1,
    sections_analyzed: 5,
    category_counts: { clarity: 1 },
    text: 'Reviewed 1 of 5 sections and identified 1 review suggestion.',
  },
  sections: [
    {
      key: 'projects',
      title: 'Projects',
      found: true,
      original_text: '- Utilized Python in order to process data.',
      detected_skills: ['Python'],
      suggestions: [
        {
          category: 'clarity',
          severity: 'low',
          original_text: '- Utilized Python in order to process data.',
          suggested_text: '- used Python to process data.',
          explanation: 'Removes wordy phrasing without changing the stated facts.',
          evidence: ['Utilized Python in order to process data.'],
        },
      ],
    },
  ],
  disclaimer: 'Verify every change before using it.',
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

describe('ResumeImprovementPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockedGet.mockRejectedValue(notFoundError())
  })

  it('shows an empty state when no resume is selected', () => {
    render(<ResumeImprovementPage resumes={[]} />)
    expect(screen.getByText('Upload a resume first')).toBeInTheDocument()
  })

  it('analyzes a resume and displays evidence-based suggestions', async () => {
    const user = userEvent.setup()
    mockedAnalyze.mockResolvedValue(analysis)
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText },
    })

    render(<ResumeImprovementPage resumes={[resume]} />)
    await screen.findByText('No improvement analysis yet')
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))

    expect(await screen.findByText(analysis.summary.text)).toBeInTheDocument()
    expect(screen.getByText(analysis.sections[0].suggestions[0].original_text)).toBeInTheDocument()
    expect(screen.getByText(analysis.sections[0].suggestions[0].suggested_text)).toBeInTheDocument()
    expect(screen.getByText(analysis.sections[0].suggestions[0].explanation)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Copy suggestion' }))
    expect(writeText).toHaveBeenCalledWith(analysis.sections[0].suggestions[0].suggested_text)
  })

  it('shows loading and retries a failed analysis', async () => {
    const user = userEvent.setup()
    let resolveSaved!: (result: ResumeImprovementResponse) => void
    mockedGet.mockReturnValue(new Promise((resolve) => { resolveSaved = resolve }))
    mockedAnalyze
      .mockRejectedValueOnce(new Error('Analysis service unavailable.'))
      .mockResolvedValueOnce(analysis)

    render(<ResumeImprovementPage resumes={[resume]} />)
    expect(screen.getByRole('status')).toHaveTextContent('Analyzing extracted resume content')
    resolveSaved(analysis)
    await screen.findByText(analysis.summary.text)

    await user.click(screen.getByRole('button', { name: 'Refresh analysis' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Analysis service unavailable.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(analysis.summary.text)).toBeInTheDocument()
    expect(mockedAnalyze).toHaveBeenCalledTimes(2)
  })

  it('loads persisted analysis after the page is reopened', async () => {
    mockedGet.mockResolvedValue(analysis)
    render(<ResumeImprovementPage resumes={[resume]} />)

    expect(await screen.findByText(analysis.summary.text)).toBeInTheDocument()
    await waitFor(() => expect(mockedGet).toHaveBeenCalledWith(resume.id))
  })

  it('does not render empty or invalid evidence entries', async () => {
    const user = userEvent.setup()
    const invalidEvidenceAnalysis = {
      ...analysis,
      sections: analysis.sections.map((section) => ({
        ...section,
        suggestions: section.suggestions.map((suggestion) => ({
          ...suggestion,
          evidence: [null, undefined, '', '  ', '•', '\u200b', 'undefined', 7, {}, ' Python evidence '],
        })),
      })),
    } as unknown as ResumeImprovementResponse
    mockedAnalyze.mockResolvedValue(invalidEvidenceAnalysis)

    const { container } = render(<ResumeImprovementPage resumes={[resume]} />)
    await screen.findByText('No improvement analysis yet')
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))
    await screen.findByText(analysis.summary.text)

    expect(screen.getByText('Detected evidence')).toBeInTheDocument()
    expect(container.querySelectorAll('li')).toHaveLength(1)
    expect(container.querySelector('li')).toHaveTextContent('Python evidence')
  })

  it('shows a clear message when no valid evidence snippets exist', async () => {
    const user = userEvent.setup()
    const invalidEvidenceAnalysis = {
      ...analysis,
      sections: analysis.sections.map((section) => ({
        ...section,
        suggestions: section.suggestions.map((suggestion) => ({
          ...suggestion,
          evidence: [null, undefined, '', '  ', '•', '\u200b', 42, {}],
        })),
      })),
    } as unknown as ResumeImprovementResponse
    mockedAnalyze.mockResolvedValue(invalidEvidenceAnalysis)

    const { container } = render(<ResumeImprovementPage resumes={[resume]} />)
    await screen.findByText('No improvement analysis yet')
    await user.click(screen.getByRole('button', { name: 'Analyze Resume' }))

    expect(await screen.findByText('No supporting evidence snippets available.')).toBeInTheDocument()
    expect(container.querySelectorAll('li')).toHaveLength(0)
  })
})
