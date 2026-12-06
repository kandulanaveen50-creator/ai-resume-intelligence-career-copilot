import { useEffect, useState } from 'react'
import { isAxiosError } from 'axios'
import { Clipboard, ClipboardCheck, LoaderCircle, RefreshCw } from 'lucide-react'

import {
  analyzeResumeImprovement,
  getApiErrorMessage,
  getResumeImprovement,
} from '../services/resumes'
import type { Resume, ResumeImprovementResponse, ResumeImprovementSuggestion } from '../types/resume'

interface ResumeImprovementPageProps {
  resumes: Resume[]
  defaultResumeId?: string
}

function isNotFound(error: unknown): boolean {
  return isAxiosError(error) && error.response?.status === 404
}

function cleanEvidence(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return value
    .filter((item): item is string => typeof item === 'string')
    .map((item) => item.trim())
    .filter((item) =>
      item.length > 0
      && /[\p{L}\p{N}]/u.test(item)
      && !['null', 'none', 'undefined'].includes(item.toLowerCase())
      && !/^[-*•▪·\s]+$/.test(item),
    )
}

function SuggestionCard({
  suggestion,
  index,
}: {
  suggestion: ResumeImprovementSuggestion
  index: number
}) {
  const [copied, setCopied] = useState(false)
  const [copyError, setCopyError] = useState('')
  const evidence = cleanEvidence(suggestion.evidence)

  async function copySuggestion() {
    setCopyError('')
    try {
      await navigator.clipboard.writeText(suggestion.suggested_text)
      setCopied(true)
    } catch {
      setCopyError('Clipboard access is unavailable in this browser context.')
    }
  }

  return (
    <article className="rounded-lg border border-slate-200 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">
          {suggestion.category.replaceAll('_', ' ')} · {suggestion.severity}
        </p>
        <button
          type="button"
          onClick={() => void copySuggestion()}
          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-50"
        >
          {copied ? <ClipboardCheck aria-hidden="true" className="size-4" /> : <Clipboard aria-hidden="true" className="size-4" />}
          {copied ? 'Copied' : 'Copy suggestion'}
        </button>
      </div>
      <div className="mt-3 grid gap-3 lg:grid-cols-2">
        <div>
          <h5 className="text-xs font-semibold text-slate-500">Original text</h5>
          <p className="mt-1 whitespace-pre-wrap break-words rounded-md bg-slate-50 p-3 text-sm text-slate-700">
            {suggestion.original_text || 'No section text was found.'}
          </p>
        </div>
        <div>
          <h5 className="text-xs font-semibold text-slate-500">Suggested text</h5>
          <p className="mt-1 whitespace-pre-wrap break-words rounded-md bg-indigo-50 p-3 text-sm text-slate-800">
            {suggestion.suggested_text}
          </p>
        </div>
      </div>
      <p className="mt-3 text-sm leading-6 text-slate-600">{suggestion.explanation}</p>
      <div className="mt-2 text-xs text-slate-500">
        <p className="font-medium">Detected evidence</p>
        {evidence.length > 0 ? (
          <ul className="mt-1 list-disc space-y-1 pl-4">
            {evidence.map((item, evidenceIndex) => (
              <li key={`${index}-${evidenceIndex}`}>{item}</li>
            ))}
          </ul>
        ) : (
          <p className="mt-1">No supporting evidence snippets available.</p>
        )}
      </div>
      {copyError && <p role="alert" className="mt-2 text-xs text-red-700">{copyError}</p>}
    </article>
  )
}

