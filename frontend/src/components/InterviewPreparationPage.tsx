import { useEffect, useState } from 'react'
import { isAxiosError } from 'axios'
import { LoaderCircle, RefreshCw } from 'lucide-react'

import {
  generateInterviewPreparation,
  getApiErrorMessage,
  getInterviewPreparation,
  listJobMatches,
} from '../services/resumes'
import type {
  InterviewCategory,
  InterviewDifficulty,
  InterviewPreparationRequest,
  InterviewPreparationResponse,
  InterviewQuestion,
  InterviewQuestionCount,
  JobMatch,
  Resume,
} from '../types/resume'

interface InterviewPreparationPageProps {
  resumes: Resume[]
  defaultResumeId?: string
}

const categories: { value: InterviewCategory; label: string }[] = [
  { value: 'technical', label: 'Technical Interview' },
  { value: 'hr', label: 'HR Interview' },
  { value: 'resume_based', label: 'Resume-Based Interview' },
  { value: 'project_based', label: 'Project-Based Interview' },
  { value: 'job_description_based', label: 'Job Description-Based Interview' },
  { value: 'mixed', label: 'Mixed Interview' },
]

function isNotFound(error: unknown): boolean {
  return isAxiosError(error) && error.response?.status === 404
}

function formatCategory(category: string): string {
  return categories.find((item) => item.value === category)?.label ?? category
}

function knowledgeBasisLabel(question: InterviewQuestion): string {
  if (question.skill_name && question.job_skill_priority) {
    const priority = question.job_skill_priority === 'unspecified'
      ? 'Job-description skill'
      : `${question.job_skill_priority[0].toUpperCase()}${question.job_skill_priority.slice(1)} job skill`
    if (question.knowledge_basis === 'job_requirement') {
      return `${priority}; not detected in resume skills`
    }
    return `${priority}; also mentioned in resume (not proof of experience)`
  }
  if (question.skill_name && question.knowledge_basis === 'resume_evidence') {
    return 'Skill mention in resume (not proof of practical experience)'
  }
  return question.knowledge_basis.replace(/_/g, ' ')
}

function readStoredFavorites(): { favorites: string[]; error: string } {
  try {
    const saved = window.localStorage.getItem('interview-preparation-favorites')
    if (!saved) return { favorites: [], error: '' }
    const parsed: unknown = JSON.parse(saved)
    if (!Array.isArray(parsed) || !parsed.every((item) => typeof item === 'string')) {
      return { favorites: [], error: 'Saved favorites could not be loaded from this browser.' }
    }
    return { favorites: parsed, error: '' }
  } catch {
    return { favorites: [], error: 'Saved favorites could not be loaded from this browser.' }
  }
}

