import { ArrowRight, BriefcaseBusiness, FileCheck2, Files, Sparkles } from 'lucide-react'
import type { DashboardSummary, JobMatch, Resume } from '../types/resume'
import { getJobMatchDisplay } from '../utils/jobMatchMetadata'

interface DashboardHomeProps {
  summary: DashboardSummary | null
  resumes: Resume[]
  isLoading: boolean
  error: string
  onRetry: () => void
  onNavigate: (page: 'resumes' | 'analysis' | 'job-matching' | 'skill-gaps', resumeId?: string) => void
}

function SkeletonCard() {
  return (
    <div className="animate-pulse rounded-xl border border-slate-200 bg-white p-5">
      <div className="h-3 w-24 rounded bg-slate-100" />
      <div className="mt-4 h-8 w-16 rounded bg-slate-100" />
      <div className="mt-3 h-3 w-32 rounded bg-slate-100" />
    </div>
  )
}

function StatCard({
  label,
  value,
  detail,
  icon: Icon,
  tone,
}: {
  label: string
  value: string | number
  detail: string
  icon: typeof Files
  tone: string
}) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-slate-500">{label}</p>
          <p className="mt-3 max-w-full truncate text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl" title={typeof value === 'string' ? value : undefined}>
            {value}
          </p>
        </div>
        <span className={`flex size-10 items-center justify-center rounded-xl ${tone}`}>
          <Icon aria-hidden="true" className="size-5" />
        </span>
      </div>
      <p className="mt-3 text-xs text-slate-500">{detail}</p>
    </article>
  )
}

function MatchRow({
  match,
  resume,
  resumeFilename,
  onClick,
}: {
  match: JobMatch
  resume: Resume | undefined
  resumeFilename: string
  onClick: (resumeId: string) => void
}) {
  const display = getJobMatchDisplay(match.job_title, match.company, match.created_at)
  return (
    <li className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold text-slate-800">
          {display.title}
        </p>
        <p className="mt-1 truncate text-xs text-slate-500">
          Resume: {resume?.original_filename ?? resumeFilename}
        </p>
      </div>
      <div className="flex items-center justify-between gap-4 sm:justify-end">
        <span className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-semibold text-indigo-800">
          {match.final_compatibility_score.toFixed(1)}%
        </span>
        <button
          type="button"
          onClick={() => onClick(match.resume_id)}
          className="inline-flex items-center gap-1 text-sm font-semibold text-indigo-700 hover:text-indigo-900"
        >
          View gaps <ArrowRight aria-hidden="true" className="size-4" />
        </button>
      </div>
    </li>
  )
}

export function DashboardHome({
  summary,
  resumes,
  isLoading,
  error,
  onRetry,
  onNavigate,
}: DashboardHomeProps) {
  if (isLoading) {
    return (
      <div aria-label="Loading dashboard" className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }, (_, index) => <SkeletonCard key={index} />)}
        </div>
        <div className="h-64 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    )
  }

  if (error || !summary) {
    return (
      <div className="rounded-xl border border-red-200 bg-white p-8 text-center">
        <p role="alert" className="text-sm text-red-800">{error || 'Dashboard data is unavailable.'}</p>
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 rounded-lg bg-indigo-700 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-800"
        >
          Retry
        </button>
      </div>
    )
  }

  const recentResume = summary.latest_resume
  const latestStatus = recentResume?.processing_status ?? 'No uploads'
  const statusLabel = latestStatus === 'No uploads'
    ? 'No processing data'
    : `${latestStatus[0].toUpperCase()}${latestStatus.slice(1)}`

  if (summary.total_resumes === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
        <span className="mx-auto flex size-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-700">
          <Files aria-hidden="true" className="size-6" />
        </span>
        <h3 className="mt-4 text-lg font-semibold">Your workspace is ready</h3>
        <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
          Upload a PDF or DOCX resume to see extracted skills and begin comparing it with job descriptions.
        </p>
        <button
          type="button"
          onClick={() => onNavigate('resumes')}
          className="mt-5 rounded-lg bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800"
        >
          Add your first resume
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <section aria-label="Resume overview" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Uploaded resumes"
          value={summary.total_resumes}
          detail="All resumes saved in this workspace"
          icon={Files}
          tone="bg-indigo-50 text-indigo-700"
        />
        <StatCard
          label="Latest resume"
          value={recentResume?.original_filename ?? 'Unavailable'}
          detail={recentResume ? new Date(recentResume.created_at).toLocaleDateString() : 'No upload found'}
          icon={FileCheck2}
          tone="bg-emerald-50 text-emerald-700"
        />
        <StatCard
          label="Processing status"
          value={statusLabel}
          detail={recentResume?.processing_error ?? 'Latest resume extraction status'}
          icon={Sparkles}
          tone="bg-amber-50 text-amber-700"
        />
        <StatCard
          label="Detected skills"
          value={summary.latest_resume_skills.length}
          detail="Taxonomy skills on the latest resume"
          icon={BriefcaseBusiness}
          tone="bg-sky-50 text-sky-700"
        />
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div>
              <h3 className="font-semibold text-slate-900">Recent job matches</h3>
              <p className="mt-1 text-xs text-slate-500">Saved compatibility analyses from your workspace</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('job-matching')}
              className="text-sm font-semibold text-indigo-700 hover:text-indigo-900"
            >
              New match
            </button>
          </div>
          {summary.recent_job_matches.length === 0 ? (
            <div className="px-5 py-10 text-center">
              <BriefcaseBusiness aria-hidden="true" className="mx-auto size-7 text-slate-300" />
              <p className="mt-3 text-sm font-medium text-slate-700">No saved job matches yet</p>
              <p className="mt-1 text-xs text-slate-500">Analyze a job description to see results here.</p>
              <button
                type="button"
                onClick={() => onNavigate('job-matching')}
                className="mt-4 text-sm font-semibold text-indigo-700"
              >
                Analyze a job
              </button>
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {summary.recent_job_matches.map((match) => (
                <MatchRow
                  key={match.id}
                  match={match}
                  resume={resumes.find((resume) => resume.id === match.resume_id)}
                  resumeFilename={match.resume_filename}
                  onClick={(resumeId) => onNavigate('skill-gaps', resumeId)}
                />
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold text-slate-900">Skills on your latest resume</h3>
              <p className="mt-1 text-xs text-slate-500">Extracted from resume text using the skill taxonomy</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('analysis', recentResume?.id)}
              aria-label="View resume analysis"
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-indigo-700"
            >
              <ArrowRight aria-hidden="true" className="size-4" />
            </button>
          </div>
          {summary.latest_resume_skills.length === 0 ? (
            <p className="mt-6 text-sm text-slate-500">No taxonomy skills were detected for the latest resume.</p>
          ) : (
            <ul className="mt-5 flex flex-wrap gap-2">
              {summary.latest_resume_skills.map((skill) => (
                <li key={skill.name} className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700">
                  {skill.name}
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  )
}