export function ResumeImprovementPage({ resumes, defaultResumeId = '' }: ResumeImprovementPageProps) {
  const initialResumeId = resumes.some((resume) => resume.id === defaultResumeId)
    ? defaultResumeId
    : resumes[0]?.id ?? ''
  const [requestedResumeId, setRequestedResumeId] = useState(initialResumeId)
  const selectedResumeId = resumes.some((resume) => resume.id === requestedResumeId)
    ? requestedResumeId
    : resumes[0]?.id ?? ''
  const [analysis, setAnalysis] = useState<ResumeImprovementResponse | null>(null)
  const currentAnalysis = analysis?.resume_id === selectedResumeId ? analysis : null
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryAnalysis, setRetryAnalysis] = useState(false)

  useEffect(() => {
    let active = true
    if (!selectedResumeId) return

    void getResumeImprovement(selectedResumeId)
      .then((result) => {
        if (active) setAnalysis(result)
      })
      .catch((requestError: unknown) => {
        if (active && !isNotFound(requestError)) {
          setRetryAnalysis(false)
          setError(getApiErrorMessage(requestError, 'Could not load the saved resume analysis.'))
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })

    return () => {
      active = false
    }
  }, [selectedResumeId])

  async function runAnalysis() {
    if (!selectedResumeId) return
    setIsLoading(true)
    setError('')
    setRetryAnalysis(true)
    try {
      setAnalysis(await analyzeResumeImprovement(selectedResumeId))
    } catch (requestError) {
      setAnalysis(null)
      setError(getApiErrorMessage(requestError, 'Could not analyze this resume.'))
    } finally {
      setIsLoading(false)
    }
  }

  async function retryLoad() {
    if (!selectedResumeId) return
    setIsLoading(true)
    setError('')
    setRetryAnalysis(false)
    try {
      const result = await getResumeImprovement(selectedResumeId)
      setAnalysis(result)
    } catch (requestError) {
      if (!isNotFound(requestError)) {
        setError(getApiErrorMessage(requestError, 'Could not load the saved resume analysis.'))
      }
    } finally {
      setIsLoading(false)
    }
  }

  if (resumes.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
        <h3 className="font-semibold">Upload a resume first</h3>
        <p className="mt-2 text-sm text-slate-600">
          Resume Improvement analyzes text and skills from an uploaded resume.
        </p>
      </div>
    )
  }

  return (
    <section className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <label className="block w-full text-sm font-medium text-slate-700 sm:max-w-md">
            Resume to improve
            <select
              aria-label="Resume to improve"
              value={selectedResumeId}
              onChange={(event) => {
                setAnalysis(null)
                setError('')
                setRetryAnalysis(false)
                setIsLoading(true)
                setRequestedResumeId(event.target.value)
              }}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              {resumes.map((resume) => (
                <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
              ))}
            </select>
          </label>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void runAnalysis()}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
          >
            {isLoading
              ? <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
              : <RefreshCw aria-hidden="true" className="size-4" />}
            {isLoading ? 'Analyzing…' : currentAnalysis ? 'Refresh analysis' : 'Analyze Resume'}
          </button>
        </div>
      </div>

      {isLoading && (
        <p role="status" className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          Analyzing extracted resume content…
        </p>
      )}
      {error && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
          <p>{error}</p>
          <button
            type="button"
            onClick={() => void (retryAnalysis ? runAnalysis() : retryLoad())}
            className="font-semibold underline"
          >
            Try again
          </button>
        </div>
      )}
      {!isLoading && !error && !currentAnalysis && (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
          <h3 className="font-semibold">No improvement analysis yet</h3>
          <p className="mt-2 text-sm text-slate-600">
            Analyze the selected resume to see evidence-based editing suggestions.
          </p>
        </div>
      )}
      {!isLoading && currentAnalysis && (
        <>
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-lg font-semibold">Overall improvement summary</h3>
            <p className="mt-2 text-sm text-slate-600">{currentAnalysis.summary.text}</p>
            <p className="mt-3 rounded-lg bg-amber-50 p-3 text-xs leading-5 text-amber-900">
              {currentAnalysis.disclaimer}
            </p>
          </section>
          {currentAnalysis.sections.map((section) => (
            <section key={section.key} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-lg font-semibold">{section.title}</h3>
                <span className="text-xs text-slate-500">
                  {section.found ? 'Found in resume' : 'Not explicitly identified'}
                </span>
              </div>
              {section.detected_skills.length > 0 && (
                <p className="mt-2 text-sm text-slate-600">
                  Taxonomy skills found: {section.detected_skills.join(', ')}
                </p>
              )}
              {section.suggestions.length > 0 ? (
                <div className="mt-4 space-y-3">
                  {section.suggestions.map((suggestion, index) => (
                    <SuggestionCard
                      key={`${section.key}-${suggestion.category}-${index}`}
                      suggestion={suggestion}
                      index={index}
                    />
                  ))}
                </div>
              ) : (
                <p className="mt-3 text-sm text-slate-600">
                  No rule-based writing issues were identified in this section.
                </p>
              )}
            </section>
          ))}
        </>
      )}
    </section>
  )
}