export function InterviewPreparationPage({ resumes, defaultResumeId = '' }: InterviewPreparationPageProps) {
  const availableResumes = resumes.filter((resume) => resume.processing_status === 'completed')
  const initialResumeId = availableResumes.some((resume) => resume.id === defaultResumeId)
    ? defaultResumeId
    : availableResumes[0]?.id ?? ''
  const [requestedResumeId, setRequestedResumeId] = useState(initialResumeId)
  const selectedResumeId = availableResumes.some((resume) => resume.id === requestedResumeId)
    ? requestedResumeId
    : availableResumes[0]?.id ?? ''
  const [jobMatches, setJobMatches] = useState<JobMatch[]>([])
  const [jobMatchId, setJobMatchId] = useState('')
  const [jobDescription, setJobDescription] = useState('')
  const [category, setCategory] = useState<InterviewCategory>('mixed')
  const [difficulty, setDifficulty] = useState<InterviewDifficulty>('intermediate')
  const [questionCount, setQuestionCount] = useState<InterviewQuestionCount>(10)
  const [preparation, setPreparation] = useState<InterviewPreparationResponse | null>(null)
  const currentPreparation = preparation?.resume_id === selectedResumeId ? preparation : null
  const [isLoading, setIsLoading] = useState(Boolean(selectedResumeId))
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState('')
  const [errorAction, setErrorAction] = useState<'load' | 'generate'>('load')
  const [validationError, setValidationError] = useState('')
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('all')
  const [topicFilter, setTopicFilter] = useState('all')
  const [favoritesOnly, setFavoritesOnly] = useState(false)
  const [storedFavorites] = useState(readStoredFavorites)
  const [favorites, setFavorites] = useState<string[]>(storedFavorites.favorites)
  const [favoriteStorageMessage, setFavoriteStorageMessage] = useState(storedFavorites.error)
  const [collapsedAnswers, setCollapsedAnswers] = useState<string[]>([])
  const [copyMessage, setCopyMessage] = useState('')

  function questionKey(question: string): string {
    return `${selectedResumeId}:${question}`
  }

  const visibleQuestions = (currentPreparation?.questions ?? []).filter((question) => {
    const matchesCategory = categoryFilter === 'all' || question.category === categoryFilter
    const matchesTopic = topicFilter === 'all' || question.skill_name === topicFilter
    const matchesSearch = [
      question.question,
      question.simple_answer,
      question.sample_answer,
      question.skill_name ?? '',
      question.topic_group ?? '',
      ...question.evidence,
    ].some((value) => value.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()))
    const isFavorite = favorites.includes(questionKey(question.question))
    return matchesCategory && matchesTopic && matchesSearch && (!favoritesOnly || isFavorite)
  })
  const topicOptions = Array.from(new Map(
    (currentPreparation?.questions ?? [])
      .filter((question) => question.skill_name)
      .map((question) => [question.skill_name!, question.topic_group ?? question.skill_name!] as const),
  ))
  const topicCounts = (currentPreparation?.questions ?? []).reduce<Record<string, number>>((counts, question) => {
    if (question.skill_name) counts[question.skill_name] = (counts[question.skill_name] ?? 0) + 1
    return counts
  }, {})

  useEffect(() => {
    let active = true
    if (!selectedResumeId) return
    void Promise.all([
      listJobMatches(selectedResumeId),
      getInterviewPreparation(selectedResumeId).catch((requestError: unknown) => {
        if (isNotFound(requestError)) return null
        throw requestError
      }),
    ])
      .then(([matches, savedPreparation]) => {
        if (!active) return
        setJobMatches(matches)
        setPreparation(savedPreparation)
      })
      .catch((requestError: unknown) => {
        if (active) {
          setErrorAction('load')
          setError(getApiErrorMessage(requestError, 'Could not load interview preparation.'))
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [selectedResumeId])

  function makeRequest(): InterviewPreparationRequest | null {
    const trimmedDescription = jobDescription.trim()
    if (category === 'job_description_based' && !jobMatchId && !trimmedDescription) {
      setValidationError('Select a saved job match or enter a job description for this category.')
      return null
    }
    if (trimmedDescription && trimmedDescription.length < 20) {
      setValidationError('A job description must contain at least 20 characters.')
      return null
    }
    setValidationError('')
    return {
      category,
      difficulty,
      question_count: questionCount,
      ...(jobMatchId ? { job_match_id: jobMatchId } : {}),
      ...(!jobMatchId && trimmedDescription ? { job_description: trimmedDescription } : {}),
    }
  }

  async function generate() {
    if (!selectedResumeId) return
    const payload = makeRequest()
    if (!payload) return
    setIsGenerating(true)
    setError('')
    try {
      const result = await generateInterviewPreparation(selectedResumeId, payload)
      setPreparation(result)
    } catch (requestError) {
      setPreparation(null)
      setErrorAction('generate')
      setError(getApiErrorMessage(requestError, 'Could not generate interview preparation.'))
    } finally {
      setIsGenerating(false)
    }
  }

  async function retryLoad() {
    if (!selectedResumeId) return
    setIsLoading(true)
    setError('')
    try {
      const [matches, savedPreparation] = await Promise.all([
        listJobMatches(selectedResumeId),
        getInterviewPreparation(selectedResumeId).catch((requestError: unknown) => {
          if (isNotFound(requestError)) return null
          throw requestError
        }),
      ])
      setJobMatches(matches)
      setPreparation(savedPreparation)
    } catch (requestError) {
      setErrorAction('load')
      setError(getApiErrorMessage(requestError, 'Could not load interview preparation.'))
    } finally {
      setIsLoading(false)
    }
  }

  function toggleFavorite(question: string) {
    const key = questionKey(question)
    const updated = favorites.includes(key)
      ? favorites.filter((favorite) => favorite !== key)
      : [...favorites, key]
    setFavorites(updated)
    try {
      window.localStorage.setItem('interview-preparation-favorites', JSON.stringify(updated))
      setFavoriteStorageMessage('')
    } catch {
      setFavoriteStorageMessage('Favorites could not be saved in this browser.')
    }
  }

  function toggleAnswer(question: string) {
    setCollapsedAnswers((current) => current.includes(question)
      ? current.filter((item) => item !== question)
      : [...current, question])
  }

  async function copyAnswer(question: InterviewPreparationResponse['questions'][number]) {
    const answer = question.simple_answer || question.sample_answer
    try {
      if (!navigator.clipboard?.writeText) {
        throw new Error('Clipboard access is unavailable.')
      }
      await navigator.clipboard.writeText(answer)
      setCopyMessage('Sample answer copied.')
    } catch {
      setCopyMessage('Could not copy the answer. Select the text and copy it manually.')
    }
  }

  function downloadAnswers() {
    if (!currentPreparation) return
    const contents = currentPreparation.questions.map((question, index) => [
      `Question ${index + 1} · ${formatCategory(question.category)}`,
      question.question,
      '',
      `Simple answer: ${question.simple_answer || question.sample_answer}`,
      `Important points: ${question.important_points.join('; ') || 'None provided'}`,
      `Interview tip: ${question.interview_tip}`,
      ...(question.evidence.length > 0 ? [`Evidence: ${question.evidence.join(' | ')}`] : []),
    ].join('\n')).join('\n\n')
    const link = document.createElement('a')
    const objectUrl = URL.createObjectURL(new Blob([contents], { type: 'text/plain;charset=utf-8' }))
    link.href = objectUrl
    link.download = 'interview-preparation.txt'
    link.click()
    URL.revokeObjectURL(objectUrl)
  }

  if (availableResumes.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
        <h3 className="font-semibold">{resumes.length === 0 ? 'Upload a resume first' : 'Resume processing required'}</h3>
        <p className="mt-2 text-sm text-slate-600">
          Interview preparation needs an uploaded resume with completed text extraction.
        </p>
      </div>
    )
  }

  return (
    <section className="space-y-5">
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm font-medium text-slate-700">
            Resume
            <select
              aria-label="Resume"
              value={selectedResumeId}
              onChange={(event) => {
                setPreparation(null)
                setJobMatchId('')
                setJobDescription('')
                setError('')
                setJobMatches([])
                setIsLoading(true)
                setRequestedResumeId(event.target.value)
              }}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              {availableResumes.map((resume) => (
                <option key={resume.id} value={resume.id}>{resume.original_filename}</option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Interview category
            <select
              aria-label="Interview category"
              value={category}
              onChange={(event) => setCategory(event.target.value as InterviewCategory)}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              {categories.map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Difficulty
            <select
              aria-label="Difficulty"
              value={difficulty}
              onChange={(event) => setDifficulty(event.target.value as InterviewDifficulty)}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">
            Number of questions
            <select
              aria-label="Number of questions"
              value={questionCount}
              onChange={(event) => setQuestionCount(Number(event.target.value) as InterviewQuestionCount)}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              {[10, 15, 20, 30].map((count) => (
                <option key={count} value={count}>{count}</option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700 sm:col-span-2">
            Optional saved job match
            <select
              aria-label="Optional saved job match"
              value={jobMatchId}
              onChange={(event) => {
                setJobMatchId(event.target.value)
                if (event.target.value) setJobDescription('')
              }}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            >
              <option value="">No saved job match</option>
              {jobMatches.map((match) => (
                <option key={match.id} value={match.id}>
                  {[match.job_title, match.company].filter(Boolean).join(' – ') || 'Untitled Job Match'}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700 sm:col-span-2">
            Or enter a job description
            <textarea
              aria-label="Job description"
              value={jobDescription}
              onChange={(event) => {
                setJobDescription(event.target.value)
                if (event.target.value.trim()) setJobMatchId('')
              }}
              rows={4}
              maxLength={20000}
              placeholder="Optional, at least 20 characters when provided"
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5"
            />
          </label>
        </div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs leading-5 text-slate-500">
            Answers use deterministic templates and only cite extracted resume or job-description text.
            Review and personalize them; they are not generated claims about your experience.
          </p>
          <button
            type="button"
            disabled={isLoading || isGenerating}
            onClick={() => void generate()}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-50"
          >
            {isGenerating
              ? <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
              : <RefreshCw aria-hidden="true" className="size-4" />}
            {isGenerating ? 'Generating…' : currentPreparation ? 'Refresh questions' : 'Generate questions'}
          </button>
        </div>
      </div>

      {validationError && <p role="alert" className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-900">{validationError}</p>}
      {isLoading && <p role="status" className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">Loading saved interview preparation…</p>}
      {isGenerating && <p role="status" className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">Generating evidence-based interview questions…</p>}
      {error && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-800">
          <p>{error}</p>
          <button
            type="button"
            onClick={() => void (errorAction === 'generate' ? generate() : retryLoad())}
            className="font-semibold underline"
          >
            Try again
          </button>
        </div>
      )}
      {!isLoading && !isGenerating && !error && !currentPreparation && (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
          <h3 className="font-semibold">No interview preparation yet</h3>
          <p className="mt-2 text-sm text-slate-600">
            Choose a category and generate practice questions grounded in this resume.
          </p>
        </div>
      )}
      {!isLoading && currentPreparation && (
        <section className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold">Your interview practice</h3>
                <p className="mt-1 text-sm text-slate-600">
                  {formatCategory(currentPreparation.category)} · {currentPreparation.difficulty} · {currentPreparation.questions.length} distinct questions
                </p>
              </div>
              {currentPreparation.questions.length > 0 && (
                <button
                  type="button"
                  onClick={downloadAnswers}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Download answers
                </button>
              )}
            </div>
            {currentPreparation.questions.length < currentPreparation.question_count && (
              <p className="mt-3 rounded-lg bg-indigo-50 p-3 text-sm text-indigo-900">
                Generated {currentPreparation.questions.length} distinct questions from the available resume and job evidence. No unsupported or repetitive questions were added to reach {currentPreparation.question_count}.
              </p>
            )}
            <p className="mt-3 rounded-lg bg-amber-50 p-3 text-xs leading-5 text-amber-900">{currentPreparation.disclaimer}</p>
          </div>
          {currentPreparation.questions.length > 0 && (
            <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-4">
              <label className="text-sm font-medium text-slate-700 sm:col-span-2">
                Search questions and answers
                <input
                  aria-label="Search questions and answers"
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Search question, answer, or evidence"
                  className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2"
                />
              </label>
              <label className="text-sm font-medium text-slate-700">
                Filter by category
                <select
                  aria-label="Filter by category"
                  value={categoryFilter}
                  onChange={(event) => setCategoryFilter(event.target.value)}
                  className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                >
                  <option value="all">All categories</option>
                  {categories.filter((item) => item.value !== 'mixed').map((item) => (
                    <option key={item.value} value={item.value}>{item.label}</option>
                  ))}
                </select>
              </label>
              <label className="text-sm font-medium text-slate-700">
                Filter by technical topic
                <select
                  aria-label="Filter by technical topic"
                  value={topicFilter}
                  onChange={(event) => setTopicFilter(event.target.value)}
                  className="mt-2 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                >
                  <option value="all">All topics</option>
                  {topicOptions.map(([skill, topic]) => (
                    <option key={skill} value={skill}>{skill} · {topic}</option>
                  ))}
                </select>
              </label>
              <label className="flex items-center gap-2 text-sm text-slate-700 sm:col-span-4">
                <input
                  type="checkbox"
                  checked={favoritesOnly}
                  onChange={(event) => setFavoritesOnly(event.target.checked)}
                />
                Show favorites only
              </label>
            </div>
          )}
          {Object.keys(topicCounts).length > 0 && (
            <div aria-label="Technical topic coverage" className="rounded-xl border border-slate-200 bg-white p-4">
              <h4 className="text-sm font-semibold text-slate-800">Technical topics covered</h4>
              <ul className="mt-2 flex flex-wrap gap-2">
                {Object.entries(topicCounts).map(([skill, count]) => (
                  <li key={skill} className="rounded-full bg-indigo-50 px-3 py-1 text-xs text-indigo-900">
                    {skill}: {count}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {currentPreparation.questions.length === 0 && (
            <p className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
              No distinct questions could be supported by the available resume or job information. Add more relevant resume details or job requirements and try again.
            </p>
          )}
          {visibleQuestions.map((question, index) => {
            const key = questionKey(question.question)
            const isFavorite = favorites.includes(key)
            const isCollapsed = collapsedAnswers.includes(question.question)
            const answer = question.simple_answer || question.sample_answer
            return (
              <article key={`${question.category}-${question.question}`} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">
                    Question {index + 1} · {formatCategory(question.category)} · {currentPreparation.difficulty}
                  </p>
                  <button
                    type="button"
                    aria-pressed={isFavorite}
                    onClick={() => toggleFavorite(question.question)}
                    className="rounded-md border border-slate-300 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    {isFavorite ? 'Remove favorite' : 'Save favorite'}
                  </button>
                </div>
                <h4 className="mt-2 font-semibold text-slate-900">{question.question}</h4>
                <p className="mt-2 text-xs text-slate-500">
                  {question.topic_group && question.skill_name
                    ? `${question.skill_name} · ${question.topic_group}`
                    : null}
                  {question.difficulty_level ? ` · ${question.difficulty_level}` : null}
                  {question.job_skill_priority ? ` · ${question.job_skill_priority} job skill` : null}
                  {question.skill_name ? ` · ${knowledgeBasisLabel(question)}` : question.knowledge_basis.replace(/_/g, ' ')}
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    aria-expanded={!isCollapsed}
                    onClick={() => toggleAnswer(question.question)}
                    className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm font-medium text-indigo-800 hover:bg-indigo-50"
                  >
                    {isCollapsed ? 'Show sample answer' : 'Hide sample answer'}
                  </button>
                  <button
                    type="button"
                    onClick={() => void copyAnswer(question)}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Copy answer
                  </button>
                </div>
                {!isCollapsed && (
                  <div className="mt-3 rounded-lg bg-slate-50 p-4">
                    <h5 className="text-sm font-semibold text-slate-800">Simple answer</h5>
                    <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-slate-700">{answer}</p>
                    {question.important_points.length > 0 && (
                      <>
                        <h5 className="mt-4 text-sm font-semibold text-slate-800">Important points to remember</h5>
                        <ul className="mt-1 list-disc space-y-1 pl-5 text-sm leading-6 text-slate-700">
                          {question.important_points.map((point) => <li key={point}>{point}</li>)}
                        </ul>
                      </>
                    )}
                    <h5 className="mt-4 text-sm font-semibold text-slate-800">Interview tip</h5>
                    <p className="mt-1 text-sm leading-6 text-slate-700">{question.interview_tip}</p>
                  </div>
                )}
                {question.evidence.length > 0 && (
                  <div className="mt-3 text-xs text-slate-500">
                    <p className="font-medium">Resume/job evidence</p>
                    <ul className="mt-1 list-disc space-y-1 pl-4">
                      {question.evidence.map((item, evidenceIndex) => (
                        <li key={`${question.question}-${evidenceIndex}`}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            )
          })}
          {visibleQuestions.length === 0 && currentPreparation.questions.length > 0 && (
            <p className="rounded-lg bg-slate-50 p-5 text-center text-sm text-slate-600">
              No questions match the current search and filters.
            </p>
          )}
          {copyMessage && <p role="status" className="text-sm text-slate-600">{copyMessage}</p>}
          {favoriteStorageMessage && <p role="status" className="text-sm text-amber-800">{favoriteStorageMessage}</p>}
        </section>
      )}
    </section>
  )
}
