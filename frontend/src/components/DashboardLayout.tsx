import {
  BarChart3,
  BriefcaseBusiness,
  FileSearch,
  FileText,
  Gauge,
  Lightbulb,
  MessageSquareText,
  Settings,
  Sparkles,
  Target,
  type LucideIcon,
} from 'lucide-react'
import type { ReactNode } from 'react'

export type DashboardPage =
  | 'dashboard'
  | 'resumes'
  | 'analysis'
  | 'job-matching'
  | 'skill-gaps'
  | 'recommendations'
  | 'improvement'
  | 'interview'
  | 'settings'

interface NavigationItem {
  id: DashboardPage
  label: string
  icon: LucideIcon
}

const navigation: NavigationItem[] = [
  { id: 'dashboard', label: 'Dashboard', icon: Gauge },
  { id: 'resumes', label: 'My Resumes', icon: FileText },
  { id: 'analysis', label: 'Resume Analysis', icon: FileSearch },
  { id: 'job-matching', label: 'Job Matching', icon: Target },
  { id: 'skill-gaps', label: 'Skill Gap Analysis', icon: BarChart3 },
  { id: 'recommendations', label: 'Career Recommendations', icon: Lightbulb },
  { id: 'improvement', label: 'Resume Improvement', icon: Sparkles },
  { id: 'interview', label: 'Interview Preparation', icon: MessageSquareText },
  { id: 'settings', label: 'Settings', icon: Settings },
]

const pageHeadings: Record<DashboardPage, { title: string; description: string }> = {
  dashboard: {
    title: 'Dashboard',
    description: 'A clear view of your resumes and matching activity.',
  },
  resumes: {
    title: 'My Resumes',
    description: 'Upload, organize, and review your resume files.',
  },
  analysis: {
    title: 'Resume Analysis',
    description: 'Review extracted text and taxonomy-detected skills.',
  },
  'job-matching': {
    title: 'Job Matching',
    description: 'Compare your resume with a job description.',
  },
  'skill-gaps': {
    title: 'Skill Gap Analysis',
    description: 'Review skill matches and gaps from saved job analyses.',
  },
  recommendations: {
    title: 'Career Recommendations',
    description: 'Personalized next steps based on your career profile.',
  },
  improvement: {
    title: 'Resume Improvement',
    description: 'Make your experience clearer without inventing claims.',
  },
  interview: {
    title: 'Interview Preparation',
    description: 'Prepare for interviews using your resume and target roles.',
  },
  settings: {
    title: 'Settings',
    description: 'Manage your workspace preferences.',
  },
}

interface DashboardLayoutProps {
  activePage: DashboardPage
  onNavigate: (page: DashboardPage) => void
  onAddResume: () => void
  children: ReactNode
}

function NavigationLink({
  item,
  active,
  onClick,
  compact = false,
}: {
  item: NavigationItem
  active: boolean
  onClick: () => void
  compact?: boolean
}) {
  const Icon = item.icon
  return (
    <button
      type="button"
      aria-current={active ? 'page' : undefined}
      onClick={onClick}
      className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-colors ${
        active
          ? 'bg-indigo-50 text-indigo-800'
          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
      } ${compact ? 'w-auto shrink-0 whitespace-nowrap' : ''}`}
    >
      <Icon aria-hidden="true" className="size-[18px] shrink-0" />
      {item.label}
    </button>
  )
}

export function DashboardLayout({
  activePage,
  onNavigate,
  onAddResume,
  children,
}: DashboardLayoutProps) {
  const heading = pageHeadings[activePage]

  return (
    <div className="workspace-shell min-h-screen text-slate-900">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex h-[76px] items-center gap-3 border-b border-slate-100 px-6">
          <span className="flex size-9 items-center justify-center rounded-xl bg-indigo-700 text-white">
            <BriefcaseBusiness aria-hidden="true" className="size-5" />
          </span>
          <div>
            <p className="text-sm font-bold tracking-tight text-slate-900">Career Copilot</p>
            <p className="text-xs text-slate-500">Resume intelligence</p>
          </div>
        </div>
        <nav aria-label="Main navigation" className="flex-1 space-y-1 overflow-y-auto px-3 py-5">
          <p className="mb-3 px-3 text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-400">
            Workspace
          </p>
          {navigation.map((item) => (
            <NavigationLink
              key={item.id}
              item={item}
              active={item.id === activePage}
              onClick={() => onNavigate(item.id)}
            />
          ))}
        </nav>
        <div className="border-t border-slate-100 p-4">
          <div className="rounded-xl bg-slate-50 p-3">
            <p className="text-xs font-semibold text-slate-800">Private by design</p>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              Your resume files stay in your configured backend storage.
            </p>
          </div>
        </div>
      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white backdrop-blur">
          <div className="mx-auto flex min-h-[76px] max-w-[1440px] items-center justify-between gap-4 px-4 sm:px-7">
            <div className="min-w-0">
              <p className="text-xs font-medium text-slate-500">Career workspace</p>
              <h1 className="truncate text-lg font-semibold tracking-tight text-slate-900 sm:text-xl">
                {heading.title}
              </h1>
            </div>
            <button
              type="button"
              onClick={onAddResume}
              className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-indigo-700 px-3.5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-700 sm:px-4"
            >
              <FileText aria-hidden="true" className="size-4" />
              <span className="hidden sm:inline">Add resume</span>
              <span className="sm:hidden">Add</span>
            </button>
          </div>
          <nav
            aria-label="Mobile navigation"
            className="flex gap-1 overflow-x-auto border-t border-slate-100 px-3 py-2 lg:hidden"
          >
            {navigation.map((item) => (
              <NavigationLink
                key={item.id}
                item={item}
                active={item.id === activePage}
                onClick={() => onNavigate(item.id)}
                compact
              />
            ))}
          </nav>
        </header>

        <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-7 sm:py-8">
          <div className="mb-6">
            <h2 className="text-2xl font-semibold tracking-tight text-slate-900 sm:text-[28px]">
              {heading.title}
            </h2>
            <p className="mt-1.5 text-sm text-slate-500">{heading.description}</p>
          </div>
          {children}
        </main>
      </div>
    </div>
  )
}
